"""
LCC-Carbon Pareto Front — Publication-quality Python/matplotlib
All 21 solutions have LER=0.0%, so the real trade-off is LCC vs Carbon.
"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import json

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Microsoft YaHei", "Arial", "DejaVu Sans", "sans-serif"],
    "font.size": 8,
    "axes.spines.right": False,
    "axes.spines.top": False,
    "axes.linewidth": 0.8,
    "legend.frameon": False,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

# Load data
with open('D:/能源互联网综合实验/中期改进/04_运行日志/weighted_pareto_results.json') as f:
    wp = json.load(f)

alls = wp['all_solutions']
pf = wp['pareto_front']

# Extract data, group by weight
weight_groups = {}
for s in alls:
    obj = s['objectives']
    w = s['weights'].get('w_lcc', s['weights'].get('alpha', 0))
    # Normalize weight key
    w_key = round(w * 5) / 5  # 0.0, 0.2, 0.4, 0.6, 0.8, 1.0
    w_key = min(max(w_key, 0.0), 1.0)
    if w_key not in weight_groups:
        weight_groups[w_key] = {'lcc': [], 'carbon': []}
    weight_groups[w_key]['lcc'].append(obj['lcc'] / 10000)
    weight_groups[w_key]['carbon'].append(obj.get('annual_carbon', 0) / 1000)

# Pareto front data
pf_lcc = [s['objectives']['lcc'] / 10000 for s in pf]
pf_carbon = [s['objectives'].get('annual_carbon', 0) / 1000 for s in pf]

# Sort Pareto by LCC
pf_sorted = sorted(zip(pf_lcc, pf_carbon))
pf_lcc_s = [p[0] for p in pf_sorted]
pf_carbon_s = [p[1] for p in pf_sorted]

# Color palette: blue (economy) → green (balanced) → orange (low-carbon)
w_keys = sorted(weight_groups.keys())
palette = ['#2166AC', '#67A9CF', '#D1E5F0', '#FDDBC7', '#EF8A62', '#B2182B']

fig, ax = plt.subplots(figsize=(8, 5.5))
ax.set_facecolor('white')
fig.patch.set_facecolor('white')

# Plot each weight group
for i, wk in enumerate(w_keys):
    g = weight_groups[wk]
    label = f'alpha = {wk:.1f}'
    ax.scatter(g['lcc'], g['carbon'], c=palette[i], s=50, alpha=0.75,
              edgecolors='white', linewidth=0.3, label=label, zorder=2)

# Pareto front stars + line
ax.scatter(pf_lcc_s, pf_carbon_s, c='#D4A017', s=180, marker='*',
          edgecolors='#8B6914', linewidth=1.0, zorder=4, label='Pareto front (n=7)')
ax.plot(pf_lcc_s, pf_carbon_s, '--', color='#8B6914', linewidth=1.2, alpha=0.5, zorder=3)

# ---- 3 key annotations with guaranteed non-overlapping positions ----
# Economy-priority (rightmost pareto point: lowest LCC, highest carbon)
p_eco = pf_sorted[0]  # min LCC
ax.annotate('Economy-priority\nLCC min, Carbon high',
            xy=p_eco, xytext=(p_eco[0] + 50, p_eco[1] + 20),
            fontsize=7, fontweight='bold', color=palette[0],
            ha='left', va='bottom',
            arrowprops=dict(arrowstyle='->', color='#555555', lw=0.8,
                          connectionstyle='arc3,rad=-0.3'),
            bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='#ddd', alpha=0.9))

# Low-carbon (leftmost pareto point: highest LCC, lowest carbon)
p_lowc = pf_sorted[-1]  # max LCC, min carbon
ax.annotate('Low-carbon\nLCC high, Carbon near zero',
            xy=p_lowc, xytext=(p_lowc[0] - 100, p_lowc[1] + 35),
            fontsize=7, fontweight='bold', color=palette[-1],
            ha='center', va='bottom',
            arrowprops=dict(arrowstyle='->', color='#555555', lw=0.8,
                          connectionstyle='arc3,rad=0.3'),
            bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='#ddd', alpha=0.9))

# Balanced (middle pareto point)
mid = len(pf_sorted) // 2
p_bal = pf_sorted[mid]
ax.annotate('Balanced\nLCC-Carbon trade-off',
            xy=p_bal, xytext=(p_bal[0] + 45, p_bal[1] - 60),
            fontsize=7, fontweight='bold', color='#555555',
            ha='left', va='top',
            arrowprops=dict(arrowstyle='->', color='#555555', lw=0.8,
                          connectionstyle='arc3,rad=0.15'),
            bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='#ddd', alpha=0.9))

# Note about LER
ax.text(0.98, 0.04, 'All 21 solutions: LER = 0.00%', transform=ax.transAxes,
        fontsize=6.5, ha='right', va='bottom', fontstyle='italic', color='#888888',
        bbox=dict(boxstyle='round,pad=0.2', facecolor='#f8f8f8', edgecolor='#ddd', alpha=0.8))

# Labels
ax.set_xlabel('LCC (10,000 CNY)', fontsize=9)
ax.set_ylabel('Annual Carbon Emissions (tons CO2)', fontsize=9)
ax.set_title('LCC-Carbon Bi-objective Pareto Front', fontsize=10, fontweight='bold')

# Legend
ax.legend(loc='upper right', fontsize=6.5, markerscale=0.7,
         frameon=True, facecolor='white', edgecolor='#ddd', ncol=2)

# Grid
ax.grid(True, alpha=0.12, linewidth=0.4)

# Axis limits with padding
x_margin = 15
ax.set_xlim(min(pf_lcc_s) - x_margin, max(pf_lcc_s) + 70)
ax.set_ylim(-5, max(pf_carbon_s) * 1.18)

plt.tight_layout(pad=1.0)
out = 'D:/能源互联网综合实验/结项论文/figures_v4/figJ_pareto_lcc_carbon_v2.png'
fig.savefig(out, dpi=300, bbox_inches='tight')
plt.close()
print(f'Saved: {out}')
