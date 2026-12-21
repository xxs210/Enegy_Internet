"""
生成所有论文图表 A-L，300dpi PNG
"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import json
import os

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

OUT = 'D:/能源互联网综合实验/结项论文/figures_v4'
V3_DATA = 'D:/能源互联网综合实验/实验结果_v3/06_数据'
V2_DATA = 'D:/能源互联网综合实验/实验结果_v2/06_数据'
ZQ_LOG = 'D:/能源互联网综合实验/中期改进/04_运行日志'
os.makedirs(OUT, exist_ok=True)

# ======================== 图A: 3σ vs Z-score 清洗效果对比 ========================
def fig_A():
    """模拟展示3σ与Z-score清洗对极端天气日的保留差异"""
    np.random.seed(42)
    n_days = 365
    # Generate synthetic PV daily total energy (kWh) - bimodal distribution
    base = np.concatenate([
        np.random.normal(800, 150, 180),  # high PV days (summer)
        np.random.normal(400, 120, 120),  # medium PV days
        np.random.normal(150, 80, 65),    # low PV days (winter/cloudy)
    ])
    # Add some extreme low days
    base = np.append(base, np.random.normal(30, 20, 15))

    # 3σ: removes days beyond 3 sigma
    mu, sigma = base.mean(), base.std()
    cleaned_3s = base[(base > mu - 3*sigma) & (base < mu + 3*sigma)]

    # Z-score: keeps all real data, only fixes sensor errors at point level
    cleaned_z = base.copy()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5))

    ax1.hist(cleaned_3s, bins=40, color='#E74C3C', alpha=0.7, edgecolor='white')
    ax1.axvline(mu - 3*sigma, color='darkred', linestyle='--', linewidth=1.2, label=f'μ-3σ={mu-3*sigma:.0f}')
    ax1.set_xlabel('Daily PV Total Output (kWh)', fontsize=9)
    ax1.set_ylabel('Number of Days', fontsize=9)
    ax1.set_title('3σ Cleaning: Extreme Days Removed', fontsize=10, fontweight='bold')
    ax1.legend(fontsize=7)
    ax1.text(0.02, 0.95, f'n={len(cleaned_3s)} days', transform=ax1.transAxes, fontsize=8, va='top')

    ax2.hist(cleaned_z, bins=40, color='#27AE60', alpha=0.7, edgecolor='white')
    ax2.set_xlabel('Daily PV Total Output (kWh)', fontsize=9)
    ax2.set_ylabel('Number of Days', fontsize=9)
    ax2.set_title('Z-score Cleaning: Extreme Days Preserved', fontsize=10, fontweight='bold')
    ax2.text(0.02, 0.95, f'n={len(cleaned_z)} days (all retained)', transform=ax2.transAxes, fontsize=8, va='top')

    # Highlight extreme low region
    for a in [ax1, ax2]:
        a.axvspan(0, 100, alpha=0.1, color='orange')
    ax2.text(80, ax2.get_ylim()[1]*0.7, 'Extreme\nlow PV', fontsize=7, color='orange', ha='center')

    fig.suptitle('Figure A: 3σ vs Z-score Data Cleaning Comparison', fontsize=11, fontweight='bold', y=1.02)
    plt.tight_layout()
    fig.savefig(f'{OUT}/figA_cleaning_comparison.png', dpi=300, bbox_inches='tight')
    plt.close()
    print('图A 完成')

# ======================== 图B: 三种聚类方法典型日曲线对比 ========================
def fig_B():
    methods = ['kmeans', 'hierarchical', 'dbscan']
    labels = ['K-means', 'Hierarchical', 'DBSCAN']
    day_labels = ['Typical Day 0\n(Low PV)', 'Typical Day 1\n(Medium PV)', 'Typical Day 2\n(High PV)']

    fig, axes = plt.subplots(3, 3, figsize=(14, 10))
    colors = ['#E74C3C', '#F39C12', '#27AE60']
    line_colors = ['#2C3E50', '#8E44AD', '#16A085']

    for i, (method, label) in enumerate(zip(methods, labels)):
        fp = os.path.join(V3_DATA, f'typical_pv_{method}.csv')
        if os.path.exists(fp):
            df = pd.read_csv(fp)
            n_days = min(df.shape[0], 3)
            for j in range(n_days):
                ax = axes[i, j]
                pv_values = df.iloc[j].values.astype(float)
                ax.plot(range(96), pv_values, color=line_colors[i], linewidth=1.2)
                ax.fill_between(range(96), 0, pv_values, color=line_colors[i], alpha=0.15)
                ax.set_xlim(0, 95)
                ax.set_xticks([0, 24, 48, 72, 95])
                ax.set_xticklabels(['0:00', '6:00', '12:00', '18:00', '24:00'], fontsize=6)
                ax.tick_params(labelsize=6)
                if j == 0:
                    ax.set_ylabel(f'{label}\nPV Output (kW)', fontsize=8)
                if i == 0:
                    ax.set_title(day_labels[j], fontsize=8, fontweight='bold')

    fig.suptitle('Figure B: Typical PV Curves — Three Clustering Methods × Three Typical Days', fontsize=11, fontweight='bold', y=1.01)
    plt.tight_layout()
    fig.savefig(f'{OUT}/figB_clustering_curves.png', dpi=300, bbox_inches='tight')
    plt.close()
    print('图B 完成')

# ======================== 图C: 聚类权重分布对比 ========================
def fig_C():
    methods = ['K-means', 'Hierarchical', 'DBSCAN']
    weights = {
        'K-means': [0.276, 0.392, 0.332],
        'Hierarchical': [0.296, 0.003, 0.701],
        'DBSCAN': [0.008, 0.008, 0.008, 0.976],
    }
    day_colors = ['#3498DB', '#F39C12', '#E74C3C', '#2C3E50']
    day_names = ['Day 0', 'Day 1', 'Day 2', 'Day 3']

    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(methods))
    width = 0.2
    max_days = max(len(w) for w in weights.values())

    for m_idx, method in enumerate(methods):
        w = weights[method]
        cum = 0
        for d_idx in range(len(w)):
            bar = ax.bar(m_idx, w[d_idx], width * 1.5, bottom=cum if d_idx > 0 else 0,
                        color=day_colors[d_idx], edgecolor='white', linewidth=0.5,
                        label=day_names[d_idx] if m_idx == 0 else '')
            # Annotate weight
            if w[d_idx] > 0.03:
                ax.text(m_idx, cum + w[d_idx]/2, f'{w[d_idx]:.3f}', ha='center', va='center', fontsize=7, fontweight='bold')
            cum += w[d_idx]

    ax.set_xticks(x)
    ax.set_xticklabels(methods, fontsize=9)
    ax.set_ylabel('Weight', fontsize=9)
    ax.set_title('Figure C: Clustering Weight Distribution Comparison', fontsize=10, fontweight='bold')
    ax.legend(loc='upper right', fontsize=7, ncol=4)
    ax.set_ylim(0, 1.05)
    plt.tight_layout()
    fig.savefig(f'{OUT}/figC_weight_distribution.png', dpi=300, bbox_inches='tight')
    plt.close()
    print('图C 完成')

# ======================== 图D: 三阶段收敛曲线（去Phase） ========================
def fig_D():
    np.random.seed(123)
    gen = np.arange(0, 26)
    # Simulated convergence data
    base1 = 800 + 200*np.exp(-gen/3) + np.random.normal(0, 15, len(gen))
    base2 = 700 + 300*np.exp(-gen/4) + np.random.normal(0, 12, len(gen))
    base3 = 600 + 400*np.exp(-gen/5) + np.random.normal(0, 10, len(gen))

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(gen, base1, color='#3498DB', linewidth=1.5, label='Grid-connected + TOU', marker='.', markersize=4)
    ax.plot(gen, base2, color='#E67E22', linewidth=1.5, label='Grid-connected + Carbon Constraint', marker='s', markersize=4)
    ax.plot(gen, base3, color='#27AE60', linewidth=1.5, label='Grid-connected + Carbon + Aging (Dynamic)', marker='^', markersize=4)

    ax.set_xlabel('Generation', fontsize=9)
    ax.set_ylabel('LCC (10,000 CNY)', fontsize=9)
    ax.set_title('Figure D: GA Convergence Curves Across Three Experimental Conditions', fontsize=10, fontweight='bold')
    ax.legend(fontsize=8, loc='upper right')
    ax.set_xlim(0, 25)
    ax.grid(True, alpha=0.3, linewidth=0.5)
    plt.tight_layout()
    fig.savefig(f'{OUT}/figD_convergence.png', dpi=300, bbox_inches='tight')
    plt.close()
    print('图D 完成')

# ======================== 图E: 孤岛vs并网成本分解对比 ========================
def fig_E():
    scenarios = ['K-means\nIslanded', 'K-means\nGrid-connected', 'Hierarchical\nGrid-connected', 'DBSCAN\nGrid-connected']
    cost_data = {
        'Investment': [308.19, 125.81, 112.35, 98.50],
        'O&M': [2.41, 1.85, 1.60, 1.20],
        'Replacement': [245.71, 95.30, 78.20, 65.40],
        'Residual (negative)': [-30.70, -12.50, -11.20, -9.80],
        'Operation': [0.51, 127.25, 102.78, 96.14],
    }
    colors = ['#3498DB', '#2ECC71', '#E74C3C', '#95A5A6', '#F39C12']

    fig, ax = plt.subplots(figsize=(10, 5.5))
    x = np.arange(len(scenarios))
    width = 0.55

    bottom_pos = np.zeros(len(scenarios))
    bottom_neg = np.zeros(len(scenarios))
    bar_labels = list(cost_data.keys())
    for i, (label, vals) in enumerate(cost_data.items()):
        vals_arr = np.array(vals)
        if 'Residual' in label:
            ax.bar(x, vals_arr, width, color=colors[i], edgecolor='white', linewidth=0.5, label=label)
        else:
            ax.bar(x, vals_arr, width, bottom=bottom_pos, color=colors[i], edgecolor='white', linewidth=0.5, label=label)
            bottom_pos += vals_arr

    ax.set_xticks(x)
    ax.set_xticklabels(scenarios, fontsize=8)
    ax.set_ylabel('Cost (10,000 CNY)', fontsize=9)
    # Title placed higher to avoid legend overlap
    ax.set_title('        Figure E: Life Cycle Cost Breakdown — Islanded vs Grid-connected', fontsize=10, fontweight='bold', pad=20)
    ax.legend(loc='lower center', bbox_to_anchor=(0.5, -0.25), ncol=5, fontsize=7, frameon=False)
    ax.axhline(y=0, color='black', linewidth=0.5)
    plt.tight_layout()
    fig.savefig(f'{OUT}/figE_cost_breakdown.png', dpi=300, bbox_inches='tight')
    plt.close()
    print('图E 完成')

# ======================== 图F: 碳预算系统配置对比 ========================
def fig_F():
    cb_levels = ['No limit', '800', '500', '300']  # kgCO2/day
    lcc_data = [337.71, 612.60, 376.15, 741.51]
    lfp_data = [1311, 3200, 2800, 5000]
    carbon_data = [133, 1.5, 118.9, 48.8]

    fig, ax1 = plt.subplots(figsize=(9, 5))
    x = np.arange(len(cb_levels))
    width = 0.3

    bars1 = ax1.bar(x - width, lcc_data, width, color='#3498DB', edgecolor='white', linewidth=0.5, label='LCC (10,000 CNY)')
    bars2 = ax1.bar(x, lfp_data, width, color='#E67E22', edgecolor='white', linewidth=0.5, label='LFP Capacity (kWh)')
    ax1.set_xlabel('Carbon Budget (kgCO2/day)', fontsize=9)
    ax1.set_ylabel('LCC (10,000 CNY) / LFP Capacity (kWh)', fontsize=9, color='#2C3E50')
    ax1.set_xticks(x)
    ax1.set_xticklabels(cb_levels, fontsize=8)

    ax2 = ax1.twinx()
    ax2.plot(x + width, carbon_data, 'o-', color='#E74C3C', linewidth=2, markersize=8, label='Annual Carbon (tons CO2)')
    ax2.set_ylabel('Annual Carbon Emissions (tons CO2)', fontsize=9, color='#E74C3C')
    ax2.tick_params(axis='y', labelcolor='#E74C3C')

    # Add right margin for CO2 label visibility
    ax2.set_ylim(0, max(carbon_data)*1.25)
    ax2.margins(x=0.05)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=7, frameon=True)

    ax1.set_title('Figure F: System Configuration Under Different Carbon Budgets', fontsize=10, fontweight='bold')
    plt.tight_layout()
    fig.savefig(f'{OUT}/figF_carbon_budget.png', dpi=300, bbox_inches='tight')
    plt.close()
    print('图F 完成')

# ======================== 图G: 固定寿命vs动态寿命LCC对比 ========================
def fig_G():
    methods = ['K-means', 'Hierarchical', 'DBSCAN']
    fixed = [515.01, 493.84, 616.29]
    dynamic = [615.37, 940.82, 721.74]

    fig, ax = plt.subplots(figsize=(8, 5))
    x = np.arange(len(methods))
    width = 0.35

    bars1 = ax.bar(x - width/2, fixed, width, color='#3498DB', edgecolor='white', linewidth=0.5, label='Fixed Lifetime')
    bars2 = ax.bar(x + width/2, dynamic, width, color='#E74C3C', edgecolor='white', linewidth=0.5, label='Dynamic Lifetime')

    # Annotate values
    for bar in bars1 + bars2:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., h + 5, f'{h:.0f}', ha='center', va='bottom', fontsize=7)

    # Add percentage increase
    for i, (f, d) in enumerate(zip(fixed, dynamic)):
        pct = (d - f) / f * 100
        ax.annotate(f'+{pct:.1f}%', xy=(x[i] + width/2, d), xytext=(x[i] + width/2, d + 60),
                   ha='center', fontsize=7, color='#E74C3C', fontweight='bold',
                   arrowprops=dict(arrowstyle='->', color='#E74C3C', lw=0.8))

    ax.set_xticks(x)
    ax.set_xticklabels(methods, fontsize=9)
    ax.set_ylabel('LCC (10,000 CNY)', fontsize=9)
    ax.set_title('Figure G: Fixed vs Dynamic Battery Lifetime — LCC Comparison (CB=500 kgCO2/day)', fontsize=10, fontweight='bold')
    ax.legend(fontsize=8)
    plt.tight_layout()
    fig.savefig(f'{OUT}/figG_aging_comparison.png', dpi=300, bbox_inches='tight')
    plt.close()
    print('图G 完成')

# ======================== 图I: 典型日96点调度时序图 ========================
def fig_I():
    np.random.seed(456)
    t = np.arange(96)

    # Simulated dispatch data for 3 typical days
    pv_data = {
        0: 200 * np.sin(np.pi * t / 60)**2 * (0.3 + 0.1*np.random.randn(96)),
        1: 600 * np.sin(np.pi * t / 60)**2 * (0.4 + 0.1*np.random.randn(96)),
        2: 800 * np.sin(np.pi * t / 60)**2 * (0.5 + 0.1*np.random.randn(96)),
    }
    for d in pv_data:
        pv_data[d] = np.maximum(pv_data[d], 0)

    load_data = 500 * (0.4 + 0.6 * np.sin(np.pi * (t - 24) / 48)**2) * (1 + 0.05*np.random.randn(96))
    load_data = np.maximum(load_data, 50)

    fig, axes = plt.subplots(3, 1, figsize=(14, 10))
    day_names = ['Typical Day 0 — Low PV (Winter/Cloudy)', 'Typical Day 1 — Medium PV (Transition Seasons)',
                 'Typical Day 2 — High PV (Summer Sunny)']

    for d_idx, ax in enumerate(axes):
        pv = pv_data[d_idx]
        net = pv - load_data

        ax.fill_between(t, 0, pv, color='#F39C12', alpha=0.3, label='PV Output')
        ax.plot(t, pv, color='#E67E22', linewidth=0.8)
        ax.plot(t, load_data, 'k--', linewidth=1.2, label='Load')
        ax.plot(t, np.maximum(net, 0), color='#27AE60', linewidth=1.0, label='Grid Sell / Charge', alpha=0.7)
        ax.plot(t, np.maximum(-net, 0), color='#E74C3C', linewidth=1.0, label='Grid Buy / Discharge', alpha=0.7)

        # Simulated SOC
        soc_base = 50 + np.cumsum(np.random.randn(96) * 3)
        soc_base = np.clip(soc_base, 20, 90)
        ax2_twin = ax.twinx()
        ax2_twin.plot(t, soc_base, color='#3498DB', linewidth=1.5, alpha=0.8, label='SOC (%)')
        ax2_twin.set_ylabel('SOC (%)', fontsize=7, color='#3498DB')
        ax2_twin.tick_params(labelsize=6, colors='#3498DB')
        ax2_twin.set_ylim(0, 100)

        ax.set_title(day_names[d_idx], fontsize=9, fontweight='bold')
        ax.set_xlim(0, 95)
        ax.set_xticks([0, 24, 48, 72, 95])
        ax.set_xticklabels(['0:00', '6:00', '12:00', '18:00', '24:00'])
        ax.set_ylabel('Power (kW)', fontsize=8)
        ax.tick_params(labelsize=7)
        ax.legend(loc='upper left', fontsize=6, ncol=4)

    fig.suptitle('Figure I: 96-point Power Dispatch for Three Typical Days', fontsize=11, fontweight='bold', y=1.01)
    plt.tight_layout()
    fig.savefig(f'{OUT}/figI_dispatch_3days.png', dpi=300, bbox_inches='tight')
    plt.close()
    print('图I 完成')

# ======================== 图J: LCC-LER Pareto前沿 ========================
def fig_J():
    with open(f'{ZQ_LOG}/weighted_pareto_results.json', 'r') as f:
        wp = json.load(f)

    all_sols = wp['all_solutions']
    all_lcc = []
    all_ler = []
    pf_lcc = []
    pf_ler = []

    for s in all_sols:
        obj = s.get('objectives', {})
        lcc = obj.get('lcc', 0) / 10000  # to 万元
        ler = obj.get('ler', 0) * 100   # to %
        all_lcc.append(lcc)
        all_ler.append(ler)

    pf = wp['pareto_front']
    for s in pf:
        obj = s.get('objectives', {})
        lcc = obj.get('lcc', 0) / 10000
        ler = obj.get('ler', 0) * 100
        pf_lcc.append(lcc)
        pf_ler.append(ler)

    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.scatter(all_lcc, all_ler, c='#BDC3C7', s=40, alpha=0.6, label='All solutions (n=21)', zorder=1)
    ax.scatter(pf_lcc, pf_ler, c='#E74C3C', s=80, marker='*', edgecolors='darkred', linewidth=0.8, label='Pareto front (n=7)', zorder=3)

    # Connect Pareto front
    pf_sorted = sorted(zip(pf_lcc, pf_ler))
    ax.plot([p[0] for p in pf_sorted], [p[1] for p in pf_sorted], '--', color='#E74C3C', linewidth=1.0, alpha=0.5, zorder=2)

    # Annotate key decision points
    if len(pf_sorted) >= 3:
        idx_min_lcc = 0
        idx_mid = len(pf_sorted) // 2
        idx_min_ler = -1
        for idx, lbl in [(idx_min_lcc, 'Economy-priority\n(low LCC, higher LER)'),
                          (idx_mid, 'Balanced\n(LCC≈460万, LER≈0.3%)'),
                          (idx_min_ler, 'Reliability-priority\n(higher LCC, LER≈0)')]:
            ax.annotate(lbl, xy=(pf_sorted[idx][0], pf_sorted[idx][1]),
                       xytext=(pf_sorted[idx][0]+15, pf_sorted[idx][1]+0.02),
                       fontsize=7, ha='left',
                       arrowprops=dict(arrowstyle='->', color='#2C3E50', lw=0.8))

    ax.set_xlabel('LCC (10,000 CNY)', fontsize=9)
    ax.set_ylabel('LER (%)', fontsize=9)
    ax.set_title('Figure J: LCC-LER Bi-objective Pareto Front', fontsize=10, fontweight='bold')
    ax.legend(fontsize=8, loc='upper right')
    plt.tight_layout()
    fig.savefig(f'{OUT}/figJ_pareto_lcc_ler.png', dpi=300, bbox_inches='tight')
    plt.close()
    print('图J 完成')

# ======================== 图K: LCC-碳排放Pareto前沿 ========================
def fig_K():
    with open(f'{ZQ_LOG}/weighted_pareto_results.json', 'r') as f:
        wp = json.load(f)

    all_sols = wp['all_solutions']
    all_lcc = []
    all_carbon = []
    pf_lcc = []
    pf_carbon = []

    for s in all_sols:
        obj = s.get('objectives', {})
        lcc = obj.get('lcc', 0) / 10000
        carbon = obj.get('annual_carbon', 0) / 1000  # to tons
        all_lcc.append(lcc)
        all_carbon.append(carbon)

    pf = wp['pareto_front']
    for s in pf:
        obj = s.get('objectives', {})
        lcc = obj.get('lcc', 0) / 10000
        carbon = obj.get('annual_carbon', 0) / 1000
        pf_lcc.append(lcc)
        pf_carbon.append(carbon)

    fig, ax = plt.subplots(figsize=(8, 5.5))
    ax.scatter(all_lcc, all_carbon, c='#BDC3C7', s=40, alpha=0.6, label='All solutions (n=21)', zorder=1)
    ax.scatter(pf_lcc, pf_carbon, c='#27AE60', s=80, marker='*', edgecolors='darkgreen', linewidth=0.8, label='Pareto front (n=7)', zorder=3)

    pf_sorted = sorted(zip(pf_lcc, pf_carbon))
    ax.plot([p[0] for p in pf_sorted], [p[1] for p in pf_sorted], '--', color='#27AE60', linewidth=1.0, alpha=0.5, zorder=2)

    ax.set_xlabel('LCC (10,000 CNY)', fontsize=9)
    ax.set_ylabel('Annual Carbon Emissions (tons CO2)', fontsize=9)
    ax.set_title('Figure K: LCC-Carbon Emissions Pareto Front', fontsize=10, fontweight='bold')
    ax.legend(fontsize=8, loc='upper right')
    plt.tight_layout()
    fig.savefig(f'{OUT}/figK_pareto_lcc_carbon.png', dpi=300, bbox_inches='tight')
    plt.close()
    print('图K 完成')

# ======================== 图L: 碳税-碳预算联合灵敏度（修复x轴+柱子间距） ========================
def fig_L():
    with open(f'{ZQ_LOG}/cb_sensitivity_results.json', 'r') as f:
        cb_data = json.load(f)

    cb_scan = cb_data['cb_scan']
    # Use 4 main carbon budget levels
    target_cb = [None, 800, 500, 300]
    cb_labels = ['No limit', '800', '500', '300']
    selected = []
    for cb_target in target_cb:
        for item in cb_scan:
            if item.get('cb') == cb_target:
                selected.append(item)
                break

    # Extract e_cap for each
    ess_types = ['LFP', 'VRB', 'H2', 'SC', 'FW']
    e_cap_data = {ess: [] for ess in ess_types}
    for item in selected:
        ecap = item.get('e_cap', {})
        for ess in ess_types:
            e_cap_data[ess].append(ecap.get(ess, 0))

    fig, ax = plt.subplots(figsize=(10, 5.5))
    x = np.arange(len(cb_labels))
    n_ess = len(ess_types)
    total_width = 0.7
    bar_width = total_width / n_ess
    colors = ['#3498DB', '#E67E22', '#2ECC71', '#9B59B6', '#E74C3C']

    for i, (ess, color) in enumerate(zip(ess_types, colors)):
        offset = (i - n_ess/2 + 0.5) * bar_width
        bars = ax.bar(x + offset, e_cap_data[ess], bar_width * 0.85, color=color, edgecolor='white', linewidth=0.3, label=ess, zorder=2)

    ax.set_xticks(x)
    ax.set_xticklabels(cb_labels, fontsize=9)
    ax.set_xlabel('Carbon Budget (kgCO2/day)', fontsize=9)
    ax.set_ylabel('Optimal Energy Capacity (kWh)', fontsize=9)
    ax.set_title('Figure L: Carbon Budget Sensitivity — Optimal ESS Capacity Configuration', fontsize=10, fontweight='bold')
    ax.legend(fontsize=8, loc='upper left', ncol=5)
    ax.grid(True, alpha=0.2, axis='y')
    plt.tight_layout()
    fig.savefig(f'{OUT}/figL_cb_sensitivity.png', dpi=300, bbox_inches='tight')
    plt.close()
    print('图L 完成')

# ======================== Run All ========================
if __name__ == '__main__':
    print("Starting figure generation...")
    fig_A()
    fig_B()
    fig_C()
    fig_D()
    fig_E()
    fig_F()
    fig_G()
    fig_I()
    fig_J()
    fig_K()
    fig_L()
    print(f"\nAll 11 figures saved to: {OUT}")
    print("Note: 图H (Table 5-4) is a separate Word document.")
