"""拆成两张图：各只有左+右一个纵坐标"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import json, os

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "Arial", "DejaVu Sans"],
    "font.size": 8, "axes.unicode_minus": False,
    "axes.spines.right": False, "axes.spines.top": False,
    "axes.linewidth": 0.8, "legend.frameon": False,
    "figure.dpi": 150, "savefig.dpi": 300, "savefig.bbox": "tight",
})

OUT = 'D:/能源互联网综合实验/结项论文/figures_v4'
with open('D:/能源互联网综合实验/中期改进/04_运行日志/cb_sensitivity_results.json') as f:
    cb_data = json.load(f)

scan = cb_data['cb_scan']
cb_labels = ['No\nlimit', '800', '500', '450', '400', '350', '300', '250', '200', '150', '120', '100']
lfp_e = [s['e_cap']['LFP'] for s in scan]
lcc_v  = [s['lcc']/1e4 for s in scan]
carbon = [s['annual_carbon']/1e3 for s in scan]
x = np.arange(len(cb_labels))

# ===== 图1: LFP容量 + LCC =====
fig1, ax1 = plt.subplots(figsize=(11, 4.5))
bars = ax1.bar(x, lfp_e, 0.55, color='#3A7CA5', edgecolor='white', linewidth=0.3, zorder=2)
for bar, v in zip(bars, lfp_e):
    ax1.text(bar.get_x()+bar.get_width()/2, bar.get_height()+15, f'{v:.0f}', ha='center', fontsize=6.5, fontweight='bold', color='#3A7CA5')
ax1.set_ylabel('LFP Capacity (kWh)', fontsize=9, color='#3A7CA5')
ax1.tick_params(axis='y', labelcolor='#3A7CA5')

ax1b = ax1.twinx()
ax1b.plot(x, lcc_v, 's-', color='#D67B2D', linewidth=2, markersize=7, markerfacecolor='white', markeredgewidth=1.5, zorder=4)
for i, v in enumerate(lcc_v):
    ax1b.annotate(f'{v:.0f}', (x[i], v), textcoords="offset points", xytext=(0, 10), ha='center', fontsize=6.5, color='#D67B2D', fontweight='bold')
ax1b.set_ylabel('LCC (10,000 CNY)', fontsize=9, color='#D67B2D')
ax1b.tick_params(axis='y', labelcolor='#D67B2D')

ax1.set_xticks(x); ax1.set_xticklabels(cb_labels, fontsize=7.5)
ax1.set_xlabel('Carbon Budget (kg CO2 / day)', fontsize=9)
ax1.set_title('Carbon Budget Sensitivity — LFP Capacity & LCC', fontsize=10.5, fontweight='bold', pad=12)
ax1.grid(True, alpha=0.1, axis='y')
plt.tight_layout()
fig1.savefig(f'{OUT}/fig_cb_lfp_lcc.png', dpi=300, bbox_inches='tight', facecolor='white')
plt.close()

# ===== 图2: LFP容量 + 碳排放 =====
fig2, ax2 = plt.subplots(figsize=(11, 4.5))
bars2 = ax2.bar(x, lfp_e, 0.55, color='#3A7CA5', edgecolor='white', linewidth=0.3, zorder=2)
for bar, v in zip(bars2, lfp_e):
    ax2.text(bar.get_x()+bar.get_width()/2, bar.get_height()+15, f'{v:.0f}', ha='center', fontsize=6.5, fontweight='bold', color='#3A7CA5')
ax2.set_ylabel('LFP Capacity (kWh)', fontsize=9, color='#3A7CA5')
ax2.tick_params(axis='y', labelcolor='#3A7CA5')

ax2b = ax2.twinx()
ax2b.plot(x, carbon, 'o--', color='#C44E52', linewidth=2, markersize=8, markerfacecolor='white', markeredgewidth=1.5, zorder=4)
for i, v in enumerate(carbon):
    ax2b.annotate(f'{v:.0f}t', (x[i], v), textcoords="offset points", xytext=(0, 10), ha='center', fontsize=6.5, color='#C44E52', fontweight='bold')
ax2b.set_ylabel('Annual Carbon Emissions (t CO2)', fontsize=9, color='#C44E52')
ax2b.tick_params(axis='y', labelcolor='#C44E52')

ax2.set_xticks(x); ax2.set_xticklabels(cb_labels, fontsize=7.5)
ax2.set_xlabel('Carbon Budget (kg CO2 / day)', fontsize=9)
ax2.set_title('Carbon Budget Sensitivity — LFP Capacity & Carbon Emissions', fontsize=10.5, fontweight='bold', pad=12)
ax2.grid(True, alpha=0.1, axis='y')
plt.tight_layout()
fig2.savefig(f'{OUT}/fig_cb_lfp_carbon.png', dpi=300, bbox_inches='tight', facecolor='white')
plt.close()

print('Done: fig_cb_lfp_lcc.png + fig_cb_lfp_carbon.png')
