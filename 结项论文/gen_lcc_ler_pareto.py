"""LCC-LER — 全部LER=0%，仅左半部分"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import json

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "Arial", "DejaVu Sans"],
    "font.size": 8, "axes.unicode_minus": False,
    "axes.spines.right": False, "axes.spines.top": False,
    "axes.linewidth": 0.8, "legend.frameon": False,
    "figure.dpi": 150, "savefig.dpi": 300, "savefig.bbox": "tight",
})

with open('D:/能源互联网综合实验/中期改进/04_运行日志/weighted_pareto_results.json') as f:
    wp = json.load(f)

alls = wp['all_solutions']
valid = [s for s in alls if s['objectives']['lcc']/1e4 < 600]

palette = ['#2166AC', '#67A9CF', '#D1E5F0', '#FDDBC7', '#EF8A62', '#B2182B']

fig, ax = plt.subplots(figsize=(7, 5))

groups = {}
for s in valid:
    w = s['weights'].get('w_lcc', s['weights'].get('alpha', 0))
    key = round(w * 5) / 5
    if key not in groups: groups[key] = {'lcc': [], 'ler': []}
    groups[key]['lcc'].append(s['objectives']['lcc']/1e4)
    groups[key]['ler'].append(s['objectives']['ler']*100)

w_keys = sorted(groups.keys())
for i, wk in enumerate(w_keys):
    g = groups[wk]
    ax.scatter(g['lcc'], g['ler'], c=palette[i], s=80, alpha=0.85,
              edgecolors='white', linewidth=0.3, label=f'alpha = {wk:.1f}')

ax.axhline(y=0, color='#ddd', linewidth=0.5)
ax.set_xlabel('LCC (10,000 CNY)', fontsize=9)
ax.set_ylabel('LER (%)', fontsize=9)
ax.set_title('LCC-LER Pareto Front', fontsize=11, fontweight='bold')
ax.legend(fontsize=7, markerscale=0.8, loc='upper right')

ax.text(0.5, 0.55, 'LER = 0% for all solutions',
        transform=ax.transAxes, ha='center', va='center', fontsize=10,
        fontweight='bold', color='#E67E22',
        bbox=dict(boxstyle='round', facecolor='#FFF3CD', edgecolor='#E67E22', alpha=0.92))
ax.text(0.5, 0.42, 'Penalty function successfully eliminates LER > 1%',
        transform=ax.transAxes, ha='center', va='center', fontsize=7.5, color='#666')

ax.set_ylim(-0.02, 0.06)
ax.set_xlim(260, 570)

plt.tight_layout()
out = 'D:/能源互联网综合实验/结项论文/figures_v4/fig_lcc_ler_pareto.png'
fig.savefig(out, dpi=300, bbox_inches='tight', facecolor='white')
plt.close()
print(f'Saved: {out}')
