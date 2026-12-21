"""Pareto前沿解的调度对比图：P1(低成本) vs P4(中间) vs P7(零碳)"""
import sys, os, json, warnings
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
sys.path.insert(0, os.path.join(PROJ_ROOT, "实验重新设计", "src"))

from phase3_carbon_solver import (
    build_and_solve_inner_lp, load_typical_days,
    ESS_TYPES, PARAMS, DT, N_T, T_PROJ,
    TOU_PRICE, SELL_PRICE, GRID_INV_COST, GRID_OM_COST_YEAR,
)

DATA_DIR = os.path.join(PROJ_ROOT, "实验结果_v3", "06_数据")
FIG_DIR = os.path.join(MID_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

# 加载Pareto结果
with open(os.path.join(MID_DIR, "04_运行日志", "weighted_pareto_results.json"), "r", encoding="utf-8") as f:
    wp = json.load(f)

# 加载典型日数据
pv_data, load_data, weights_td, n_td = load_typical_days(DATA_DIR)

# 选3个代表解：P1低成本, P4中间, P7零碳
pf = wp["pareto_front"]
pf_sorted = sorted(pf, key=lambda s: s["objectives"]["lcc"])
selected = {
    "P1 (268万, 137t/yr, 低成本高排放)": pf_sorted[0],
    "P4 (347万, 22t/yr, 均衡)": pf_sorted[3],
    "P7 (424万, 0t/yr, 零碳)": pf_sorted[-1],
}

HOURS = np.linspace(0, 23.75, 96)
CLUSTER_NAMES = ["Low-Irradiance Day", "Medium-Irradiance Day", "High-Irradiance Day"]

# 为每个解跑LP取调度
dispatch_cache = {}
for label, sol in selected.items():
    genes = sol["best_genes"]
    e_cap = {ess: max(0, genes[i]) for i, ess in enumerate(ESS_TYPES)}
    p_cap = {ess: max(0, genes[5 + i]) for i, ess in enumerate(ESS_TYPES)}
    p_grid = max(0, genes[10])

    td_results = []
    for td in range(n_td):
        r = build_and_solve_inner_lp(e_cap, p_cap, p_grid, pv_data[td], load_data[td], carbon_budget=None)
        td_results.append(r)
    dispatch_cache[label] = {
        "e_cap": e_cap, "p_cap": p_cap, "p_grid": p_grid,
        "td_results": td_results,
    }

# ============================================================
# 画图：3行(P1/P4/P7) × 4列(指标)
# ============================================================
N_ROWS = 3  # 3个解
N_COLS = 4  # 4种曲线
fig, axes = plt.subplots(N_ROWS, N_COLS, figsize=(22, 13))
fig.subplots_adjust(hspace=0.4, wspace=0.25)

row_labels = list(selected.keys())
ESS_COLORS = {
    'LFP': '#2166AC',
    'VRB': '#E67E22',
    'H2':  '#27AE60',
    'SC':  '#B2182B',
    'FW':  '#8E44AD',
}
ESS_LIGHT = {
    'LFP': '#D1E5F0',
    'VRB': '#FAD7A1',
    'H2':  '#D5F5E3',
    'SC':  '#F4CCCC',
    'FW':  '#E8DAEF',
}
colors_pv = '#F39C12'
colors_load = '#2C3E50'
colors_buy = '#E67E22'
colors_sell = '#1ABC9C'

for row_idx, (label, sol) in enumerate(selected.items()):
    dc = dispatch_cache[label]
    td = 1  # 中辐照典型日

    r = dc["td_results"][td]
    pv = np.array(pv_data[td])
    load = np.array(load_data[td])

    # 提取全部5种储能的调度
    all_pch = {}; all_pdc = {}; all_soc = {}
    for ess in ESS_TYPES:
        sch = r["schedule"][ess]
        all_pch[ess] = np.array(sch["P_charge"])
        all_pdc[ess] = np.array(sch["P_discharge"])
        all_soc[ess] = np.array(sch["SOC"])

    p_buy = np.array(r["P_buy"])
    p_sell = np.array(r["P_sell"])

    max_power = max(pv.max(), load.max(), p_buy.max(), p_sell.max())

    # 列1：PV + Load
    ax = axes[row_idx, 0]
    ax.fill_between(HOURS, 0, pv, color=colors_pv, alpha=0.25, label='PV')
    ax.plot(HOURS, pv, color=colors_pv, lw=1.5)
    ax.plot(HOURS, load, color=colors_load, lw=2, label='Load', ls='--')
    ax.set_ylabel('Power (kW)', fontsize=9)
    ax.set_title('PV & Load', fontsize=10, fontweight='bold')
    ax.legend(fontsize=6.5, loc='upper left')
    ax.grid(alpha=0.2); ax.set_xlim(0, 24)
    ax.fill_between([0, 6], [0, 0], [max(pv.max(), load.max())*1.1, max(pv.max(), load.max())*1.1],
                   color='grey', alpha=0.06)
    ax.fill_between([18, 24], [0, 0], [max(pv.max(), load.max())*1.1, max(pv.max(), load.max())*1.1],
                   color='grey', alpha=0.06)

    # 列2：5种储能充放电（堆叠）
    ax = axes[row_idx, 1]
    for ess in ESS_TYPES:
        pch = all_pch[ess]; pdc = all_pdc[ess]
        cap_e = dc["e_cap"][ess]
        label_c = f'{ess} ch' if cap_e > 1 else f'{ess} (0 kWh)'
        ax.fill_between(HOURS, 0, pch, color=ESS_COLORS[ess], alpha=0.45, label=label_c)
        ax.fill_between(HOURS, 0, -pdc, color=ESS_COLORS[ess], alpha=0.25, label=f'{ess} dc')
    ax.axhline(y=0, color='black', lw=0.5)
    ax.set_ylabel('Power (kW)', fontsize=9)
    ax.set_title('All 5 ESS Charge/Discharge', fontsize=10, fontweight='bold')
    ax.legend(fontsize=5.5, loc='lower left', ncol=2)
    ax.grid(alpha=0.2); ax.set_xlim(0, 24)

    # 列3：5种储能 SOC
    ax = axes[row_idx, 2]
    for ess in ESS_TYPES:
        soc_curve = all_soc[ess]; cap_e = dc["e_cap"][ess]
        if cap_e > 1:
            ax.plot(HOURS, soc_curve, color=ESS_COLORS[ess], lw=2, label=f'{ess} (E={cap_e:.0f}kWh)')
    ax.set_ylabel('SOC (kWh)', fontsize=9)
    ax.set_title('All 5 ESS SOC Trajectory', fontsize=10, fontweight='bold')
    ax.legend(fontsize=6.5, loc='upper left')
    ax.grid(alpha=0.2); ax.set_xlim(0, 24)
    all_caps = [dc["e_cap"][e] for e in ESS_TYPES if dc["e_cap"][e] > 1]
    ymax = max(all_caps) * 1.1 if all_caps else 100
    ax.set_ylim(0, ymax)

    # 列4：购售电
    ax = axes[row_idx, 3]
    ax.fill_between(HOURS, 0, p_buy, color=colors_buy, alpha=0.5, label='Grid Buy')
    ax.fill_between(HOURS, 0, -p_sell, color=colors_sell, alpha=0.5, label='Grid Sell')
    ax.axhline(y=0, color='black', lw=0.5)
    ax.set_ylabel('Power (kW)', fontsize=9)
    ax.set_title(f'Grid Interaction (P_grid={dc["p_grid"]:.0f} kW)', fontsize=10, fontweight='bold')
    ax.legend(fontsize=7, loc='lower left')
    ax.grid(alpha=0.2); ax.set_xlim(0, 24)
    # 标注年碳排放
    co2_t = sol["objectives"]["annual_carbon"] / 1000
    lcc_w = sol["objectives"]["lcc"] / 1e4
    ax.text(0.98, 0.95, f'LCC={lcc_w:.0f} wan\nCO2={co2_t:.0f} t/yr',
            transform=ax.transAxes, fontsize=8, ha='right', va='top',
            fontweight='bold', color='#2C3E50',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.8))

    # 行标签
    short_label = label.split('(')[0].strip()
    axes[row_idx, 0].annotate(short_label, xy=(-0.15, 0.5), xycoords='axes fraction',
                              fontsize=12, fontweight='bold', rotation=90, va='center',
                              color='#2C3E50')

col_titles = ['PV & Load', '5 ESS Charge/Discharge', '5 ESS SOC', 'Grid Buy/Sell']
for j, title in enumerate(col_titles):
    axes[0, j].set_title(title, fontsize=11, fontweight='bold')

fig.suptitle('Dispatch Comparison Along Pareto Front — Medium-Irradiance Typical Day\n'
            'P1 (Low Cost) → P4 (Balanced) → P7 (Zero Carbon)',
            fontsize=14, fontweight='bold', y=1.01)

plt.savefig(os.path.join(FIG_DIR, 'figW6_pareto_dispatch.png'), dpi=300, bbox_inches='tight')
plt.close()
print("Done: figW6_pareto_dispatch.png")
