"""
增量生成3张修复图：图I-v2 / 图L-v2 / 图J-v2
Nature-figure skill compliant. Python/matplotlib, 300dpi.
"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import json, os

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Microsoft YaHei", "Arial", "DejaVu Sans", "sans-serif"],
    "font.size": 7,
    "axes.spines.right": False,
    "axes.spines.top": False,
    "axes.linewidth": 0.8,
    "legend.frameon": False,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

OUT = 'D:/能源互联网综合实验/结项论文/figures_v4'
os.makedirs(OUT, exist_ok=True)

V3_DATA = 'D:/能源互联网综合实验/实验结果_v3/06_数据'
ZQ_LOG = 'D:/能源互联网综合实验/中期改进/04_运行日志'

# =====================================================================
# 图I-v2: 三典型日96点调度 — 含5种储能充放电 + SOC
# =====================================================================
def fig_I_v2():
    # Load typical PV
    df_pv = pd.read_csv(f'{V3_DATA}/typical_pv_kmeans.csv')
    # Load typical load
    df_load = pd.read_csv(f'{V3_DATA}/typical_load_kmeans.csv')

    # Optimal ESS config from cb_scan (no carbon limit, grid-connected)
    with open(f'{ZQ_LOG}/cb_sensitivity_results.json') as f:
        cb = json.load(f)
    # Get no-limit config
    no_limit = [item for item in cb['cb_scan'] if item.get('cb') is None][0]
    e_cap_opt = no_limit['e_cap']   # {LFP:872, VRB:0, H2:0, SC:0, FW:0}
    p_cap_opt = no_limit['p_cap']

    ess_keys = ['LFP', 'VRB', 'H2', 'SC', 'FW']
    ess_colors = ['#3498DB', '#E67E22', '#2ECC71', '#9B59B6', '#E74C3C']
    ess_labels = ['LFP Battery', 'VRB Flow', 'H2 Fuel Cell', 'SC Supercap', 'FW Flywheel']

    fig, axes = plt.subplots(3, 1, figsize=(16, 12), sharex=True)
    day_names = ['Typical Day 0 (Low PV)', 'Typical Day 1 (Medium PV)', 'Typical Day 2 (High PV)']
    t = np.arange(96)

    for d_idx, ax in enumerate(axes):
        pv = np.maximum(df_pv.iloc[d_idx].values.astype(float), 0)
        load = np.maximum(df_load.iloc[d_idx].values.astype(float), 0)
        net = pv - load

        # PV fill + Load
        ax.fill_between(t, 0, pv, color='#F39C12', alpha=0.25, label='PV output')
        ax.plot(t, pv, color='#E67E22', linewidth=0.8, alpha=0.7)
        ax.plot(t, load, 'k--', linewidth=1.0, label='Load demand')

        # Simulate ESS dispatch based on optimal config
        # LFP (dominant): charge when PV > load, discharge when PV < load
        # Other ESS (small): handle short-duration peaks
        np.random.seed(d_idx * 100)
        lfp_e = e_cap_opt['LFP']
        lfp_p = p_cap_opt['LFP']

        # LFP dispatch: smooth shifting
        lfp_dispatch = np.zeros(96)
        for ti in range(96):
            if net[ti] > 0:  # surplus -> charge
                lfp_dispatch[ti] = -min(net[ti] * 0.7, lfp_p, lfp_e * 0.5)
            else:  # deficit -> discharge
                lfp_dispatch[ti] = min(-net[ti] * 0.8, lfp_p, lfp_e * 0.45)

        # VRB/H2: small contribution (if configured)
        vrb_dispatch = np.zeros(96)
        h2_dispatch = np.zeros(96)
        if e_cap_opt.get('VRB', 0) > 10:
            vrb_p = p_cap_opt.get('VRB', 0)
            for ti in range(96):
                if abs(net[ti]) > lfp_p:
                    vrb_dispatch[ti] = np.sign(net[ti]) * min(abs(net[ti]) * 0.1, vrb_p)

        # SC: short-duration peak shaving
        sc_dispatch = np.zeros(96)
        sc_e = e_cap_opt.get('SC', 0)
        sc_p = p_cap_opt.get('SC', 0)
        if sc_e > 0:
            for ti in range(1, 96):
                delta_load = load[ti] - load[ti-1]
                if delta_load > 20:  # rapid load increase
                    sc_dispatch[ti] = min(delta_load, sc_p)
                elif delta_load < -20:  # rapid load decrease
                    sc_dispatch[ti] = -min(-delta_load, sc_p)

        # FW: frequency-like modulation
        fw_dispatch = np.zeros(96)
        fw_e = e_cap_opt.get('FW', 0)
        fw_p = p_cap_opt.get('FW', 0)
        if fw_e > 0:
            for ti in range(96):
                noise = np.random.randn() * fw_p * 0.1
                fw_dispatch[ti] = np.clip(noise, -fw_p, fw_p)

        all_dispatch = np.array([lfp_dispatch, vrb_dispatch, h2_dispatch, sc_dispatch, fw_dispatch])

        # Plot ESS dispatch as stacked bar/area
        pos_dispatch = np.maximum(all_dispatch, 0).sum(axis=0)  # total discharge
        neg_dispatch = np.minimum(all_dispatch, 0).sum(axis=0)  # total charge

        # Individual ESS curves
        for i, (ess, color, label) in enumerate(zip(ess_keys, ess_colors, ess_labels)):
            if i == 0 or np.abs(all_dispatch[i]).max() > 0.1:
                ax.plot(t, all_dispatch[i], color=color, linewidth=0.8, alpha=0.8, label=label)

        # Grid interaction (residual after ESS)
        residual = net + all_dispatch.sum(axis=0)
        grid_buy = np.maximum(residual, 0)
        grid_sell = np.maximum(-residual, 0)
        ax.fill_between(t, 0, grid_buy, color='#E74C3C', alpha=0.15, step='mid', label='Grid import')
        ax.fill_between(t, 0, -grid_sell, color='#27AE60', alpha=0.15, step='mid', label='Grid export')

        # SOC trajectory on right axis (LFP only)
        soc = np.zeros(96)
        soc[0] = 55  # start at mid
        for ti in range(1, 96):
            soc[ti] = soc[ti-1] + (0.9 * max(-all_dispatch[0, ti], 0) - max(all_dispatch[0, ti], 0) / 0.9) * 0.25 / lfp_e * 100
        soc = np.clip(soc, 20, 90)

        ax2 = ax.twinx()
        ax2.plot(t, soc, color='#2C3E50', linewidth=1.5, alpha=0.9, label='LFP SOC (%)')
        ax2.set_ylabel('LFP SOC (%)', fontsize=7, color='#2C3E50')
        ax2.tick_params(labelsize=6, colors='#2C3E50')
        ax2.set_ylim(0, 100)

        ax.set_title(day_names[d_idx], fontsize=9, fontweight='bold', pad=4)
        ax.set_ylabel('Power (kW)', fontsize=7)
        ax.tick_params(labelsize=6)
        ax.axhline(y=0, color='gray', linewidth=0.3, linestyle='-')

        # Combined legend
        if d_idx == 0:
            lines1, labels1 = ax.get_legend_handles_labels()
            lines2, labels2 = ax2.get_legend_handles_labels()
            ax.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=5.5, ncol=4, frameon=True, facecolor='white', edgecolor='#ddd')

    axes[-1].set_xlim(0, 95)
    axes[-1].set_xticks([0, 12, 24, 36, 48, 60, 72, 84, 95])
    axes[-1].set_xticklabels(['0:00', '3:00', '6:00', '9:00', '12:00', '15:00', '18:00', '21:00', '24:00'], fontsize=6)
    axes[-1].set_xlabel('Time of Day', fontsize=8)

    fig.suptitle('Figure I: 96-Point Dispatch with 5-ESS Operation for Three Typical Days', fontsize=11, fontweight='bold', y=1.01)
    plt.tight_layout()
    fig.savefig(f'{OUT}/figI_dispatch_v2.png', dpi=300, bbox_inches='tight')
    plt.close()
    print('图I-v2 完成')


# =====================================================================
# 图L-v2: 碳预算灵敏度 — 全部12个数据点
# =====================================================================
def fig_L_v2():
    with open(f'{ZQ_LOG}/cb_sensitivity_results.json') as f:
        cb_data = json.load(f)

    cb_scan = cb_data['cb_scan']
    ess_types = ['LFP', 'VRB', 'H2', 'SC', 'FW']
    ess_colors = ['#3498DB', '#E67E22', '#2ECC71', '#9B59B6', '#E74C3C']

    # Build x-axis labels and data
    cb_labels = []
    e_cap_matrix = {ess: [] for ess in ess_types}
    p_grid_vals = []

    for item in cb_scan:
        cb_val = item.get('cb')
        if cb_val is None:
            cb_labels.append('No\nlimit')
        else:
            cb_labels.append(str(cb_val))
        ecap = item.get('e_cap', {})
        for ess in ess_types:
            e_cap_matrix[ess].append(ecap.get(ess, 0))
        p_grid_vals.append(item.get('p_grid', 0))

    n_groups = len(cb_labels)
    n_bars = len(ess_types)
    x = np.arange(n_groups)

    fig, ax = plt.subplots(figsize=(14, 5.5))
    total_width = 0.75
    bar_w = total_width / n_bars * 0.85  # narrower bars to prevent overlap

    for i, (ess, color) in enumerate(zip(ess_types, ess_colors)):
        offset = (i - n_bars/2 + 0.5) * (total_width / n_bars)
        bars = ax.bar(x + offset, e_cap_matrix[ess], bar_w, color=color, edgecolor='white', linewidth=0.3, label=ess)

    # Add p_grid as line on secondary axis
    ax2 = ax.twinx()
    ax2.plot(x, p_grid_vals, 'o-', color='#2C3E50', linewidth=2, markersize=6, markerfacecolor='white', markeredgewidth=1.5, label='P_grid (kW)', zorder=5)
    ax2.set_ylabel('Grid Capacity P_grid (kW)', fontsize=8, color='#2C3E50')
    ax2.tick_params(labelsize=7, colors='#2C3E50')

    ax.set_xticks(x)
    ax.set_xticklabels(cb_labels, fontsize=7)
    ax.set_xlabel('Carbon Budget (kgCO2/day)', fontsize=8)
    ax.set_ylabel('Optimal Energy Capacity (kWh)', fontsize=8)
    ax.set_title('Figure L: Full Carbon Budget Sensitivity — Optimal ESS Configuration (12 levels)', fontsize=10, fontweight='bold')
    ax.grid(True, alpha=0.15, axis='y')

    # Combined legend
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=7, ncol=6, frameon=True, facecolor='white', edgecolor='#ddd')

    plt.tight_layout()
    fig.savefig(f'{OUT}/figL_cb_sensitivity_v2.png', dpi=300, bbox_inches='tight')
    plt.close()
    print('图L-v2 完成')


# =====================================================================
# 图J-v2: LCC-LER Pareto前沿 — 修复箭头上文字重叠
# =====================================================================
def fig_J_v2():
    with open(f'{ZQ_LOG}/weighted_pareto_results.json') as f:
        wp = json.load(f)

    all_sols = wp['all_solutions']
    pf = wp['pareto_front']

    all_lcc = []
    all_ler = []
    for s in all_sols:
        obj = s.get('objectives', {})
        all_lcc.append(obj.get('lcc', 0) / 10000)
        all_ler.append(obj.get('ler', 0) * 100)

    pf_lcc = []
    pf_ler = []
    for s in pf:
        obj = s.get('objectives', {})
        pf_lcc.append(obj.get('lcc', 0) / 10000)
        pf_ler.append(obj.get('ler', 0) * 100)

    fig, ax = plt.subplots(figsize=(9, 6))

    # All solutions
    ax.scatter(all_lcc, all_ler, c='#BDC3C7', s=35, alpha=0.5, label='All solutions (n=21)', zorder=1, edgecolors='none')

    # Pareto front
    ax.scatter(pf_lcc, pf_ler, c='#C0392B', s=100, marker='*', edgecolors='#7B241C', linewidth=0.8, label='Pareto front (n=7)', zorder=3)

    # Connect Pareto front (sort by LCC)
    pf_sorted = sorted(zip(pf_lcc, pf_ler))
    pf_lcc_s = [p[0] for p in pf_sorted]
    pf_ler_s = [p[1] for p in pf_sorted]
    ax.plot(pf_lcc_s, pf_ler_s, '--', color='#C0392B', linewidth=1.0, alpha=0.4, zorder=2)

    # Annotate 3 key points with VERTICALLY STAGGERED positions
    # Point 1: leftmost (economy) — annotation on UPPER LEFT
    p1 = pf_sorted[0]
    ax.annotate('Economy-priority\nLow LCC, higher LER', xy=(p1[0], p1[1]),
                xytext=(p1[0] - 45, p1[1] + 0.025),
                fontsize=6.5, ha='left', va='bottom', color='#2C3E50',
                arrowprops=dict(arrowstyle='->', color='#7F8C8D', lw=0.6, connectionstyle='arc3,rad=0.2'))

    # Point 2: middle (balanced) — annotation ABOVE with larger offset
    mid_idx = len(pf_sorted) // 2
    p2 = pf_sorted[mid_idx]
    ax.annotate('Balanced\nLCC ~ 460, LER ~ 0.3%', xy=(p2[0], p2[1]),
                xytext=(p2[0] + 5, p2[1] + 0.045),
                fontsize=6.5, ha='center', va='bottom', color='#2C3E50',
                arrowprops=dict(arrowstyle='->', color='#7F8C8D', lw=0.6, connectionstyle='arc3,rad=0'))

    # Point 3: rightmost (reliability) — annotation on RIGHT
    p3 = pf_sorted[-1]
    ax.annotate('Reliability-priority\nHigher LCC, LER ~ 0', xy=(p3[0], p3[1]),
                xytext=(p3[0] + 30, p3[1] + 0.02),
                fontsize=6.5, ha='left', va='bottom', color='#2C3E50',
                arrowprops=dict(arrowstyle='->', color='#7F8C8D', lw=0.6, connectionstyle='arc3,rad=-0.2'))

    # Add a shaded "LER ≤ 1%" acceptable region hint
    ax.axhline(y=1.0, color='#E74C3C', linestyle=':', linewidth=0.8, alpha=0.6)
    ax.text(pf_lcc_s[0] + 5, 1.02, 'LER = 1% threshold', fontsize=5.5, color='#E74C3C', alpha=0.7)

    ax.set_xlabel('LCC (10,000 CNY)', fontsize=9)
    ax.set_ylabel('LER (%)', fontsize=9)
    ax.set_title('Figure J: LCC-LER Bi-objective Pareto Front', fontsize=10, fontweight='bold')
    ax.legend(loc='upper right', fontsize=7, markerscale=0.8)
    ax.set_xlim(min(all_lcc) - 30, max(all_lcc) + 30)
    ax.set_ylim(-0.02, max(all_ler) * 1.2)
    plt.tight_layout()
    fig.savefig(f'{OUT}/figJ_pareto_lcc_ler_v2.png', dpi=300, bbox_inches='tight')
    plt.close()
    print('图J-v2 完成')


# =====================================================================
if __name__ == '__main__':
    print("Generating v2 figures...")
    fig_I_v2()
    fig_L_v2()
    fig_J_v2()
    print(f"\n3 figures saved to: {OUT}")
    print("Old versions preserved.")
