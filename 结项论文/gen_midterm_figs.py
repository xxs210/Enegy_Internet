"""
从中期改进数据重新绘制两张图:
1. 碳预算灵敏度分析 (12个CB水平)
2. LCC-Carbon Pareto前沿 (排除alpha=0.0异常解)
"""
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
LOG = 'D:/能源互联网综合实验/中期改进/04_运行日志'
os.makedirs(OUT, exist_ok=True)

with open(f'{LOG}/cb_sensitivity_results.json') as f:
    cb_data = json.load(f)
with open(f'{LOG}/weighted_pareto_results.json') as f:
    wp_data = json.load(f)

# ============================================================
# 图1: 碳预算灵敏度分析 — 12个点, LFP独占
# ============================================================
def fig_cb_sensitivity():
    scan = cb_data['cb_scan']
    cb_labels = []
    lfp_e = []
    lfp_p = []
    lcc_vals = []
    carbon_vals = []
    p_grid_vals = []

    for item in scan:
        cb = item['cb']
        cb_labels.append('No limit' if cb is None else str(cb))
        lfp_e.append(item['e_cap']['LFP'])
        lfp_p.append(item['p_cap']['LFP'])
        lcc_vals.append(item['lcc'] / 1e4)
        carbon_vals.append(item['annual_carbon'] / 1e3)  # tons
        p_grid_vals.append(item['p_grid'])

    x = np.arange(len(cb_labels))

    fig, ax1 = plt.subplots(figsize=(12, 5.5))

    # Bars: LFP capacity
    bars = ax1.bar(x, lfp_e, 0.55, color='#3A7CA5', edgecolor='white', linewidth=0.3,
                   label='LFP Capacity (kWh)', zorder=2)
    for i, (bar, val) in enumerate(zip(bars, lfp_e)):
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 18,
                f'{val:.0f}', ha='center', fontsize=6.5, fontweight='bold', color='#3A7CA5')

    ax1.set_ylabel('LFP Capacity (kWh)', fontsize=9, color='#3A7CA5')
    ax1.tick_params(axis='y', labelcolor='#3A7CA5')

    # Line: LCC
    ax1b = ax1.twinx()
    ax1b.plot(x, lcc_vals, 's-', color='#D67B2D', linewidth=2, markersize=7,
              markerfacecolor='white', markeredgewidth=1.5, label='LCC (10k CNY)', zorder=4)
    for i, v in enumerate(lcc_vals):
        ax1b.annotate(f'{v:.0f}', (x[i], v), textcoords="offset points", xytext=(0, 12),
                     ha='center', fontsize=6.5, color='#D67B2D', fontweight='bold')
    ax1b.set_ylabel('LCC (10,000 CNY)', fontsize=9, color='#D67B2D')
    ax1b.tick_params(axis='y', labelcolor='#D67B2D')

    # Line: Carbon on third axis (hidden, use text annotations instead)
    # Actually let's use a second twin for carbon on far right
    ax2 = ax1.twinx()
    ax2.spines['right'].set_position(('outward', 65))
    ax2.plot(x, carbon_vals, 'o--', color='#C44E52', linewidth=1.8, markersize=8,
             markerfacecolor='white', markeredgewidth=1.5, label='Annual Carbon (t CO2)', zorder=3)
    for i, v in enumerate(carbon_vals):
        ax2.annotate(f'{v:.0f}t', (x[i], v), textcoords="offset points", xytext=(9, -14),
                    ha='left', fontsize=6.5, color='#C44E52')
    ax2.set_ylabel('Annual Carbon (t CO2)', fontsize=9, color='#C44E52')
    ax2.tick_params(axis='y', labelcolor='#C44E52')

    ax1.set_xticks(x)
    ax1.set_xticklabels(cb_labels, fontsize=7.5)
    ax1.set_xlabel('Carbon Budget (kg CO2 / day)', fontsize=9)
    ax1.set_title('Carbon Budget Sensitivity — LFP Capacity, LCC, and Carbon Emissions', fontsize=10.5, fontweight='bold', pad=12)
    ax1.grid(True, alpha=0.1, axis='y')

    # Unified legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines1b, labels1b = ax1b.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines1b + lines2, labels1 + labels1b + labels2,
              loc='upper left', fontsize=7, frameon=True, facecolor='white', edgecolor='#ddd')

    # Add note about other ESS being zero
    ax1.text(0.02, 0.96, 'VRB, H2, SC, FW = 0 at all CB levels', transform=ax1.transAxes,
            fontsize=6.5, fontstyle='italic', color='#888')

    plt.tight_layout()
    fig.savefig(f'{OUT}/fig_cb_sensitivity_v3.png', dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()
    print('CB sensitivity done')


# ============================================================
# 图2: LCC-Carbon Pareto前沿 — 排除alpha=0.0异常解
# ============================================================
def fig_pareto():
    all_sols = wp_data['all_solutions']
    pf = wp_data['pareto_front']

    # Filter: exclude alpha=0.0 (LCC > 2000万, pure LER optimization, unrealistic)
    valid_sols = [s for s in all_sols if s['objectives']['lcc'] / 1e4 < 600]

    # Group by alpha
    groups = {}
    for s in valid_sols:
        w = s['weights'].get('w_lcc', s['weights'].get('alpha', 0))
        key = round(w * 5) / 5
        if key not in groups:
            groups[key] = {'lcc': [], 'carbon': [], 'ler': []}
        groups[key]['lcc'].append(s['objectives']['lcc'] / 1e4)
        groups[key]['carbon'].append(s['objectives'].get('annual_carbon', 0) / 1e3)
        groups[key]['ler'].append(s['objectives']['ler'] * 100)

    # Pareto front data
    pf_lcc = [s['objectives']['lcc'] / 1e4 for s in pf if s['objectives']['lcc'] / 1e4 < 600]
    pf_carbon = [s['objectives'].get('annual_carbon', 0) / 1e3 for s in pf if s['objectives']['lcc'] / 1e4 < 600]

    pf_sorted = sorted(zip(pf_lcc, pf_carbon))
    pf_lcc_s = [p[0] for p in pf_sorted]
    pf_carbon_s = [p[1] for p in pf_sorted]

    palette = ['#2166AC', '#67A9CF', '#D1E5F0', '#FDDBC7', '#EF8A62', '#B2182B']
    w_keys = sorted(groups.keys())

    fig, ax = plt.subplots(figsize=(8.5, 5.5))

    # Plot each weight group
    for i, wk in enumerate(w_keys):
        g = groups[wk]
        color = palette[i % len(palette)]
        ax.scatter(g['lcc'], g['carbon'], c=color, s=55, alpha=0.8,
                  edgecolors='white', linewidth=0.3, label=f'alpha={wk:.1f}', zorder=2)

    # Pareto front
    ax.scatter(pf_lcc_s, pf_carbon_s, c='#D4A017', s=200, marker='*',
              edgecolors='#8B6914', linewidth=1.0, zorder=4, label='Pareto front')
    ax.plot(pf_lcc_s, pf_carbon_s, '--', color='#8B6914', linewidth=1.2, alpha=0.4, zorder=3)

    # Annotations — carefully positioned
    p_left = pf_sorted[0]    # lowest LCC, highest carbon
    p_mid = pf_sorted[len(pf_sorted)//2]
    p_right = pf_sorted[-1]   # highest LCC, lowest carbon

    ax.annotate('Lowest LCC\nHigher emissions', xy=p_left,
                xytext=(p_left[0] + 30, p_left[1] + 15),
                fontsize=7, fontweight='bold', ha='left', va='bottom', color='#2166AC',
                arrowprops=dict(arrowstyle='->', color='gray', lw=0.6, connectionstyle='arc3,rad=-0.2'))

    ax.annotate('Balanced\nLCC-Carbon', xy=p_mid,
                xytext=(p_mid[0] + 5, p_mid[1] + 55),
                fontsize=7, fontweight='bold', ha='center', va='bottom', color='#555',
                arrowprops=dict(arrowstyle='->', color='gray', lw=0.6, connectionstyle='arc3,rad=0.1'))

    ax.annotate('Lowest Carbon\nHigher LCC', xy=p_right,
                xytext=(p_right[0] - 30, p_right[1] + 20),
                fontsize=7, fontweight='bold', ha='right', va='bottom', color='#B2182B',
                arrowprops=dict(arrowstyle='->', color='gray', lw=0.6, connectionstyle='arc3,rad=0.3'))

    # LER note
    ax.text(0.98, 0.03, 'All solutions: LER = 0%', transform=ax.transAxes,
            fontsize=6.5, ha='right', va='bottom', fontstyle='italic', color='#999')

    # Alpha=0.0 note
    ax.text(0.98, 0.96, 'alpha=0.0 excluded (LCC > 2000万)', transform=ax.transAxes,
            fontsize=6, ha='right', va='top', fontstyle='italic', color='#ccc')

    ax.set_xlabel('LCC (10,000 CNY)', fontsize=9)
    ax.set_ylabel('Annual Carbon Emissions (t CO2)', fontsize=9)
    ax.set_title('LCC-Carbon Bi-objective Pareto Front', fontsize=10.5, fontweight='bold')
    ax.legend(loc='upper right', fontsize=6.5, markerscale=0.7, ncol=2,
             frameon=True, facecolor='white', edgecolor='#ddd')
    ax.grid(True, alpha=0.1, linewidth=0.4)

    plt.tight_layout()
    fig.savefig(f'{OUT}/fig_pareto_lcc_carbon_v3.png', dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()
    print('Pareto done')


if __name__ == '__main__':
    fig_pareto()
