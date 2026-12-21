"""
�׶�3��̼�ŷ�Լ��ģʽ˫���Ż������
��㣺GA (11ά) + �ڲ�LP (��������+̼Ԥ��+̼˰)

�ڽ׶�2����������̼Ԥ��Լ����̼˰�ڻ�
"""

import numpy as np
import pandas as pd
from scipy.optimize import linprog
import json, os, time, warnings
warnings.filterwarnings('ignore')

# ============================================================
# 0. 参数（与阶段2相同 + 碳相关新增）
# ============================================================

DT = 0.25; N_T = 96; T_PROJ = 20; LER_THRESHOLD = 0.01
ESS_TYPES = ['LFP', 'VRB', 'H2', 'SC', 'FW']

PARAMS = {
    'LFP': {'inv_e': 850, 'inv_p': 500,  'om_daily': 0.001, 'rep_ratio': 0.80, 'res_ratio': 0.10,
            'eta_c': 0.9, 'eta_d': 0.9, 'soc_min': 0.2, 'soc_max': 0.9,
            'cr_max': 0.5, 'dr_max': 0.5, 'cal_life': 10},
    'VRB': {'inv_e': 3800, 'inv_p': 1500, 'om_daily': 0.002, 'rep_ratio': 0.70, 'res_ratio': 0.15,
            'eta_c': 0.8, 'eta_d': 0.8, 'soc_min': 0.1, 'soc_max': 0.95,
            'cr_max': 0.2, 'dr_max': 0.2, 'cal_life': 15},
    'H2':  {'inv_e': 5000, 'inv_p': 3000, 'om_daily': 0.005, 'rep_ratio': 0.60, 'res_ratio': 0.05,
            'eta_c': 0.6, 'eta_d': 0.5, 'soc_min': 0.05, 'soc_max': 0.98,
            'cr_max': 0.1, 'dr_max': 0.1, 'cal_life': 20},
    'SC':  {'inv_e': 10000, 'inv_p': 2000, 'om_daily': 0.0005, 'rep_ratio': 0.90, 'res_ratio': 0.02,
            'eta_c': 0.95, 'eta_d': 0.95, 'soc_min': 0.01, 'soc_max': 0.99,
            'cr_max': 10, 'dr_max': 10, 'cal_life': 20},
    'FW':  {'inv_e': 8000, 'inv_p': 2500, 'om_daily': 0.001, 'rep_ratio': 0.75, 'res_ratio': 0.08,
            'eta_c': 0.9, 'eta_d': 0.9, 'soc_min': 0.1, 'soc_max': 0.9,
            'cr_max': 5, 'dr_max': 5, 'cal_life': 20},
}

BOUNDS = {
    'LFP': {'E': (0, 6000), 'P': (0, 800)},
    'VRB': {'E': (0, 2000), 'P': (0, 500)},
    'H2':  {'E': (0, 3000), 'P': (0, 800)},
    'SC':  {'E': (0, 500),  'P': (0, 200)},
    'FW':  {'E': (0, 1000), 'P': (0, 400)},
    'GRID': {'P': (0, 500)},
}

# TOU电价
TOU_PRICE = np.zeros(N_T)
for t in range(N_T):
    hour = (t * 0.25) % 24
    if 23 <= hour or hour < 7:    TOU_PRICE[t] = 0.35
    elif 7 <= hour < 10 or 15 <= hour < 18: TOU_PRICE[t] = 0.70
    elif 10 <= hour < 15:         TOU_PRICE[t] = 1.20
    elif 18 <= hour < 21:         TOU_PRICE[t] = 1.50
    elif 21 <= hour < 23:         TOU_PRICE[t] = 0.35

SELL_PRICE = 0.30
GRID_INV_COST = 800
GRID_OM_COST_YEAR = 10000

# 碳排放参数（阶段3新增）
CO2_FACTOR = 0.785      # kgCO2/kWh (国家发改委中国区域电网基准线排放因子)
CARBON_TAX = 0.05       # 元/kgCO2 (参考中国碳市场~50元/吨)

# 碳预算档位（kgCO2/天）— 与历史实验相同，但这里重新论证来源
# 无约束: 当前基线
# 800: 年排放292吨，宽松减碳
# 500: 年排放183吨，中等减碳
# 300: 年排放110吨，严格低碳
CARBON_BUDGETS = [None, 800, 500, 300]

# 惩罚系数
P_SHORTAGE = 10.0; P_CURTAIL = 0.1; P_CYCLE = 0.01
LER_PENALTY_BASE = 1e6; LER_PENALTY_SLOPE = 5e6

# ============================================================
# 1. 数据加载
# ============================================================

def load_typical_days(data_dir="实验结果_v3/06_数据"):
    pv_path = os.path.join(data_dir, "typical_pv_kmeans.csv")
    load_path = os.path.join(data_dir, "typical_load_kmeans.csv")
    weights_path = os.path.join(data_dir, "clustering_weights.json")
    pv_df = pd.read_csv(pv_path); load_df = pd.read_csv(load_path)
    with open(weights_path, 'r') as f: weights_data = json.load(f)
    weights = weights_data['kmeans']
    pv_data, load_data, w_list = {}, {}, []
    n_td = pv_df.shape[0]
    for td in range(n_td):
        td_str = str(td)
        pv_data[td] = pv_df.iloc[td].values.astype(float)
        load_data[td] = load_df.iloc[td].values.astype(float)
        w_list.append(weights[td_str])
    return pv_data, load_data, np.array(w_list) / np.sum(w_list), n_td


# ============================================================
# 2. 内层 LP — 含碳预算约束 + 碳税
# ============================================================

def build_and_solve_inner_lp(e_cap, p_cap, p_grid, pv_profile, load_profile,
                              carbon_budget=None, verbose=False):
    """
    含碳预算约束 + 碳税内化的 LP。
    carbon_budget: None=无约束, 数值=kgCO2/天上限
    """
    n_ess = len(ESS_TYPES); n_t = N_T
    vars_per_ess = 3 * n_t
    off_ess = lambda i: i * vars_per_ess
    off_short = n_ess * vars_per_ess
    off_curt = off_short + n_t
    off_buy = off_curt + n_t
    off_sell = off_buy + n_t
    n_vars = off_sell + n_t

    # 目标函数（含碳税）
    c = np.zeros(n_vars)
    for t in range(n_t):
        c[off_short + t] = P_SHORTAGE * DT
        c[off_curt + t] = P_CURTAIL * DT
        # 购电成本 = TOU电价 + 碳税 = TOU[t] + 0.785 * 0.05
        c[off_buy + t] = (TOU_PRICE[t] + CO2_FACTOR * CARBON_TAX) * DT
        c[off_sell + t] = -SELL_PRICE * DT

    for i, ess in enumerate(ESS_TYPES):
        base = off_ess(i)
        for t in range(n_t):
            c[base + t] = P_CYCLE * DT
            c[base + n_t + t] = P_CYCLE * DT

    # 约束
    A_ub_rows, b_ub_vals = [], []
    A_eq_rows, b_eq_vals = [], []

    def add_ub(row, val):
        A_ub_rows.append(row); b_ub_vals.append(val)
    def add_eq(row, val):
        A_eq_rows.append(row); b_eq_vals.append(val)

    # 储能约束（同阶段2）
    for i, ess in enumerate(ESS_TYPES):
        base = off_ess(i)
        is_active = e_cap[ess] > 0.01 and p_cap[ess] > 0.001
        if is_active:
            for t in range(n_t):
                row = np.zeros(n_vars); row[base+t]=1; add_ub(row, p_cap[ess])
                row = np.zeros(n_vars); row[base+n_t+t]=1; add_ub(row, p_cap[ess])
                row = np.zeros(n_vars); row[base+t]=1; add_ub(row, e_cap[ess]*PARAMS[ess]['cr_max'])
                row = np.zeros(n_vars); row[base+n_t+t]=1; add_ub(row, e_cap[ess]*PARAMS[ess]['dr_max'])
            smin = e_cap[ess]*PARAMS[ess]['soc_min']; smax = e_cap[ess]*PARAMS[ess]['soc_max']
            sinit = e_cap[ess]*(PARAMS[ess]['soc_min']+PARAMS[ess]['soc_max'])/2
            ec, ed = PARAMS[ess]['eta_c'], PARAMS[ess]['eta_d']
            for t in range(n_t):
                row = np.zeros(n_vars); row[base+2*n_t+t]=-1; add_ub(row, -smin)
                row = np.zeros(n_vars); row[base+2*n_t+t]=1; add_ub(row, smax)
            for t in range(1, n_t):
                row = np.zeros(n_vars)
                row[base+2*n_t+t]=1; row[base+2*n_t+(t-1)]=-1
                row[base+t]=-ec*DT; row[base+n_t+t]=(1.0/ed)*DT
                add_eq(row, 0.0)
            row = np.zeros(n_vars); row[base+2*n_t+0]=1; add_eq(row, sinit)
        else:
            for t in range(n_t):
                row = np.zeros(n_vars); row[base+t]=1; add_ub(row, 0.0)
                row = np.zeros(n_vars); row[base+n_t+t]=1; add_ub(row, 0.0)
                row = np.zeros(n_vars); row[base+2*n_t+t]=1; add_ub(row, 0.0)
                row = np.zeros(n_vars); row[base+2*n_t+t]=-1; add_ub(row, 0.0)

    # 电网约束
    if p_grid > 0.01:
        for t in range(n_t):
            row = np.zeros(n_vars); row[off_buy+t]=1; add_ub(row, p_grid)
            row = np.zeros(n_vars); row[off_sell+t]=1; add_ub(row, p_grid)
    else:
        for t in range(n_t):
            row = np.zeros(n_vars); row[off_buy+t]=1; add_ub(row, 0.0)
            row = np.zeros(n_vars); row[off_sell+t]=1; add_ub(row, 0.0)

    # 碳预算约束（新增）
    if carbon_budget is not None:
        row = np.zeros(n_vars)
        for t in range(n_t):
            row[off_buy + t] = CO2_FACTOR * DT  # P_buy * 0.785 * 0.25 = kgCO2
        add_ub(row, carbon_budget)

    # 功率平衡
    for t in range(n_t):
        row = np.zeros(n_vars)
        for i in range(n_ess):
            base = off_ess(i)
            row[base+n_t+t]=1; row[base+t]=-1
        row[off_short+t]=1; row[off_curt+t]=-1
        row[off_buy+t]=1; row[off_sell+t]=-1
        add_eq(row, load_profile[t] - pv_profile[t])

    # 求解
    A_ub = np.array(A_ub_rows) if A_ub_rows else np.zeros((0,n_vars))
    b_ub = np.array(b_ub_vals) if b_ub_vals else np.zeros(0)
    A_eq = np.array(A_eq_rows) if A_eq_rows else np.zeros((0,n_vars))
    b_eq = np.array(b_eq_vals) if b_eq_vals else np.zeros(0)

    try:
        result = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                         bounds=[(0,None)]*n_vars, method='highs',
                         options={'time_limit': 5})
    except Exception as e:
        if verbose: print(f"  LP error: {e}")
        return None

    if not result.success:
        if verbose: print(f"  LP failed: {result.status}")
        return None

    x = result.x
    schedule = {}
    for i, ess in enumerate(ESS_TYPES):
        base = off_ess(i)
        schedule[ess] = {
            'P_charge': x[base:base+n_t],
            'P_discharge': x[base+n_t:base+2*n_t],
            'SOC': x[base+2*n_t:base+3*n_t],
        }
    total_load = load_profile.sum() * DT
    total_short = x[off_short:off_short+n_t].sum() * DT
    total_buy = x[off_buy:off_buy+n_t].sum() * DT
    daily_carbon = total_buy * CO2_FACTOR

    return {
        'daily_cost': result.fun, 'ler': total_short/total_load if total_load>0 else 0,
        'p_buy_total': total_buy,
        'p_sell_total': x[off_sell:off_sell+n_t].sum() * DT,
        'p_short_total': total_short,
        'daily_carbon': daily_carbon,
        'schedule': schedule,
        'P_buy': x[off_buy:off_buy+n_t], 'P_sell': x[off_sell:off_sell+n_t],
    }


# ============================================================
# 3. 评估函数 + GA（与阶段2相同结构，增加 carbon_budget 参数）
# ============================================================

def evaluate_individual(genes, pv_data, load_data, weights, n_td, carbon_budget):
    e_cap = {ess: genes[i] for i, ess in enumerate(ESS_TYPES)}
    p_cap = {ess: genes[5+i] for i, ess in enumerate(ESS_TYPES)}
    p_grid = genes[10]

    inner_results = {}
    for td in range(n_td):
        r = build_and_solve_inner_lp(e_cap, p_cap, p_grid, pv_data[td], load_data[td],
                                      carbon_budget=carbon_budget)
        if r is None: return (1e12,)
        inner_results[td] = r

    c_inv = sum(PARAMS[e]['inv_e']*e_cap[e] + PARAMS[e]['inv_p']*p_cap[e] for e in ESS_TYPES)
    c_inv += GRID_INV_COST * p_grid
    c_om = sum(PARAMS[e]['om_daily']*e_cap[e]*365*T_PROJ for e in ESS_TYPES)
    c_om += GRID_OM_COST_YEAR * T_PROJ
    c_rep = sum(PARAMS[e]['rep_ratio']*(PARAMS[e]['inv_e']*e_cap[e]+PARAMS[e]['inv_p']*p_cap[e])*
                max(0,int(np.ceil(T_PROJ/PARAMS[e]['cal_life']))-1) for e in ESS_TYPES)
    c_res = sum(PARAMS[e]['res_ratio']*(PARAMS[e]['inv_e']*e_cap[e]+PARAMS[e]['inv_p']*p_cap[e]) for e in ESS_TYPES)

    c_run = 0.0; ler_w = 0.0
    for td in range(n_td):
        r = inner_results[td]
        c_run += weights[td] * r['daily_cost'] * 365 * T_PROJ
        ler_w += weights[td] * r['ler']

    lcc = c_inv + c_om + c_rep - c_res + c_run
    if ler_w > LER_THRESHOLD:
        lcc += LER_PENALTY_BASE + LER_PENALTY_SLOPE * (ler_w - LER_THRESHOLD)
    return (lcc,)


# ============================================================
# 4. GA函数（内联，避免跨文件依赖）
# ============================================================

def clamp_to_bounds_11(individual):
    for i in range(10):
        ess_idx = i % 5
        ess = ESS_TYPES[ess_idx]
        key = 'E' if i < 5 else 'P'
        lo, hi = BOUNDS[ess][key]
        individual[i] = np.clip(individual[i], lo, hi)
    individual[10] = np.clip(individual[10], *BOUNDS['GRID']['P'])
    return individual

def correct_genes_11(individual):
    individual = clamp_to_bounds_11(individual)
    for i, ess in enumerate(ESS_TYPES):
        e_val = individual[i]; p_val = individual[5+i]
        max_cr = max(PARAMS[ess]['cr_max'], PARAMS[ess]['dr_max'])
        if p_val > e_val * max_cr and e_val > 0: individual[5+i] = e_val * max_cr
        if e_val <= 0.01: individual[5+i] = 0.0
    return individual

def init_pop(pop_size):
    pop = np.zeros((pop_size, 11))
    for i in range(10):
        ess = ESS_TYPES[i % 5]; key = 'E' if i < 5 else 'P'
        lo, hi = BOUNDS[ess][key]
        if key == 'E': pop[:, i] = np.random.uniform(lo, hi, pop_size)
        else:
            e_vals = pop[:, i-5]; p_lo = np.maximum(lo, e_vals*0.02)
            p_hi = np.minimum(hi, e_vals*PARAMS[ess]['cr_max'])
            p_hi = np.maximum(p_lo+1, p_hi)
            pop[:, i] = np.random.uniform(p_lo, p_hi, pop_size)
    pop[:, 10] = np.random.uniform(*BOUNDS['GRID']['P'], pop_size)
    return pop

def tourn_select(population, fitness, k=3):
    n = len(population)
    idx = np.random.randint(0, n, (n, k))
    best = np.argmin(fitness[idx], axis=1)
    return population[idx[np.arange(n), best]]

def blend_xover(p1, p2, alpha=0.5):
    c1, c2 = np.zeros_like(p1), np.zeros_like(p1)
    for i in range(len(p1)):
        lo, hi = min(p1[i], p2[i]), max(p1[i], p2[i])
        delta = (hi-lo)*alpha
        c1[i] = np.random.uniform(max(0, lo-delta), hi+delta)
        c2[i] = np.random.uniform(max(0, lo-delta), hi+delta)
    return c1, c2

def gauss_mutate(individual, mutation_prob=0.3, sigma_rel=0.1):
    mutant = individual.copy()
    for i in range(11):
        if np.random.random() < mutation_prob:
            if i < 10:
                ess = ESS_TYPES[i % 5]; key = 'E' if i < 5 else 'P'
                lo, hi = BOUNDS[ess][key]
            else: lo, hi = BOUNDS['GRID']['P']
            sigma = sigma_rel*(hi-lo)
            if 5 <= i < 10 and np.random.random() < 0.5:
                e_val = mutant[i-5]; target_p = e_val*0.08
                mutant[i] += 0.5*(target_p - mutant[i])
                mutant[i] = np.clip(mutant[i], max(0,lo), hi)
            else:
                mutant[i] += np.random.normal(0, sigma)
                mutant[i] = np.clip(mutant[i], max(0,lo), hi)
    return mutant


# ============================================================
# 5. 主入口：四种碳预算对比
# ============================================================

if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    data_dir = "../../实验结果_v3/06_数据"
    log_dir = "../04_运行日志/phase3_carbon"

    print("=" * 60)
    print("阶段3：碳排放约束模式")
    print("=" * 60)
    print(f"碳排放因子: {CO2_FACTOR} kgCO2/kWh")
    print(f"碳税: {CARBON_TAX} 元/kgCO2")
    print(f"碳预算档位: {CARBON_BUDGETS}")

    print("\n加载数据...")
    pv_data, load_data, weights, n_td = load_typical_days(data_dir)

    results = {}
    for cb in CARBON_BUDGETS:
        cb_label = f"CB={cb}" if cb else "无碳预算"
        print(f"\n{'='*60}")
        print(f"碳预算: {cb_label}")
        print(f"{'='*60}")

        log_subdir = os.path.join(log_dir, f"cb_{cb if cb else 'none'}")
        os.makedirs(log_subdir, exist_ok=True)

        POP_SIZE = 30
        GENERATIONS = 30
        pop = init_pop(POP_SIZE)
        fitness = np.zeros(POP_SIZE)
        best_ever = float('inf')
        best_genes = None

        for gen in range(GENERATIONS):
            for i in range(POP_SIZE):
                pop[i] = correct_genes_11(pop[i])
                fitness[i] = evaluate_individual(pop[i], pv_data, load_data, weights, n_td, cb)[0]

            elite_idx = np.argsort(fitness)[:2]
            elites = pop[elite_idx].copy()

            if fitness[elite_idx[0]] < best_ever:
                best_ever = fitness[elite_idx[0]]
                best_genes = pop[elite_idx[0]].copy()

            print(f"  Gen {gen:2d}: best={fitness[elite_idx[0]]/1e4:.2f}万  avg={fitness.mean()/1e4:.2f}万")

            selected = tourn_select(pop, fitness)
            next_pop = []
            for i in range(0, POP_SIZE, 2):
                if np.random.random() < 0.7:
                    c1, c2 = blend_xover(selected[i], selected[min(i+1, POP_SIZE-1)])
                    next_pop.extend([c1, c2])
                else:
                    next_pop.extend([selected[i].copy(), selected[min(i+1, POP_SIZE-1)].copy()])
            for i in range(2, len(next_pop)):
                next_pop[i] = gauss_mutate(next_pop[i])
            for j in range(2):
                next_pop[j] = elites[j]
            pop = np.array(next_pop[:POP_SIZE])

        # 最优解评估
        bg = correct_genes_11(best_genes)
        e_cap = {ess: bg[i] for i,ess in enumerate(ESS_TYPES)}
        p_cap = {ess: bg[5+i] for i,ess in enumerate(ESS_TYPES)}
        p_grid = bg[10]

        inner = {}
        for td in range(n_td):
            inner[td] = build_and_solve_inner_lp(e_cap, p_cap, p_grid, pv_data[td], load_data[td], carbon_budget=cb)

        c_inv = sum(PARAMS[e]['inv_e']*e_cap[e]+PARAMS[e]['inv_p']*p_cap[e] for e in ESS_TYPES) + GRID_INV_COST*p_grid
        c_om = sum(PARAMS[e]['om_daily']*e_cap[e]*365*T_PROJ for e in ESS_TYPES) + GRID_OM_COST_YEAR*T_PROJ
        c_rep = sum(PARAMS[e]['rep_ratio']*(PARAMS[e]['inv_e']*e_cap[e]+PARAMS[e]['inv_p']*p_cap[e])*
                    max(0,int(np.ceil(T_PROJ/PARAMS[e]['cal_life']))-1) for e in ESS_TYPES)
        c_res = sum(PARAMS[e]['res_ratio']*(PARAMS[e]['inv_e']*e_cap[e]+PARAMS[e]['inv_p']*p_cap[e]) for e in ESS_TYPES)
        c_run = 0.0; ler_w = 0.0; ann_buy = 0.0; ann_carbon = 0.0
        for td in range(n_td):
            r = inner[td]
            c_run += weights[td]*r['daily_cost']*365*T_PROJ
            ler_w += weights[td]*r['ler']
            ann_buy += weights[td]*r['p_buy_total']*365
            ann_carbon += weights[td]*r['daily_carbon']*365
        lcc = c_inv + c_om + c_rep - c_res + c_run

        results[cb_label] = {
            'e_cap': e_cap, 'p_cap': p_cap, 'p_grid': p_grid,
            'lcc': float(lcc), 'ler': float(ler_w),
            'inv': float(c_inv), 'om': float(c_om), 'rep': float(c_rep),
            'res': float(c_res), 'run': float(c_run),
            'annual_buy': float(ann_buy), 'annual_carbon': float(ann_carbon),
        }

        print(f"\n  最优 (CB={cb_label}):")
        print(f"    LFP: E={e_cap['LFP']:.1f}kWh P={p_cap['LFP']:.1f}kW P_grid={p_grid:.1f}kW")
        print(f"    LCC={lcc/1e4:.2f}万 LER={ler_w*100:.2f}% 年碳排放={ann_carbon:.0f}kg")

    # 汇总
    print(f"\n{'='*60}")
    print("四种碳预算对比汇总")
    print(f"{'='*60}")
    print(f"{'碳预算':>12s}  {'E_LFP':>8s}  {'P_LFP':>7s}  {'P_grid':>7s}  {'LCC':>10s}  {'LER':>7s}  {'年碳排':>10s}")
    print("-"*75)
    for cb_label, r in results.items():
        print(f"{cb_label:>12s}  {r['e_cap']['LFP']:8.1f}  {r['p_cap']['LFP']:7.1f}  "
              f"{r['p_grid']:7.1f}  {r['lcc']/1e4:9.2f}万  {r['ler']*100:6.2f}%  "
              f"{r['annual_carbon']:9.0f}kg")

    os.makedirs(log_dir, exist_ok=True)
    with open(os.path.join(log_dir, 'carbon_comparison.json'), 'w') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n结果已保存到 {log_dir}/carbon_comparison.json")
