"""只选LFP的结果展示图：5种储能容量对比 + 成本构成"""
import json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

MID_DIR = r'D:\能源互联网综合实验\中期改进'
FIG_DIR = os.path.join(MID_DIR, 'figures')

# P1 = (w_LCC=1.0, w_CO2=0.0, w_LER=0.0) = 纯单目标LCC最小化
with open(os.path.join(MID_DIR, '04_运行日志', 'weighted_pareto_results.json'), 'r', encoding='utf-8') as f:
    wp = json.load(f)

pf = wp['pareto_front']
p1 = [s for s in pf if s['weights']['w_lcc'] == 1.0][0]

e_cap = p1['e_cap']  # {'LFP': 824, 'VRB': 0, 'H2': 0, 'SC': 0, 'FW': 0}
p_cap = p1['p_cap']
cb = p1['cost_breakdown']
lcc = p1['objectives']['lcc'] / 1e4
co2 = p1['objectives']['annual_carbon'] / 1000

# ============================================================
fig, ax1 = plt.subplots(1, 1, figsize=(8, 5.5))

# ── 左图：5种储能容量对比 ──
ess_names = ['LFP', 'VRB', 'H2', 'SC', 'FW']
ess_labels = ['LFP\nLi Battery', 'VRB\nVanadium', 'H2\nHydrogen', 'SC\nSuper Cap', 'FW\nFlywheel']
e_vals = [e_cap[e] for e in ess_names]
p_vals = [p_cap[e] for e in ess_names]
cost_per_kwh = [850, 3800, 5000, 10000, 8000]

x = np.arange(len(ess_names))
width = 0.3

colors_bar = ['#2166AC', '#E67E22', '#27AE60', '#B2182B', '#8E44AD']

bars_e = ax1.bar(x - width/2, e_vals, width, color=colors_bar, edgecolor='white', linewidth=1.5,
                label='Energy Capacity E (kWh)', zorder=3)
bars_p = ax1.bar(x + width/2, p_vals, width, color=colors_bar, alpha=0.35, edgecolor='white',
                linewidth=1.5, label='Power Capacity P (kW)', zorder=3)

# 标注LFP数值
ax1.text(0 - width/2, e_vals[0] + 50, f'{e_vals[0]:.0f} kWh', ha='center', fontsize=12,
        fontweight='bold', color='#2166AC')
ax1.text(0 + width/2, p_vals[0] + 5, f'{p_vals[0]:.0f} kW', ha='center', fontsize=10,
        fontweight='bold', color='#2166AC', alpha=0.7)

# 其他标注0
for i in range(1, 5):
    ax1.text(i, 30, '0', ha='center', fontsize=16, fontweight='bold', color='#B2182B')
    ax1.text(i, 30, '______', ha='center', fontsize=8, color='#B2182B')

ax1.set_xticks(x)
ax1.set_xticklabels(ess_labels, fontsize=10)
ax1.set_ylabel('Capacity', fontsize=12, fontweight='bold')
ax1.set_title('Optimal Storage Configuration\n(Single-Objective: min LCC)', fontsize=13, fontweight='bold')
ax1.legend(fontsize=9, loc='upper right')
ax1.grid(axis='y', alpha=0.2, zorder=0)
ax1.set_ylim(0, max(e_vals) * 1.3)

# 保存左图
ax1.set_title('Optimal Storage Configuration\n(Single-Objective: min LCC)', fontsize=13, fontweight='bold')
plt.tight_layout()
fig.savefig(os.path.join(FIG_DIR, 'fig_baseline_L1_config.png'), dpi=300, bbox_inches='tight')
plt.close()
print("Done: fig_baseline_L1_config.png")

# ── 右图：LCC 成本构成 ──
fig2, ax2 = plt.subplots(figsize=(7, 5.5))

cost_items = ['Investment\nC_INV', 'O&M\nC_OM', 'Replacement\nC_REP', 'Residual\nC_RES', 'Operation\nC_RUN']
cost_vals = [cb['inv'], cb['om'], cb['rep'], -cb['res'], cb['run']]
cost_colors = ['#2166AC', '#E67E22', '#27AE60', '#B2182B', '#8E44AD']

y_bottom = 0
for i, (label, val, clr) in enumerate(zip(cost_items, cost_vals, cost_colors)):
    if val >= 0:
        ax2.bar(0, val, bottom=y_bottom, color=clr, edgecolor='white', linewidth=2,
               label=label.replace('\n', ' '), width=0.5, zorder=3)
        ax2.text(0, y_bottom + val/2, f'{val/1e4:.1f} wan', ha='center', va='center',
                fontsize=9, fontweight='bold', color='white')
    else:
        ax2.bar(0, val, bottom=y_bottom, color=clr, edgecolor='white', linewidth=2,
               label=label.replace('\n', ' '), width=0.5, zorder=3)
        ax2.text(0, y_bottom + val/2, f'{-val/1e4:.1f} wan', ha='center', va='center',
                fontsize=9, fontweight='bold', color='white')
    y_bottom += val

ax2.axhline(y=0, color='black', lw=0.8)
ax2.set_xticks([])
ax2.set_ylabel('Cost (yuan)', fontsize=12, fontweight='bold')
ax2.set_title(f'LCC Breakdown = {lcc:.1f} wan yuan\nAnnual CO2 = {co2:.0f} t/yr,  LER = 0%',
             fontsize=13, fontweight='bold')
ax2.legend(fontsize=8, loc='upper right')

plt.tight_layout()
fig2.savefig(os.path.join(FIG_DIR, 'fig_baseline_L2_cost.png'), dpi=300, bbox_inches='tight')
plt.close()
print("Done: fig_baseline_L2_cost.png")
