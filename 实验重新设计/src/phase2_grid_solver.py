"""
阶段2：电网交互模式双层优化求解器
外层：遗传算法 (GA) — 搜索 11 维容量配置空间 (+P_grid)
内层：线性规划 (LP) — 给定容量下的最优运行调度（含购售电）

新增：电网接口容量 P_grid、TOU分时电价、购售电
"""

import numpy as np
import pandas as pd
from scipy.optimize import linprog
import json, os, time, warnings
warnings.filterwarnings('ignore')

# ============================================================
# 0. 参数定义
# ============================================================

DT = 0.25          # 时间步长 (h)
N_T = 96            # 每日时间点数
T_PROJ = 20         # 项目周期 (年)
LER_THRESHOLD = 0.01

ESS_TYPES = ['LFP', 'VRB', 'H2', 'SC', 'FW']

# 技术经济参数（与阶段1相同）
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

# 搜索范围
BOUNDS = {
    'LFP': {'E': (0, 6000), 'P': (0, 800)},
    'VRB': {'E': (0, 2000), 'P': (0, 500)},
    'H2':  {'E': (0, 3000), 'P': (0, 800)},
    'SC':  {'E': (0, 500),  'P': (0, 200)},
    'FW':  {'E': (0, 1000), 'P': (0, 400)},
    'GRID': {'P': (0, 500)},  # 新增：电网容量 0-500 kW
}

# ============================================================
# 1. 电网参数（阶段2新增，从头调试）
# ============================================================

# TOU分时电价（元/kWh）— 黑龙江一般工商业分时电价
# 时段划分（小时）：谷23-07, 平07-10&15-18, 峰10-15, 尖峰18-21, 谷21-23
TOU_PRICE = np.zeros(N_T)
for t in range(N_T):
    hour = (t * 0.25) % 24
    if 23 <= hour or hour < 7:
        TOU_PRICE[t] = 0.35  # 谷
    elif 7 <= hour < 10 or 15 <= hour < 18:
        TOU_PRICE[t] = 0.70  # 平
    elif 10 <= hour < 15:
        TOU_PRICE[t] = 1.20  # 峰
    elif 18 <= hour < 21:
        TOU_PRICE[t] = 1.50  # 尖峰
    elif 21 <= hour < 23:
        TOU_PRICE[t] = 0.35  # 谷

SELL_PRICE = 0.30       # 【待调试】售电价 — 必须低于谷时购电(0.35)
GRID_INV_COST = 800     # 【待调试】电网接口投资 (元/kW)
GRID_OM_COST_YEAR = 10000  # 电网年运维 (元/年)

# 碳排放因子和碳税（阶段3用，阶段2暂不激活）
CO2_FACTOR = 0.785     # kgCO2/kWh
CARBON_TAX = 0.05      # 元/kgCO2

# ============================================================
# 2. 惩罚系数（阶段1已校准）
# ============================================================

P_SHORTAGE = 10.0       # 失电惩罚 (元/kWh)
P_CURTAIL = 0.1         # 弃光惩罚 (元/kWh)
P_CYCLE = 0.01          # 循环老化惩罚 (元/kWh)
LER_PENALTY_BASE = 1e6 # LER越界基数
LER_PENALTY_SLOPE = 5e6

# ============================================================
# 3. 数据加载
# ============================================================

def load_typical_days(data_dir="实验结果_v3/06_数据"):
    pv_path = os.path.join(data_dir, "typical_pv_kmeans.csv")
    load_path = os.path.join(data_dir, "typical_load_kmeans.csv")
    weights_path = os.path.join(data_dir, "clustering_weights.json")

    pv_df = pd.read_csv(pv_path)
    load_df = pd.read_csv(load_path)

    with open(weights_path, 'r') as f:
        weights_data = json.load(f)
    weights = weights_data['kmeans']

    pv_data, load_data, w_list = {}, {}, []
    n_td = pv_df.shape[0]
    for td in range(n_td):
        td_str = str(td)
        pv_data[td] = pv_df.iloc[td].values.astype(float)
        load_data[td] = load_df.iloc[td].values.astype(float)
        w_list.append(weights[td_str])

    w_list = np.array(w_list)
    w_list = w_list / w_list.sum()
    return pv_data, load_data, w_list, n_td


# ============================================================
# 4. 内层 LP — 含电网购售电
# ============================================================

def build_and_solve_inner_lp(e_cap, p_cap, p_grid, pv_profile, load_profile, verbose=False):
    """
    对单个典型日求解最优运行调度（含电网购售电）。

    新增变量：P_buy[96], P_sell[96]
    新增约束：P_buy <= P_grid, P_sell <= P_grid
    修改功率平衡：PV + Σ(P_d-P_c) + P_buy - P_sell + P_short = Load + P_curt
    修改目标：购电成本(TOU) - 售电收入 + 原有项
    """
    n_ess = len(ESS_TYPES)
    n_t = N_T
    vars_per_ess = 3 * n_t  # P_c, P_d, SOC
    off_ess = lambda i: i * vars_per_ess
    off_short = n_ess * vars_per_ess
    off_curt = off_short + n_t
    off_buy = off_curt + n_t          # 新增
    off_sell = off_buy + n_t          # 新增
    n_vars = off_sell + n_t

    # === 目标函数 ===
    c = np.zeros(n_vars)
    for t in range(n_t):
        c[off_short + t] = P_SHORTAGE * DT
        c[off_curt + t] = P_CURTAIL * DT
        c[off_buy + t] = TOU_PRICE[t] * DT      # 购电成本
        c[off_sell + t] = -SELL_PRICE * DT       # 售电收入（负=减成本）

    for i, ess in enumerate(ESS_TYPES):
        base = off_ess(i)
        for t in range(n_t):
            c[base + t] = P_CYCLE * DT
            c[base + n_t + t] = P_CYCLE * DT

    # === 约束构建 ===
    A_ub_rows, b_ub_vals = [], []
    A_eq_rows, b_eq_vals = [], []

    def add_ub(row, val):
        A_ub_rows.append(row)
        b_ub_vals.append(val)

    def add_eq(row, val):
        A_eq_rows.append(row)
        b_eq_vals.append(val)

    # 储能约束（同阶段1）
    for i, ess in enumerate(ESS_TYPES):
        base = off_ess(i)
        is_active = e_cap[ess] > 0.01 and p_cap[ess] > 0.001

        if is_active:
            for t in range(n_t):
                row = np.zeros(n_vars)
                row[base + t] = 1.0
                add_ub(row, p_cap[ess])
                row = np.zeros(n_vars)
                row[base + n_t + t] = 1.0
                add_ub(row, p_cap[ess])
                row = np.zeros(n_vars)
                row[base + t] = 1.0
                add_ub(row, e_cap[ess] * PARAMS[ess]['cr_max'])
                row = np.zeros(n_vars)
                row[base + n_t + t] = 1.0
                add_ub(row, e_cap[ess] * PARAMS[ess]['dr_max'])

            soc_min = e_cap[ess] * PARAMS[ess]['soc_min']
            soc_max = e_cap[ess] * PARAMS[ess]['soc_max']
            soc_init = e_cap[ess] * (PARAMS[ess]['soc_min'] + PARAMS[ess]['soc_max']) / 2
            eta_c, eta_d = PARAMS[ess]['eta_c'], PARAMS[ess]['eta_d']

            for t in range(n_t):
                row = np.zeros(n_vars); row[base + 2*n_t + t] = -1.0
                add_ub(row, -soc_min)
                row = np.zeros(n_vars); row[base + 2*n_t + t] = 1.0
                add_ub(row, soc_max)

            for t in range(1, n_t):
                row = np.zeros(n_vars)
                row[base + 2*n_t + t] = 1.0
                row[base + 2*n_t + (t-1)] = -1.0
                row[base + t] = -eta_c * DT
                row[base + n_t + t] = (1.0 / eta_d) * DT
                add_eq(row, 0.0)

            row = np.zeros(n_vars); row[base + 2*n_t + 0] = 1.0
            add_eq(row, soc_init)
        else:
            for t in range(n_t):
                row = np.zeros(n_vars); row[base + t] = 1.0
                add_ub(row, 0.0)
                row = np.zeros(n_vars); row[base + n_t + t] = 1.0
                add_ub(row, 0.0)
                row = np.zeros(n_vars); row[base + 2*n_t + t] = 1.0
                add_ub(row, 0.0)
                row = np.zeros(n_vars); row[base + 2*n_t + t] = -1.0
                add_ub(row, 0.0)

    # 电网约束（新增）
    if p_grid > 0.01:
        for t in range(n_t):
            row = np.zeros(n_vars); row[off_buy + t] = 1.0
            add_ub(row, p_grid)
            row = np.zeros(n_vars); row[off_sell + t] = 1.0
            add_ub(row, p_grid)
    else:
        # P_grid=0: 购售电为0
        for t in range(n_t):
            row = np.zeros(n_vars); row[off_buy + t] = 1.0
            add_ub(row, 0.0)
            row = np.zeros(n_vars); row[off_sell + t] = 1.0
            add_ub(row, 0.0)

    # 功率平衡（修改：含购售电）
    for t in range(n_t):
        row = np.zeros(n_vars)
        for i in range(n_ess):
            base = off_ess(i)
            row[base + n_t + t] = 1.0    # P_discharge
            row[base + t] = -1.0          # -P_charge
        row[off_short + t] = 1.0          # +P_short
        row[off_curt + t] = -1.0          # -P_curt
        row[off_buy + t] = 1.0            # +P_buy
        row[off_sell + t] = -1.0          # -P_sell
        add_eq(row, load_profile[t] - pv_profile[t])

    # === 求解 ===
    A_ub = np.array(A_ub_rows) if A_ub_rows else np.zeros((0, n_vars))
    b_ub = np.array(b_ub_vals) if b_ub_vals else np.zeros(0)
    A_eq = np.array(A_eq_rows) if A_eq_rows else np.zeros((0, n_vars))
    b_eq = np.array(b_eq_vals) if b_eq_vals else np.zeros(0)

    try:
        result = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                         bounds=[(0, None)] * n_vars, method='highs',
                         options={'time_limit': 5})
    except Exception as e:
        if verbose: print(f"  LP solver error: {e}")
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
    P_short = x[off_short:off_short+n_t]
    P_curt = x[off_curt:off_curt+n_t]
    P_buy = x[off_buy:off_buy+n_t]
    P_sell = x[off_sell:off_sell+n_t]

    total_load = load_profile.sum() * DT
    total_short = P_short.sum() * DT
    ler = total_short / total_load if total_load > 0 else 0.0

    return {
        'daily_cost': result.fun,
        'ler': ler,
        'p_short_total': total_short,
        'p_curt_total': P_curt.sum() * DT,
        'p_buy_total': P_buy.sum() * DT,
        'p_sell_total': P_sell.sum() * DT,
        'schedule': schedule,
        'P_short': P_short, 'P_curt': P_curt,
        'P_buy': P_buy, 'P_sell': P_sell,
    }


# ============================================================
# 5. GA 评估函数（11维，含P_grid）
# ============================================================

def evaluate_individual(genes, pv_data, load_data, weights, n_td):
    """评估11维个体：5E + 5P + 1 P_grid"""
    e_cap = {}
    p_cap = {}
    for i, ess in enumerate(ESS_TYPES):
        e_cap[ess] = genes[i]
        p_cap[ess] = genes[5 + i]
    p_grid = genes[10]

    inner_results = {}
    for td in range(n_td):
        result = build_and_solve_inner_lp(e_cap, p_cap, p_grid, pv_data[td], load_data[td])
        if result is None:
            return (1e12,)
        inner_results[td] = result

    # LCC 计算（含电网）
    c_inv = 0.0
    for ess in ESS_TYPES:
        c_inv += PARAMS[ess]['inv_e'] * e_cap[ess] + PARAMS[ess]['inv_p'] * p_cap[ess]
    c_inv += GRID_INV_COST * p_grid  # 电网投资

    c_om = 0.0
    for ess in ESS_TYPES:
        c_om += PARAMS[ess]['om_daily'] * e_cap[ess] * 365 * T_PROJ
    c_om += GRID_OM_COST_YEAR * T_PROJ  # 电网运维

    c_rep = 0.0
    for ess in ESS_TYPES:
        n_repl = max(0, int(np.ceil(T_PROJ / PARAMS[ess]['cal_life'])) - 1)
        inv_ess = PARAMS[ess]['inv_e'] * e_cap[ess] + PARAMS[ess]['inv_p'] * p_cap[ess]
        c_rep += PARAMS[ess]['rep_ratio'] * inv_ess * n_repl

    c_res = 0.0
    for ess in ESS_TYPES:
        inv_ess = PARAMS[ess]['inv_e'] * e_cap[ess] + PARAMS[ess]['inv_p'] * p_cap[ess]
        c_res += PARAMS[ess]['res_ratio'] * inv_ess

    c_run = 0.0
    ler_weighted = 0.0
    total_buy = 0.0
    total_sell = 0.0
    for td in range(n_td):
        r = inner_results[td]
        c_run += weights[td] * r['daily_cost'] * 365 * T_PROJ
        ler_weighted += weights[td] * r['ler']
        total_buy += weights[td] * r['p_buy_total']
        total_sell += weights[td] * r['p_sell_total']

    lcc = c_inv + c_om + c_rep - c_res + c_run

    if ler_weighted > LER_THRESHOLD:
        lcc += LER_PENALTY_BASE + LER_PENALTY_SLOPE * (ler_weighted - LER_THRESHOLD)

    return (lcc,)


# ============================================================
# 6. GA（与阶段1相同结构，11维）
# ============================================================

def clamp_to_bounds_11(individual):
    """11维基因裁剪"""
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
        e_val = individual[i]
        p_val = individual[5 + i]
        max_cr = max(PARAMS[ess]['cr_max'], PARAMS[ess]['dr_max'])
        if p_val > e_val * max_cr and e_val > 0:
            individual[5 + i] = e_val * max_cr
        if e_val <= 0.01:
            individual[5 + i] = 0.0
    return individual

def initialize_population(pop_size):
    pop = np.zeros((pop_size, 11))
    for i in range(10):
        ess_idx = i % 5
        ess = ESS_TYPES[ess_idx]
        key = 'E' if i < 5 else 'P'
        lo, hi = BOUNDS[ess][key]
        if key == 'E':
            pop[:, i] = np.random.uniform(lo, hi, pop_size)
        else:
            e_vals = pop[:, ess_idx]
            p_lo = np.maximum(lo, e_vals * 0.02)
            p_hi = np.minimum(hi, e_vals * PARAMS[ess]['cr_max'])
            p_hi = np.maximum(p_lo + 1, p_hi)
            pop[:, i] = np.random.uniform(p_lo, p_hi, pop_size)
    # P_grid 初始化
    pop[:, 10] = np.random.uniform(*BOUNDS['GRID']['P'], pop_size)
    return pop

def tournament_select(population, fitness, k=3):
    n = len(population)
    idx = np.random.randint(0, n, (n, k))
    best_in_group = np.argmin(fitness[idx], axis=1)
    return population[idx[np.arange(n), best_in_group]]

def blend_crossover(parent1, parent2, alpha=0.5):
    child1, child2 = np.zeros_like(parent1), np.zeros_like(parent1)
    for i in range(len(parent1)):
        lo, hi = min(parent1[i], parent2[i]), max(parent1[i], parent2[i])
        delta = (hi - lo) * alpha
        child1[i] = np.random.uniform(max(0, lo - delta), hi + delta)
        child2[i] = np.random.uniform(max(0, lo - delta), hi + delta)
    return child1, child2

def gaussian_mutation(individual, mutation_prob=0.3, sigma_rel=0.1):
    mutant = individual.copy()
    for i in range(11):
        if np.random.random() < mutation_prob:
            if i < 10:
                ess_idx = i % 5
                ess = ESS_TYPES[ess_idx]
                key = 'E' if i < 5 else 'P'
                lo, hi = BOUNDS[ess][key]
            else:
                lo, hi = BOUNDS['GRID']['P']
            sigma = sigma_rel * (hi - lo)

            if 5 <= i < 10 and np.random.random() < 0.5:
                e_val = mutant[i - 5]
                target_p = e_val * 0.08
                mutant[i] = mutant[i] + 0.5 * (target_p - mutant[i])
                mutant[i] = np.clip(mutant[i], max(0, lo), hi)
            else:
                mutant[i] += np.random.normal(0, sigma)
                mutant[i] = np.clip(mutant[i], max(0, lo), hi)
    return mutant


def run_ga(pv_data, load_data, weights, n_td,
           pop_size=30, generations=25, log_dir=None, verbose=True):
    pop = initialize_population(pop_size)
    fitness = np.zeros(pop_size)
    convergence = []
    best_ever_genes, best_ever_fitness = None, float('inf')

    for gen in range(generations):
        for i in range(pop_size):
            pop[i] = correct_genes_11(pop[i])
            fitness[i] = evaluate_individual(pop[i], pv_data, load_data, weights, n_td)[0]

        elite_indices = np.argsort(fitness)[:2]
        elites = pop[elite_indices].copy()
        gen_best = fitness[elite_indices[0]]

        convergence.append({'gen': gen, 'best_fitness': float(gen_best),
                           'avg_fitness': float(fitness.mean())})

        if gen_best < best_ever_fitness:
            best_ever_fitness = gen_best
            best_ever_genes = pop[elite_indices[0]].copy()

        if verbose:
            print(f"  Gen {gen:3d}: best={gen_best:>14.2f}  avg={fitness.mean():>14.2f}")

        selected = tournament_select(pop, fitness, k=3)
        next_pop = []
        for i in range(0, pop_size, 2):
            if np.random.random() < 0.7:
                c1, c2 = blend_crossover(selected[i], selected[min(i+1, pop_size-1)])
                next_pop.append(c1); next_pop.append(c2)
            else:
                next_pop.append(selected[i].copy())
                next_pop.append(selected[min(i+1, pop_size-1)].copy())
        for i in range(2, len(next_pop)):
            next_pop[i] = gaussian_mutation(next_pop[i])
        for j in range(2):
            next_pop[j] = elites[j]
        pop = np.array(next_pop[:pop_size])

    # 最终结果
    best_genes = correct_genes_11(best_ever_genes)
    e_cap = {}; p_cap = {}
    for i, ess in enumerate(ESS_TYPES):
        e_cap[ess] = float(best_genes[i])
        p_cap[ess] = float(best_genes[5 + i])
    p_grid = float(best_genes[10])

    inner_results = {}
    for td in range(n_td):
        inner_results[td] = build_and_solve_inner_lp(e_cap, p_cap, p_grid, pv_data[td], load_data[td])

    c_inv = sum(PARAMS[ess]['inv_e'] * e_cap[ess] + PARAMS[ess]['inv_p'] * p_cap[ess] for ess in ESS_TYPES)
    c_inv += GRID_INV_COST * p_grid
    c_om = sum(PARAMS[ess]['om_daily'] * e_cap[ess] * 365 * T_PROJ for ess in ESS_TYPES)
    c_om += GRID_OM_COST_YEAR * T_PROJ
    c_rep = 0.0
    for ess in ESS_TYPES:
        n_repl = max(0, int(np.ceil(T_PROJ / PARAMS[ess]['cal_life'])) - 1)
        c_rep += PARAMS[ess]['rep_ratio'] * (PARAMS[ess]['inv_e']*e_cap[ess] + PARAMS[ess]['inv_p']*p_cap[ess]) * n_repl
    c_res = sum(PARAMS[ess]['res_ratio'] * (PARAMS[ess]['inv_e']*e_cap[ess] + PARAMS[ess]['inv_p']*p_cap[ess]) for ess in ESS_TYPES)
    c_run = 0.0; ler_w = 0.0
    for td in range(n_td):
        r = inner_results[td]
        c_run += weights[td] * r['daily_cost'] * 365 * T_PROJ
        ler_w += weights[td] * r['ler']
    lcc = c_inv + c_om + c_rep - c_res + c_run

    result = {
        'e_cap': e_cap, 'p_cap': p_cap, 'p_grid': p_grid,
        'lcc': float(lcc), 'ler_weighted': float(ler_w),
        'cost_breakdown': {'INV': float(c_inv), 'OM': float(c_om), 'REP': float(c_rep),
                          'RES': float(c_res), 'RUN': float(c_run), 'LCC_total': float(lcc)},
        'convergence': convergence,
        'annual_buy': sum(weights[td]*inner_results[td]['p_buy_total'] for td in range(n_td)) * 365,
        'annual_sell': sum(weights[td]*inner_results[td]['p_sell_total'] for td in range(n_td)) * 365,
    }

    if log_dir:
        os.makedirs(log_dir, exist_ok=True)
        # Save schedule for typical day 1 (highest PV) for plotting
        td_plot = 1
        r = inner_results[td_plot]
        schedule_data = {
            'P_pv': pv_data[td_plot].tolist(),
            'P_load': load_data[td_plot].tolist(),
            'P_buy': r['P_buy'].tolist(),
            'P_sell': r['P_sell'].tolist(),
            'P_short': r['P_short'].tolist(),
            'P_curt': r['P_curt'].tolist(),
        }
        for ess in ESS_TYPES:
            schedule_data[f'{ess}_SOC'] = r['schedule'][ess]['SOC'].tolist()
            schedule_data[f'{ess}_P_charge'] = r['schedule'][ess]['P_charge'].tolist()
            schedule_data[f'{ess}_P_discharge'] = r['schedule'][ess]['P_discharge'].tolist()
        result['schedule_td1'] = schedule_data

        with open(os.path.join(log_dir, 'result.json'), 'w') as f:
            json.dump(result, f, indent=2, ensure_ascii=False, default=str)

    return result


# ============================================================
# 7. 主入口：参数校准
# ============================================================

if __name__ == '__main__':
    import os
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    data_dir = "../../实验结果_v3/06_数据"
    log_dir = "../04_运行日志/phase2_grid"

    print("=" * 60)
    print("阶段2：电网交互模式双层优化")
    print("=" * 60)
    print(f"\n电网参数（待调试）:")
    print(f"  SELL_PRICE = {SELL_PRICE} 元/kWh")
    print(f"  GRID_INV_COST = {GRID_INV_COST} 元/kW")
    print(f"  GRID_OM = {GRID_OM_COST_YEAR} 元/年")
    print(f"  购电价: 谷0.35/平0.70/峰1.20/尖峰1.50 元/kWh")

    print("\n加载数据...")
    pv_data, load_data, weights, n_td = load_typical_days(data_dir)
    print(f"  典型日数: {n_td}, 权重: {weights}")

    # 步骤1：校准售电价 — 测试套利风险
    print("\n" + "=" * 60)
    print("调试步骤1：售电价套利测试")
    print("=" * 60)

    # 测试：P_grid=500kW, 无储能 → LP是否会套利？
    e_test = {ess: 0.0 for ess in ESS_TYPES}
    p_test = {ess: 0.0 for ess in ESS_TYPES}
    p_grid_test = 500.0

    for td in range(n_td):
        r = build_and_solve_inner_lp(e_test, p_test, p_grid_test, pv_data[td], load_data[td])
        if r:
            buy_cost = sum(r['P_buy'][t] * TOU_PRICE[t] * DT for t in range(N_T))
            sell_rev = sum(r['P_sell'][t] * SELL_PRICE * DT for t in range(N_T))
            print(f"  Day{td}: 购电={r['p_buy_total']:.1f}kWh 售电={r['p_sell_total']:.1f}kWh "
                  f"净成本={r['daily_cost']:.1f}元 购电支出={buy_cost:.1f}元 售电收入={sell_rev:.1f}元")
            if r['p_sell_total'] > 0 and r['p_buy_total'] > 0:
                print(f"    [WARN] 同时有购电和售电！可能存在套利行为")

    # 步骤2：扫描 P_grid 和 LFP 的组合
    print("\n" + "=" * 60)
    print("调试步骤2：Grid vs LFP 替代关系扫描")
    print("=" * 60)
    print(f"{'P_grid':>8s}  {'E_LFP':>8s}  {'LER':>7s}  {'LCC':>10s}  {'年购电':>10s}  {'年售电':>10s}  {'INV':>8s}  {'RUN':>8s}")
    print("-" * 85)
    for p_grid_kw in [0, 50, 100, 150, 200, 300, 400, 500]:
        # 对每个P_grid，找到近似最优LFP
        best_lcc = float('inf')
        best_result = None
        for e_lfp in [0, 1000, 2000, 2500, 3000, 3300, 3500, 4000]:
            e_cap = {'LFP': float(e_lfp), 'VRB': 0.0, 'H2': 0.0, 'SC': 0.0, 'FW': 0.0}
            p_cap = {'LFP': float(e_lfp * 0.044), 'VRB': 0.0, 'H2': 0.0, 'SC': 0.0, 'FW': 0.0}

            inner_results = {}
            for td in range(n_td):
                inner_results[td] = build_and_solve_inner_lp(e_cap, p_cap, p_grid_kw, pv_data[td], load_data[td])

            c_inv = sum(PARAMS[ess]['inv_e'] * e_cap[ess] + PARAMS[ess]['inv_p'] * p_cap[ess] for ess in ESS_TYPES)
            c_inv += GRID_INV_COST * p_grid_kw
            c_om = sum(PARAMS[ess]['om_daily'] * e_cap[ess] * 365 * T_PROJ for ess in ESS_TYPES)
            c_om += GRID_OM_COST_YEAR * T_PROJ
            c_rep = 0.0
            for ess in ESS_TYPES:
                n_repl = max(0, int(np.ceil(T_PROJ / PARAMS[ess]['cal_life'])) - 1)
                c_rep += PARAMS[ess]['rep_ratio'] * (PARAMS[ess]['inv_e']*e_cap[ess] + PARAMS[ess]['inv_p']*p_cap[ess]) * n_repl
            c_res = sum(PARAMS[ess]['res_ratio'] * (PARAMS[ess]['inv_e']*e_cap[ess] + PARAMS[ess]['inv_p']*p_cap[ess]) for ess in ESS_TYPES)
            c_run = 0.0; ler_w = 0.0; ann_buy = 0.0; ann_sell = 0.0
            for td in range(n_td):
                r = inner_results[td]
                c_run += weights[td] * r['daily_cost'] * 365 * T_PROJ
                ler_w += weights[td] * r['ler']
                ann_buy += weights[td] * r['p_buy_total'] * 365
                ann_sell += weights[td] * r['p_sell_total'] * 365
            lcc = c_inv + c_om + c_rep - c_res + c_run
            if ler_w > 0.01:
                lcc += LER_PENALTY_BASE + LER_PENALTY_SLOPE * (ler_w - 0.01)
            if lcc < best_lcc:
                best_lcc = lcc
                best_result = (e_lfp, ler_w, c_inv, c_run, ann_buy, ann_sell)

        if best_result:
            print(f"{p_grid_kw:8.0f}  {best_result[0]:8.0f}  {best_result[1]*100:6.2f}%  "
                  f"{best_lcc/1e4:9.2f}万  {best_result[4]:9.0f}  {best_result[5]:9.0f}  "
                  f"{best_result[2]/1e4:7.2f}万  {best_result[3]/1e4:7.2f}万")

    print("\n" + "=" * 60)
    print("步骤3：运行 GA 优化 (11维)")
    print("=" * 60)
    result = run_ga(pv_data, load_data, weights, n_td,
                    pop_size=30, generations=25, log_dir=log_dir, verbose=True)

    print(f"\n{'='*60}")
    print("最优结果")
    print(f"{'='*60}")
    print(f"  配置:")
    for ess in ESS_TYPES:
        print(f"    {ess}: E={result['e_cap'][ess]:.2f} kWh, P={result['p_cap'][ess]:.2f} kW")
    print(f"    P_grid: {result['p_grid']:.2f} kW")
    print(f"  加权LER: {result['ler_weighted']*100:.4f}%")
    print(f"  LCC: {result['lcc']/1e4:.2f} 万元")
    print(f"  年购电: {result['annual_buy']:.0f} kWh")
    print(f"  年售电: {result['annual_sell']:.0f} kWh")
    print(f"  成本分解:")
    for k, v in result['cost_breakdown'].items():
        print(f"    {k}: {v/1e4:.2f} 万元")
