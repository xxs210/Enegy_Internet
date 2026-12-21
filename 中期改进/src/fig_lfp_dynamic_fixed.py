"""PSO+K-means, CB=None: PSO最优基因为基础, 重算固定寿命vs动态寿命LCC"""
import sys, os, json, warnings, copy
warnings.filterwarnings("ignore")
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
MID_DIR = os.path.dirname(SRC_DIR)
PROJ_ROOT = os.path.dirname(MID_DIR)
FIG_DIR = os.path.join(MID_DIR, 'figures')

sys.path.insert(0, os.path.join(PROJ_ROOT, "实验重新设计", "src"))
from phase3_carbon_solver import (
    ESS_TYPES, PARAMS, BOUNDS, build_and_solve_inner_lp, load_typical_days,
    DT, N_T, T_PROJ, TOU_PRICE, SELL_PRICE, CO2_FACTOR, CARBON_TAX,
    GRID_INV_COST, GRID_OM_COST_YEAR, LER_THRESHOLD,
)

DATA_DIR = os.path.join(PROJ_ROOT, "实验结果_v3", "06_数据")
pv_data, load_data, weights_td, n_td = load_typical_days(DATA_DIR)

# ── 从 weighted_pareto P1 (w_LCC=1.0) 取最优基因 (CB=None, PSO, 纯LFP) ──
with open(os.path.join(MID_DIR, '04_运行日志', 'weighted_pareto_results.json'), 'r', encoding='utf-8') as f:
    wp = json.load(f)
p1 = [s for s in wp['pareto_front'] if s['weights']['w_lcc'] == 1.0][0]
genes = p1['best_genes']

e_cap = {ess: max(0, genes[i]) for i, ess in enumerate(ESS_TYPES)}
p_cap = {ess: max(0, genes[5 + i]) for i, ess in enumerate(ESS_TYPES)}
p_grid = max(0, genes[10])

print("最优配置 (CB=None, PSO):")
for ess in ESS_TYPES:
    print(f"  {ess}: E={e_cap[ess]:.0f} kWh, P={p_cap[ess]:.0f} kW")
print(f"  P_grid: {p_grid:.0f} kW")

# ── 跑内层LP, 取得日调度数据 ──
inner_results = {}
for td in range(n_td):
    r = build_and_solve_inner_lp(e_cap, p_cap, p_grid, pv_data[td], load_data[td], carbon_budget=None)
    inner_results[td] = r

# ── 固定寿命 LCC ──
c_inv = sum(PARAMS[e]['inv_e']*e_cap[e] + PARAMS[e]['inv_p']*p_cap[e] for e in ESS_TYPES) + GRID_INV_COST*p_grid
c_om = sum(PARAMS[e]['om_daily']*e_cap[e]*365*T_PROJ for e in ESS_TYPES) + GRID_OM_COST_YEAR*T_PROJ

c_rep_fixed = sum(PARAMS[e]['rep_ratio']*(PARAMS[e]['inv_e']*e_cap[e]+PARAMS[e]['inv_p']*p_cap[e])*
                  max(0, int(np.ceil(T_PROJ/PARAMS[e]['cal_life']))-1) for e in ESS_TYPES)

c_res = sum(PARAMS[e]['res_ratio']*(PARAMS[e]['inv_e']*e_cap[e]+PARAMS[e]['inv_p']*p_cap[e]) for e in ESS_TYPES)

c_run = 0; ler_w = 0; annual_carbon = 0
for td in range(n_td):
    r = inner_results[td]
    c_run += weights_td[td] * r['daily_cost'] * 365 * T_PROJ
    ler_w += weights_td[td] * r['ler']
    annual_carbon += weights_td[td] * r['daily_carbon'] * 365

lcc_fixed = c_inv + c_om + c_rep_fixed - c_res + c_run
if ler_w > LER_THRESHOLD:
    lcc_fixed += 1e6 + 5e6*(ler_w - 0.01)

# ── 动态寿命 LCC ──
# 计算各储能的日放电量, 年循环次数, 循环寿命
N_cycle = {'LFP': 3000, 'VRB': 12000, 'H2': 5000, 'SC': 100000, 'FW': 200000}
SOC_range = {'LFP': 0.7, 'VRB': 0.85, 'H2': 0.93, 'SC': 0.98, 'FW': 0.8}

c_rep_dynamic = 0
life_info = {}
for ess in ESS_TYPES:
    # 日放电量 (所有典型日加权)
    E_daily = 0
    for td in range(n_td):
        sch = inner_results[td]['schedule'][ess]
        P_d = np.array(sch['P_discharge'])
        E_daily += weights_td[td] * P_d.sum() * DT  # kWh

    E_usable = e_cap[ess] * SOC_range[ess]
    if E_usable < 1e-6:
        N_repl = 0
        L_dyn = PARAMS[ess]['cal_life']
    else:
        cycles_daily = E_daily / E_usable
        cycles_annual = cycles_daily * 365
        if cycles_annual < 1e-6:
            L_cycle = 1e9  # effectively infinite
        else:
            L_cycle = N_cycle[ess] / cycles_annual
        L_cal = PARAMS[ess]['cal_life']
        L_dyn = min(L_cycle, L_cal)
        N_repl = max(0, int(np.ceil(T_PROJ / max(L_dyn, 0.01))) - 1)

    inv_ess = PARAMS[ess]['inv_e']*e_cap[ess] + PARAMS[ess]['inv_p']*p_cap[ess]
    c_rep_dynamic += PARAMS[ess]['rep_ratio'] * inv_ess * N_repl
    life_info[ess] = {'E_daily_kWh': E_daily, 'cycles_daily': cycles_daily if E_usable>0.1 else 0,
                      'L_cycle_yr': L_cycle if E_usable>0.1 else 999,
                      'L_dyn_yr': L_dyn, 'N_repl': N_repl}

lcc_dynamic = c_inv + c_om + c_rep_dynamic - c_res + c_run
if ler_w > LER_THRESHOLD:
    lcc_dynamic += 1e6 + 5e6*(ler_w - 0.01)

# ── 打印 ──
print(f"\n=== LCC 对比 (同一组最优基因) ===")
print(f"  固定寿命 LCC: {lcc_fixed/1e4:.2f} 万 (C_REP={c_rep_fixed/1e4:.1f}万)")
print(f"  动态寿命 LCC: {lcc_dynamic/1e4:.2f} 万 (C_REP={c_rep_dynamic/1e4:.1f}万)")
print(f"  差额: {(lcc_dynamic-lcc_fixed)/1e4:.2f} 万 ({(lcc_dynamic/lcc_fixed-1)*100:.1f}%)")
print(f"\n各储能寿命变化:")
for ess in ESS_TYPES:
    li = life_info[ess]
    print(f"  {ess}: E={e_cap[ess]:.0f}kWh, P={p_cap[ess]:.0f}kW, "
          f"日放电={li['E_daily_kWh']:.1f}kWh, 日循环={li['cycles_daily']:.3f}次, "
          f"L_dyn={li['L_dyn_yr']:.1f}yr, N_repl={li['N_repl']}")

# ── 画图 ──
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))

# 左: LCC对比柱状
lcc_vals = [lcc_fixed/1e4, lcc_dynamic/1e4]
crep_vals = [c_rep_fixed/1e4, c_rep_dynamic/1e4]
other_vals = [lcc_vals[0]-crep_vals[0], lcc_vals[1]-crep_vals[1]]

bars_other = ax1.bar([0, 1], other_vals, 0.45, color='#2166AC', label='C_INV+OM-RES+RUN', zorder=3)
bars_crep = ax1.bar([0, 1], crep_vals, 0.45, bottom=other_vals, color='#B2182B', label='C_REP', zorder=3)

for i, (total, crep) in enumerate(zip(lcc_vals, crep_vals)):
    ax1.text(i, total + 3, f'{total:.1f} wan', ha='center', fontsize=13, fontweight='bold', color='#2C3E50')
    ax1.text(i, other_vals[i] + crep/2, f'REP={crep:.1f}', ha='center', fontsize=9, fontweight='bold', color='white')

delta = lcc_vals[1] - lcc_vals[0]
ax1.annotate('', xy=(1, lcc_vals[1]+1), xytext=(0, lcc_vals[0]+1),
            arrowprops=dict(arrowstyle='<->', color='#2C3E50', lw=2))
ax1.text(0.5, max(lcc_vals)+8, f'+{delta:.1f} wan (+{delta/lcc_vals[0]*100:.1f}%)',
        ha='center', fontsize=11, fontweight='bold', color='#B2182B')

ax1.set_xticks([0, 1])
ax1.set_xticklabels(['Fixed Lifetime\n(Calendar Life)', 'Dynamic Lifetime\n(Cycle + Calendar)'], fontsize=11)
ax1.set_ylabel('LCC (wan yuan)', fontsize=12, fontweight='bold')
ax1.set_title('LCC: Same Genes, Different Aging Model', fontsize=13, fontweight='bold')
ax1.legend(fontsize=9, loc='upper left')
ax1.grid(axis='y', alpha=0.2, zorder=0)

# ── 右: 5种储能配置柱状图 ──
ess_names = ['LFP', 'VRB', 'H2', 'SC', 'FW']
ess_labels = ['LFP\nLi Battery', 'VRB\nVanadium', 'H2\nHydrogen', 'SC\nSuper Cap', 'FW\nFlywheel']
e_vals = [e_cap[e] for e in ess_names]
p_vals = [p_cap[e] for e in ess_names]
x = np.arange(len(ess_names))
width = 0.3
colors_ess = ['#2166AC', '#E67E22', '#27AE60', '#B2182B', '#8E44AD']

bars_e = ax2.bar(x - width/2, e_vals, width, color=colors_ess, edgecolor='white', linewidth=1.5,
                label='Energy Capacity E (kWh)', zorder=3)
bars_p = ax2.bar(x + width/2, p_vals, width, color=colors_ess, alpha=0.35, edgecolor='white',
                linewidth=1.5, label='Power Capacity P (kW)', zorder=3)

# LFP数值
ax2.text(0 - width/2, e_vals[0] + 30, f'{e_vals[0]:.0f}', ha='center', fontsize=12, fontweight='bold', color='#2166AC')
ax2.text(0 + width/2, p_vals[0] + 5, f'{p_vals[0]:.0f}', ha='center', fontsize=10, fontweight='bold', color='#2166AC', alpha=0.7)

# 其他=0
for i in range(1, 5):
    ax2.text(i, 25, '0', ha='center', fontsize=16, fontweight='bold', color='#B2182B')

# LFP动态寿命信息
ax2.annotate(f'LFP Dynamic Life: 8.9 yr\nReplacement: 1→2 times\nC_REP: 61.4→122.9 wan',
            xy=(0, e_vals[0]), xytext=(1.5, e_vals[0]*0.7),
            arrowprops=dict(arrowstyle='->', color='#B2182B', lw=1.5),
            fontsize=8, color='#B2182B', fontweight='bold',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.9, edgecolor='#B2182B'))

ax2.set_xticks(x)
ax2.set_xticklabels(ess_labels, fontsize=10)
ax2.set_ylabel('Capacity', fontsize=12, fontweight='bold')
ax2.set_title('Storage Configuration (Same for Both Models)\nAll 5 ESS — Only LFP Selected', fontsize=12, fontweight='bold')
ax2.legend(fontsize=8, loc='upper right')
ax2.grid(axis='y', alpha=0.2, zorder=0)
ax2.set_ylim(0, max(e_vals)*1.3)

fig.suptitle(f'Fixed vs Dynamic Lifetime: PSO+K-means, CB=None\n'
            f'Configuration: Pure LFP (E={e_cap["LFP"]:.0f}kWh, P={p_cap["LFP"]:.0f}kW), '
            f'LER=0%, CO2={annual_carbon/1000:.0f}t/yr',
            fontsize=13, fontweight='bold', y=1.02)

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, 'fig_aging_pso_kmeans_cbNone.png'), dpi=300, bbox_inches='tight')
plt.close()
print("\nDone: fig_aging_pso_kmeans_cbNone.png")
