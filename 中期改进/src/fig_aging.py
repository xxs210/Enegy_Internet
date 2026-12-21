"""固定寿命 vs 动态寿命：5种储能配置对比 (K-means, CB=500)"""
import os, warnings
warnings.filterwarnings("ignore")
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False
FIG_DIR = r'D:\能源互联网综合实验\中期改进\figures'

# K-means Phase 3 真实数据 (GA, CB=500 kg/day)
fixed = {
    'LFP':  {'E': 1296.95, 'P': 648.48},
    'VRB':  {'E': 0.00,   'P': 62.00},
    'H2':   {'E': 158.11, 'P': 15.81},
    'SC':   {'E': 0.00,   'P': 30.79},
    'FW':   {'E': 10.91,  'P': 54.54},
    'Grid': 81.55,
    'LCC': 515.01,
    'Repl': {'LFP': 1, 'VRB': 1, 'H2': 0, 'SC': 0, 'FW': 0},
}
dynamic = {
    'LFP':  {'E': 1200.89, 'P': 600.44},
    'VRB':  {'E': 84.71,  'P': 16.94},
    'H2':   {'E': 116.15, 'P': 11.62},
    'SC':   {'E': 0.06,   'P': 0.61},
    'FW':   {'E': 0.00,   'P': 31.43},
    'Grid': 258.84,
    'LCC': 556.09,
    'Repl': {'LFP': 2, 'VRB': 1, 'H2': 0, 'SC': 0, 'FW': 0},
}

ess_names = ['LFP', 'VRB', 'H2', 'SC', 'FW']
ess_labels = ['LFP', 'VRB', 'H2', 'SC', 'FW']
colors = ['#2166AC', '#E67E22', '#27AE60', '#B2182B', '#8E44AD']

fig, axes = plt.subplots(1, 2, figsize=(15, 6), gridspec_kw={'width_ratios': [1.15, 1]})

# ============================================================
# 左图：E 容量对比 (固定 vs 动态)
# ============================================================
ax1 = axes[0]
x = np.arange(len(ess_names))
width = 0.3

e_fixed = [fixed[e]['E'] for e in ess_names]
e_dynamic = [dynamic[e]['E'] for e in ess_names]

bars_f = ax1.bar(x - width/2, e_fixed, width, color=colors, edgecolor='white', linewidth=1.5,
                label='Fixed Lifetime', zorder=3)
bars_d = ax1.bar(x + width/2, e_dynamic, width, color=colors, alpha=0.4, edgecolor='white',
                linewidth=1.5, label='Dynamic Lifetime', zorder=3, hatch='//')

# 标注
for i, (ef, ed, ess) in enumerate(zip(e_fixed, e_dynamic, ess_names)):
    if ef > 1:
        ax1.text(i - width/2, ef + 15, f'{ef:.0f}', ha='center', fontsize=8, fontweight='bold', color=colors[i])
    else:
        ax1.text(i - width/2, 15, '0', ha='center', fontsize=8, fontweight='bold', color='#999')
    if ed > 1:
        ax1.text(i + width/2, ed + 15, f'{ed:.0f}', ha='center', fontsize=8, fontweight='bold', color=colors[i], alpha=0.7)
    # 更换次数
    rf = fixed['Repl'][ess]
    rd = dynamic['Repl'][ess]
    ax1.text(i - width/2, -35, f'{rf} repl', ha='center', fontsize=6.5, color='grey')
    ax1.text(i + width/2, -20, f'{rd} repl', ha='center', fontsize=6.5, color='#B2182B' if rd>rf else 'grey')

ax1.set_xticks(x)
ax1.set_xticklabels(ess_labels, fontsize=11)
ax1.set_ylabel('Energy Capacity E (kWh)', fontsize=12, fontweight='bold')
ax1.set_title('Energy Capacity: Fixed vs Dynamic', fontsize=13, fontweight='bold')
ax1.legend(fontsize=9, loc='upper right')
ax1.grid(axis='y', alpha=0.2, zorder=0)

# ============================================================
# 右图：P 功率对比 (固定 vs 动态) + P_grid
# ============================================================
ax2 = axes[1]
p_fixed = [fixed[e]['P'] for e in ess_names]
p_dynamic = [dynamic[e]['P'] for e in ess_names]

bars_fp = ax2.bar(x - width/2, p_fixed, width, color=colors, edgecolor='white', linewidth=1.5,
                 label='Fixed Lifetime', zorder=3)
bars_dp = ax2.bar(x + width/2, p_dynamic, width, color=colors, alpha=0.4, edgecolor='white',
                 linewidth=1.5, label='Dynamic Lifetime', zorder=3, hatch='//')

for i, (pf, pd) in enumerate(zip(p_fixed, p_dynamic)):
    if pf > 1:
        ax2.text(i - width/2, pf + 5, f'{pf:.0f}', ha='center', fontsize=8, fontweight='bold', color=colors[i])
    if pd > 1:
        ax2.text(i + width/2, pd + 5, f'{pd:.0f}', ha='center', fontsize=8, fontweight='bold', color=colors[i], alpha=0.7)

# P_grid 单独标注
ax2.axhline(y=fixed['Grid'], color='grey', ls='--', lw=1, alpha=0.5)
ax2.axhline(y=dynamic['Grid'], color='grey', ls=':', lw=1, alpha=0.5)
ax2.text(len(ess_names)-0.5, fixed['Grid'] + 8, f'Grid\nFixed={fixed["Grid"]:.0f}kW',
        fontsize=7, color='grey', ha='center')
ax2.text(len(ess_names)-0.5, dynamic['Grid'] + 8, f'Grid\nDyn={dynamic["Grid"]:.0f}kW',
        fontsize=7, color='#B2182B', ha='center')

ax2.set_xticks(x)
ax2.set_xticklabels(ess_labels, fontsize=11)
ax2.set_ylabel('Power Capacity P (kW)', fontsize=12, fontweight='bold')
ax2.set_title('Power Capacity: Fixed vs Dynamic', fontsize=13, fontweight='bold')
ax2.legend(fontsize=9, loc='upper right')
ax2.grid(axis='y', alpha=0.2, zorder=0)

# 总标题
delta_lcc = dynamic['LCC'] - fixed['LCC']
pct = delta_lcc / fixed['LCC'] * 100
fig.suptitle(f'Battery Aging: Fixed vs Dynamic Lifetime (K-means, CB=500 kg/day, GA)\n'
            f'Fixed LCC={fixed["LCC"]:.1f} wan  |  Dynamic LCC={dynamic["LCC"]:.1f} wan  |  '
            f'Delta=+{delta_lcc:.1f} wan (+{pct:.1f}%)',
            fontsize=13, fontweight='bold', y=1.02)

plt.tight_layout()
plt.savefig(os.path.join(FIG_DIR, 'fig_aging_fixed_vs_dynamic.png'), dpi=300, bbox_inches='tight')
plt.close()
print("Done: fig_aging_fixed_vs_dynamic.png")
