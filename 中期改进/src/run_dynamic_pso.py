"""动态寿命模型下跑 PSO (CB=None, K-means) — 让优化器自己选配置"""
import sys, os, json, time, warnings, copy
warnings.filterwarnings("ignore")
import numpy as np

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
MID_DIR = os.path.dirname(SRC_DIR)
PROJ_ROOT = os.path.dirname(MID_DIR)
sys.path.insert(0, os.path.join(PROJ_ROOT, "实验重新设计", "src"))
sys.path.insert(0, SRC_DIR)

from solvers_pso_de import run_pso
from phase3_carbon_solver import (
    ESS_TYPES, PARAMS, BOUNDS, build_and_solve_inner_lp, load_typical_days,
    DT, N_T, T_PROJ, TOU_PRICE, SELL_PRICE, CO2_FACTOR, CARBON_TAX,
    GRID_INV_COST, GRID_OM_COST_YEAR, LER_THRESHOLD,
)

DATA_DIR = os.path.join(PROJ_ROOT, "实验结果_v3", "06_数据")
pv_data, load_data, weights_td, n_td = load_typical_days(DATA_DIR)

# 动态寿命参数
N_CYCLE = {'LFP': 3000, 'VRB': 12000, 'H2': 5000, 'SC': 100000, 'FW': 200000}
SOC_RANGE = {'LFP': 0.7, 'VRB': 0.85, 'H2': 0.93, 'SC': 0.98, 'FW': 0.8}

def compute_dynamic_lcc(genes):
    e_cap = {ess: max(0, genes[i]) for i, ess in enumerate(ESS_TYPES)}
    p_cap = {ess: max(0, genes[5+i]) for i, ess in enumerate(ESS_TYPES)}
    p_grid = max(0, genes[10])

    # 跑LP
    inner = {}
    for td in range(n_td):
        r = build_and_solve_inner_lp(e_cap, p_cap, p_grid, pv_data[td], load_data[td], carbon_budget=None)
        if r is None:
            return (1e12,)
        inner[td] = r

    # 投资/运维/残值 (不变)
    c_inv = sum(PARAMS[e]['inv_e']*e_cap[e]+PARAMS[e]['inv_p']*p_cap[e] for e in ESS_TYPES)+GRID_INV_COST*p_grid
    c_om = sum(PARAMS[e]['om_daily']*e_cap[e]*365*T_PROJ for e in ESS_TYPES)+GRID_OM_COST_YEAR*T_PROJ
    c_res = sum(PARAMS[e]['res_ratio']*(PARAMS[e]['inv_e']*e_cap[e]+PARAMS[e]['inv_p']*p_cap[e]) for e in ESS_TYPES)

    # 动态更换成本
    c_rep = 0
    for ess in ESS_TYPES:
        E_daily = sum(weights_td[td]*np.array(inner[td]['schedule'][ess]['P_discharge']).sum()*DT for td in range(n_td))
        E_usable = e_cap[ess]*SOC_RANGE[ess]
        if E_usable > 0.1 and E_daily > 0.01:
            cycles_daily = E_daily/E_usable
            cycles_annual = cycles_daily*365
            L_cycle = N_CYCLE[ess]/cycles_annual
            L_dyn = min(L_cycle, PARAMS[ess]['cal_life'])
        else:
            L_dyn = PARAMS[ess]['cal_life']
        N_repl = max(0, int(np.ceil(T_PROJ/max(L_dyn, 0.01)))-1)
        inv_ess = PARAMS[ess]['inv_e']*e_cap[ess]+PARAMS[ess]['inv_p']*p_cap[ess]
        c_rep += PARAMS[ess]['rep_ratio']*inv_ess*N_repl

    # 运行成本 + LER惩罚
    c_run = 0; ler_w = 0
    for td in range(n_td):
        r = inner[td]
        c_run += weights_td[td]*r['daily_cost']*365*T_PROJ
        ler_w += weights_td[td]*r['ler']

    lcc = c_inv + c_om + c_rep - c_res + c_run
    if ler_w > LER_THRESHOLD:
        lcc += 1e6 + 5e6*(ler_w-0.01)
    return (float(lcc),)

def correct_genes(genes):
    for i in range(len(genes)):
        genes[i] = max(0, genes[i])
    # E/P 边界
    for i, ess in enumerate(ESS_TYPES):
        genes[i] = np.clip(genes[i], BOUNDS[ess]['E'][0], BOUNDS[ess]['E'][1])
        genes[5+i] = np.clip(genes[5+i], BOUNDS[ess]['P'][0], BOUNDS[ess]['P'][1])
    genes[10] = np.clip(genes[10], BOUNDS['GRID']['P'][0], BOUNDS['GRID']['P'][1])
    return genes

# 构建边界
lo, hi = [], []
for ess in ESS_TYPES:
    lo.append(BOUNDS[ess]['E'][0]); hi.append(BOUNDS[ess]['E'][1])
for ess in ESS_TYPES:
    lo.append(BOUNDS[ess]['P'][0]); hi.append(BOUNDS[ess]['P'][1])
lo.append(BOUNDS['GRID']['P'][0]); hi.append(BOUNDS['GRID']['P'][1])

pop = 20; gen = 20
if '--quick' in sys.argv:
    pop = 5; gen = 5
print(f"Running PSO with Dynamic Lifetime (CB=None, pop={pop}, gen={gen})...")
t0 = time.time()
result = run_pso(compute_dynamic_lcc, correct_genes, list(zip(lo, hi)), 11,
                 pop_size=pop, generations=gen, w_start=0.9, w_end=0.4, verbose=True)
elapsed = (time.time()-t0)/60

best = result['best_genes']
e_cap = {ess: max(0, best[i]) for i, ess in enumerate(ESS_TYPES)}
p_cap = {ess: max(0, best[5+i]) for i, ess in enumerate(ESS_TYPES)}
p_grid = max(0, best[10])

print(f"\nDynamic PSO finished in {elapsed:.1f}min")
print(f"Best fitness: {result['best_fitness']:.2f}")
print("Configuration:")
for ess in ESS_TYPES:
    print(f"  {ess}: E={e_cap[ess]:.0f} kWh, P={p_cap[ess]:.0f} kW")
print(f"  P_grid: {p_grid:.0f} kW")

# 保存结果
dynamic_result = {
    'best_genes': [float(v) for v in best],
    'best_fitness': float(result['best_fitness']),
    'e_cap': {ess: float(e_cap[ess]) for ess in ESS_TYPES},
    'p_cap': {ess: float(p_cap[ess]) for ess in ESS_TYPES},
    'p_grid': float(p_grid),
    'elapsed_min': elapsed,
}

with open(os.path.join(MID_DIR, '04_运行日志', 'dynamic_pso_cbNone.json'), 'w', encoding='utf-8') as f:
    json.dump(dynamic_result, f, ensure_ascii=False, indent=2)
print("Saved: dynamic_pso_cbNone.json")
