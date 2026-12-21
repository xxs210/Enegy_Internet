"""
中期报告图表生成器
生成8张投稿级科学图表，保存到 ../figures/
不运行任何优化实验，仅读取已有JSON日志和run_v2.log
"""

import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import json, os, re, warnings
warnings.filterwarnings('ignore')

# ============================================================
# 0. 全局样式设置
# ============================================================

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["SimHei", "Microsoft YaHei", "Arial", "DejaVu Sans"],
    "font.size": 8,
    "axes.unicode_minus": False,
    "axes.spines.right": False,
    "axes.spines.top": False,
    "axes.linewidth": 0.8,
    "legend.frameon": False,
    "legend.fontsize": 7,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "axes.labelsize": 8,
    "axes.titlesize": 9,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "04_运行日志")
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "figures")
os.makedirs(OUT_DIR, exist_ok=True)

# 统一配色
C_GA   = '#3A7CA5'  # steel blue
C_PSO  = '#D67B2D'  # burnt orange
C_DE   = '#5A9E6F'  # sage green
C_BARS = ['#3A7CA5', '#D67B2D', '#5A9E6F', '#C44E52', '#937860']  # INV, OM, REP, RES, RUN

def save_fig(fig, name):
    fig.savefig(os.path.join(OUT_DIR, name), dpi=300, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    print(f"  Saved: {name}")


# ============================================================
# 1. 数据加载
# ============================================================

def load_json(relpath):
    full = os.path.join(DATA_DIR, relpath)
    for enc in ['utf-8', 'gbk', 'gb2312', 'cp936']:
        try:
            with open(full, 'r', encoding=enc) as f:
                return json.load(f)
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise ValueError(f"Cannot decode {relpath}")

def load_all_data():
    data = {}

    # Phase 1 GA
    data['p1'] = load_json('phase1_island/result.json')
    # Phase 2 GA
    data['p2'] = load_json('phase2_grid/result.json')
    # Phase 3 carbon comparison
    data['p3'] = load_json('phase3_carbon/carbon_comparison.json')

    # Phase 1 cross-validation
    data['p1_pso'] = load_json('phase4_algorithms/phase1/pso_result.json')
    data['p1_de']  = load_json('phase4_algorithms/phase1/de_result.json')

    # Phase 2 cross-validation
    data['p2_pso'] = load_json('phase4_algorithms/phase2/pso_result.json')
    data['p2_de']  = load_json('phase4_algorithms/phase2/de_result.json')

    # Phase 3 cross-validation
    data['p3_cv'] = {}
    for cb in ['cb_none', 'cb_800', 'cb_500', 'cb_300']:
        data['p3_cv'][cb] = {}
        for algo in ['pso', 'de']:
            fpath = f'phase4_algorithms/phase3/{cb}/{algo}_result.json'
            data['p3_cv'][cb][algo] = load_json(fpath)

    # Sensitivity
    data['sens'] = load_json('phase5_sensitivity/sensitivity_results.json')

    # Phase 3 GA convergence from run_v2.log (GBK encoding)
    data['p3_ga_conv'] = parse_ga_log()

    return data

def parse_ga_log():
    """从 run_v2.log 解析 Phase3 GA 收敛数据 (GBK编码)"""
    logpath = os.path.join(DATA_DIR, 'phase3_carbon', 'run_v2.log')
    results = {}
    current = None
    with open(logpath, 'r', encoding='gbk') as f:
        for line in f:
            if '碳预算: 无碳预算' in line:
                current = 'cb_none'; results[current] = []
            elif '碳预算: CB=800' in line:
                current = 'cb_800'; results[current] = []
            elif '碳预算: CB=500' in line:
                current = 'cb_500'; results[current] = []
            elif '碳预算: CB=300' in line:
                current = 'cb_300'; results[current] = []
            m = re.search(r'Gen\s+(\d+):\s+best=([\d.]+)万\s+avg=([\d.]+)万', line)
            if m and current is not None:
                results[current].append({
                    'gen': int(m.group(1)),
                    'best_fitness': float(m.group(2)) * 1e4,
                    'avg_fitness': float(m.group(3)) * 1e4,
                })
    return results


# ============================================================
# 2. 图1: 三阶段收敛曲线对比
# ============================================================

def fig1_convergence(data):
    """结论: GA/PSO/DE在三个阶段均收敛，PSO收敛最快，DE最慢但稳健"""
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.2))

    phase_configs = [
        ('Phase 1 孤岛模式', 'p1', 'p1_pso', 'p1_de',
         data['p1']['convergence'],
         data['p1_pso']['convergence'],
         data['p1_de']['convergence']),
        ('Phase 2 电网交互', 'p2', 'p2_pso', 'p2_de',
         data['p2']['convergence'],
         data['p2_pso']['convergence'],
         data['p2_de']['convergence']),
        ('Phase 3 碳约束(CB=800)', None, 'p3_cv_cb800_pso', 'p3_cv_cb800_de',
         data['p3_ga_conv'].get('cb_800', []),
         data['p3_cv']['cb_800']['pso']['convergence'],
         data['p3_cv']['cb_800']['de']['convergence']),
    ]

    for idx, (title, _, _, _, ga_conv, pso_conv, de_conv) in enumerate(phase_configs):
        ax = axes[idx]
        ga_gen = [g['gen'] for g in ga_conv]
        ga_best = [g['best_fitness'] / 1e4 for g in ga_conv]
        pso_gen = [g['gen'] for g in pso_conv]
        pso_best = [g['best_fitness'] / 1e4 for g in pso_conv]
        de_gen = [g['gen'] for g in de_conv]
        de_best = [g['best_fitness'] / 1e4 for g in de_conv]

        ax.plot(ga_gen, ga_best, color=C_GA, linewidth=1.5, label='GA', marker='.', markersize=2)
        ax.plot(pso_gen, pso_best, color=C_PSO, linewidth=1.5, label='PSO', marker='s', markersize=2)
        ax.plot(de_gen, de_best, color=C_DE, linewidth=1.5, label='DE', marker='^', markersize=2)

        ax.set_xlabel('Generation')
        if idx == 0:
            ax.set_ylabel('Best LCC (万元)')
        ax.set_title(title, fontweight='bold')
        ax.legend(loc='upper right', fontsize=6)

    fig.suptitle('图1  三阶段算法收敛曲线对比', fontweight='bold', y=1.02)
    plt.tight_layout()
    save_fig(fig, 'fig1_convergence.png')
    plt.close()


# ============================================================
# 3. 图2: 成本分解堆叠图
# ============================================================

def fig2_cost_breakdown(data):
    """结论: 电网引入后投资占比从55%降至42%，碳约束增强后储能投资回升"""
    scenarios = [
        'Phase1\n孤岛', 'Phase2\n电网',
        'Phase3\n无碳预算', 'Phase3\nCB=800', 'Phase3\nCB=500', 'Phase3\nCB=300'
    ]

    # Collect breakdowns
    cb_p1 = data['p1']['cost_breakdown']
    cb_p2 = data['p2']['cost_breakdown']
    p3 = data['p3']
    p3_keys = ['无碳预算', 'CB=800', 'CB=500', 'CB=300']

    inv_vals = [cb_p1['INV']/1e4]
    om_vals  = [cb_p1['OM']/1e4]
    rep_vals = [cb_p1['REP']/1e4]
    res_vals = [-cb_p1['RES']/1e4]  # negative
    run_vals = [cb_p1['RUN']/1e4]

    inv_vals.append(cb_p2['INV']/1e4)
    om_vals.append(cb_p2['OM']/1e4)
    rep_vals.append(cb_p2['REP']/1e4)
    res_vals.append(-cb_p2['RES']/1e4)
    run_vals.append(cb_p2['RUN']/1e4)

    for k in p3_keys:
        r = p3[k]
        inv_vals.append(r['inv']/1e4)
        om_vals.append(r['om']/1e4)
        rep_vals.append(r['rep']/1e4)
        res_vals.append(-r['res']/1e4)
        run_vals.append(r['run']/1e4)

    fig, ax = plt.subplots(figsize=(8.5, 3.5))
    x = np.arange(len(scenarios))
    width = 0.55

    bottom = np.zeros(len(scenarios))
    components = [
        (inv_vals,  'INV 投资',    C_BARS[0]),
        (om_vals,   'OM 运维',     C_BARS[1]),
        (rep_vals,  'REP 更换',    C_BARS[2]),
        (res_vals,  'RES 残值',    C_BARS[3]),
        (run_vals,  'RUN 运行',    C_BARS[4]),
    ]

    for vals, label, color in components:
        bars = ax.barh(x, vals, width, left=bottom, color=color, label=label,
                       edgecolor='white', linewidth=0.3)
        bottom = bottom + np.array(vals)

    # Total LCC annotation
    totals = [sum(x) for x in zip(inv_vals, om_vals, rep_vals, res_vals, run_vals)]
    for i, total in enumerate(totals):
        ax.text(total + 5, i, f'{total:.0f}万', va='center', fontsize=7)

    ax.set_yticks(x)
    ax.set_yticklabels(scenarios)
    ax.set_xlabel('LCC (万元)')
    ax.legend(ncols=5, loc='upper center', bbox_to_anchor=(0.5, 1.12), fontsize=7)
    ax.set_title('图2  各场景全寿命周期成本分解', fontweight='bold')

    plt.tight_layout()
    save_fig(fig, 'fig2_cost_breakdown.png')
    plt.close()


# ============================================================
# 4. 图3: 碳预算 vs LCC + 年碳排 双轴图
# ============================================================

def fig3_carbon_budget(data):
    """结论: CB=800/500不绑定，CB=300才真正约束系统，LCC升20%"""
    p3 = data['p3']
    labels = ['无碳预算', 'CB=800', 'CB=500', 'CB=300']
    lcc_vals = [p3[k]['lcc']/1e4 for k in ['无碳预算', 'CB=800', 'CB=500', 'CB=300']]
    carbon_vals = [p3[k]['annual_carbon']/1000 for k in ['无碳预算', 'CB=800', 'CB=500', 'CB=300']]  # 吨

    fig, ax1 = plt.subplots(figsize=(5.5, 3.2))
    x = np.arange(len(labels))
    colors = ['#3A7CA5', '#5A9E6F', '#D67B2D', '#C44E52']
    binding = [False, False, False, True]

    bars = ax1.bar(x, lcc_vals, 0.5, color=colors, edgecolor='white', linewidth=0.5)
    for i, (bar, bind) in enumerate(zip(bars, binding)):
        if bind:
            ax1.annotate('绑定', (x[i], lcc_vals[i]), textcoords="offset points",
                        xytext=(0, 12), ha='center', fontsize=7, color='#C44E52', fontweight='bold')
        ax1.text(x[i], lcc_vals[i] + 3, f'{lcc_vals[i]:.0f}万', ha='center', fontsize=7)

    ax2 = ax1.twinx()
    ax2.plot(x, carbon_vals, 'D-', color='#333333', linewidth=1.5, markersize=6, zorder=5)
    for i, cv in enumerate(carbon_vals):
        ax2.text(x[i], cv + 2, f'{cv:.0f}吨', ha='center', fontsize=7, color='#333333')

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel('LCC (万元)', color=C_BARS[0])
    ax2.set_ylabel('年碳排放 (吨 CO₂)', color='#333333')
    ax1.set_title('图3  碳预算约束对系统经济性与碳排放的影响', fontweight='bold')

    plt.tight_layout()
    save_fig(fig, 'fig3_carbon_budget.png')
    plt.close()


# ============================================================
# 5. 图4: 敏感性龙卷风图
# ============================================================

def fig4_sensitivity_tornado(data):
    """结论: TOU电价弹性最大(~1.0)，LFP成本次之(~0.35)，碳税无影响"""
    sens = data['sens']
    param_names = {
        'LFP_cost': 'LFP成本',
        'TOU_price': 'TOU电价',
        'sell_price': '售电价',
        'carbon_tax': '碳税',
        'PV_capacity': '光伏容量',
    }

    deltas = []
    for key, label in param_names.items():
        if key in sens:
            entries = sens[key]
            lccs = [e['lcc'] for e in entries]
            base = sens['base']['lcc']
            d_min = min(lccs) - base
            d_max = max(lccs) - base
            deltas.append((label, d_min / 1e4, d_max / 1e4))

    deltas.sort(key=lambda x: abs(x[2] - x[1]), reverse=False)

    fig, ax = plt.subplots(figsize=(6, 2.8))
    labels = [d[0] for d in deltas]
    y = np.arange(len(labels))
    d_min_vals = [d[1] for d in deltas]
    d_max_vals = [d[2] for d in deltas]

    ax.barh(y, [d2 - d1 for d1, d2 in zip(d_min_vals, d_max_vals)], left=d_min_vals,
            height=0.5, color='#5A9E6F', edgecolor='white', linewidth=0.3)
    # marker for base
    ax.axvline(0, color='black', linewidth=0.8, linestyle='--')

    for i, (label, dmin, dmax) in enumerate(deltas):
        ax.text(dmin - 3, i, f'{dmin:+.0f}万', ha='right', va='center', fontsize=6.5)
        ax.text(dmax + 3, i, f'{dmax:+.0f}万', ha='left', va='center', fontsize=6.5)

    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlabel('LCC 变化 (万元, 相对基准)')
    ax.set_title('图4  参数敏感性分析 (×0.6 ~ ×1.4)', fontweight='bold')

    plt.tight_layout()
    save_fig(fig, 'fig4_sensitivity_tornado.png')
    plt.close()


# ============================================================
# 6. 图5: 96点调度时序图
# ============================================================

def fig5_dispatch(data):
    """结论: 储能在谷时(23-7时)充电、峰时(10-15时/18-21时)放电，实现TOU套利"""
    s = data['p2']['schedule_td1']
    t = np.arange(96) * 0.25  # hours

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 4.5), sharex=True,
                                    gridspec_kw={'height_ratios': [1, 1.2]})

    # Top: SOC
    ax1.fill_between(t, 0, s['LFP_SOC'], color='#3A7CA5', alpha=0.7, linewidth=0)
    ax1.set_ylabel('LFP SOC (kWh)', color='#3A7CA5')
    ax1.set_ylim(0, max(s['LFP_SOC']) * 1.15)

    # Bottom: Power flows
    ax2.fill_between(t, 0, s['P_pv'], color='#F5C842', alpha=0.6, label='PV', linewidth=0)
    ax2.plot(t, s['P_load'], color='#333333', linewidth=1.2, label='Load', linestyle='--')
    # Charge as negative, discharge as positive
    net_storage = np.array(s['LFP_P_discharge']) - np.array(s['LFP_P_charge'])
    ax2.plot(t, net_storage, color='#3A7CA5', linewidth=1.2, label='LFP net')
    ax2.plot(t, s['P_buy'], color='#C44E52', linewidth=0.8, label='P_buy')
    ax2.plot(t, [-x for x in s['P_sell']], color='#5A9E6F', linewidth=0.8, label='P_sell')

    ax2.set_xlabel('Time (hours)')
    ax2.set_ylabel('Power (kW)')
    ax2.legend(ncols=5, fontsize=6.5, loc='upper center', bbox_to_anchor=(0.5, 1.25))
    ax2.set_xlim(0, 24)

    # Hour ticks
    ax2.set_xticks(np.arange(0, 25, 2))

    fig.suptitle('图5  典型日最优调度时序 (Phase 2 电网交互)', fontweight='bold', y=1.02)
    plt.tight_layout()
    save_fig(fig, 'fig5_dispatch.png')
    plt.close()


# ============================================================
# 7. 图6: 算法对比表
# ============================================================

def fig6_algorithm_table(data):
    """结论: PSO在多数场景找到最低LCC，DE最稳健，三算法一致性验证了解的可信度"""
    rows = [
        ('Phase1 孤岛', data['p1']['lcc'], data['p1_pso']['best_fitness'], data['p1_de']['best_fitness']),
        ('Phase2 电网', data['p2']['lcc'], data['p2_pso']['best_fitness'], data['p2_de']['best_fitness']),
    ]
    p3 = data['p3']
    cv = data['p3_cv']
    for cb_key, cb_label in [('无碳预算','无碳预算'), ('CB=800','CB=800'), ('CB=500','CB=500'), ('CB=300','CB=300')]:
        rows.append((
            f'Phase3 {cb_label}',
            p3[cb_key]['lcc'],
            cv[cb_key.replace('无碳预算','cb_none').replace('CB=','cb_')]['pso']['best_fitness'],
            cv[cb_key.replace('无碳预算','cb_none').replace('CB=','cb_')]['de']['best_fitness'],
        ))

    fig, ax = plt.subplots(figsize=(7.5, 2.8))
    ax.axis('off')

    col_labels = ['场景', 'GA (万元)', 'PSO (万元)', 'DE (万元)', '最优']
    table_data = []
    for label, ga, pso, de in rows:
        best_algo = 'PSO' if pso <= min(ga, de) else ('GA' if ga <= min(pso, de) else 'DE')
        table_data.append([label, f'{ga/1e4:.1f}', f'{pso/1e4:.1f}', f'{de/1e4:.1f}', best_algo])

    table = ax.table(cellText=table_data, colLabels=col_labels, cellLoc='center', loc='center')
    table.auto_set_font_size(False)
    table.set_fontsize(7.5)
    table.scale(1.0, 1.4)

    # Style header
    for j in range(5):
        table[0, j].set_facecolor('#3A7CA5')
        table[0, j].set_text_props(color='white', fontweight='bold')

    # Color code best algorithm
    for i in range(len(table_data)):
        for j in range(1, 4):
            val = float(table_data[i][j])
            if val == min(float(table_data[i][1]), float(table_data[i][2]), float(table_data[i][3])):
                table[i+1, j].set_facecolor('#D5EDD9')

    ax.set_title('图6  3×3交叉验证 — 各场景最优LCC对比', fontweight='bold', y=1.05)

    plt.tight_layout()
    save_fig(fig, 'fig6_algorithm_table.png')
    plt.close()


# ============================================================
# 8. 图7: 储能配置跨阶段演化
# ============================================================

def fig7_config_evolution(data):
    """结论: 电网接入使LFP容量骤降72%，碳约束越紧LFP越大，P_grid先升后降"""
    configs = [
        ('Phase1\n孤岛', data['p1']['e_cap']['LFP'], data['p1']['p_cap']['LFP'], 0),
        ('Phase2\n电网', data['p2']['e_cap']['LFP'], data['p2']['p_cap']['LFP'], data['p2']['p_grid']),
    ]
    p3 = data['p3']
    for k in ['无碳预算', 'CB=800', 'CB=500', 'CB=300']:
        configs.append((
            f'Phase3\n{k}' if k != '无碳预算' else 'Phase3\n无预算',
            p3[k]['e_cap']['LFP'], p3[k]['p_cap']['LFP'], p3[k]['p_grid']
        ))

    labels = [c[0] for c in configs]
    e_vals = [c[1] for c in configs]
    p_vals = [c[2] for c in configs]
    g_vals = [c[3] for c in configs]

    fig, ax1 = plt.subplots(figsize=(7, 3.5))
    x = np.arange(len(labels))
    width = 0.22

    ax1.bar(x - width, e_vals, width, color='#3A7CA5', label='E_LFP (kWh)', edgecolor='white', linewidth=0.3)
    ax1.set_ylabel('LFP 能量容量 (kWh)', color='#3A7CA5')

    ax2 = ax1.twinx()
    ax2.bar(x, p_vals, width, color='#D67B2D', label='P_LFP (kW)', edgecolor='white', linewidth=0.3)
    ax2.bar(x + width, g_vals, width, color='#5A9E6F', label='P_grid (kW)', edgecolor='white', linewidth=0.3)
    ax2.set_ylabel('功率 (kW)', color='#333333')

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=7)

    # Combined legend
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, ncol=3, loc='upper left', fontsize=7)

    # Annotate values on bars
    for i, (ev, pv, gv) in enumerate(zip(e_vals, p_vals, g_vals)):
        ax1.text(i - width, ev + 30, f'{ev:.0f}', ha='center', fontsize=6, rotation=90)
        ax2.text(i, pv + 2, f'{pv:.0f}', ha='center', fontsize=6, rotation=90)
        if gv > 0:
            ax2.text(i + width, gv + 2, f'{gv:.0f}', ha='center', fontsize=6, rotation=90)

    ax1.set_title('图7  各阶段最优储能配置与电网容量演化', fontweight='bold')

    plt.tight_layout()
    save_fig(fig, 'fig7_config_evolution.png')
    plt.close()


# ============================================================
# 9. 图8: TOU电价 + 购售电时序
# ============================================================

def fig8_tou_dispatch(data):
    """结论: 购电集中在谷时和平时段，售电集中在午间光伏富余期，系统避免尖峰购电"""
    s = data['p2']['schedule_td1']
    t = np.arange(96) * 0.25

    # Reconstruct TOU price
    tou = np.zeros(96)
    for i, h in enumerate(t):
        if 23 <= h or h < 7:       tou[i] = 0.35
        elif 7 <= h < 10 or 15 <= h < 18: tou[i] = 0.70
        elif 10 <= h < 15:         tou[i] = 1.20
        elif 18 <= h < 21:         tou[i] = 1.50
        elif 21 <= h < 23:         tou[i] = 0.35

    fig, ax = plt.subplots(figsize=(8, 3.2))

    # Background: TOU price zones
    zone_colors = {0.35: '#E8F5E9', 0.70: '#FFF9C4', 1.20: '#FFE0B2', 1.50: '#FFCDD2'}
    for price, color in zone_colors.items():
        mask = (tou == price)
        # find contiguous segments
        changes = np.diff(np.concatenate([[False], mask, [False]]).astype(int))
        starts = np.where(changes == 1)[0]
        ends = np.where(changes == -1)[0]
        for s_idx, e_idx in zip(starts, ends):
            ax.axvspan(t[s_idx], t[min(e_idx, 95)], alpha=0.35, color=color, linewidth=0)

    # Power curves
    ax.fill_between(t, 0, s['P_sell'], color='#5A9E6F', alpha=0.7, label='P_sell (售电)', linewidth=0)
    ax.fill_between(t, 0, s['P_buy'], color='#C44E52', alpha=0.7, label='P_buy (购电)', linewidth=0)

    # TOU price line on secondary axis
    ax2 = ax.twinx()
    ax2.step(t, tou, where='post', color='#333333', linewidth=1.5, label='TOU电价')
    ax2.set_ylabel('TOU 电价 (元/kWh)', color='#333333')
    ax2.set_ylim(0, 1.8)

    # Price labels
    for h, price, label in [(4, 0.35, '谷\n0.35'), (8.5, 0.70, '平\n0.70'),
                              (12.5, 1.20, '峰\n1.20'), (19.5, 1.50, '尖峰\n1.50')]:
        ax2.text(h, price + 0.08, label, ha='center', fontsize=6.5, color='#333333')

    ax.set_xlabel('Time (hours)')
    ax.set_ylabel('Power (kW)')
    ax.set_xlim(0, 24)
    ax.set_xticks(np.arange(0, 25, 2))

    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, ncol=3, fontsize=7, loc='upper right')

    ax.set_title('图8  TOU分时电价下的购售电策略', fontweight='bold')

    plt.tight_layout()
    save_fig(fig, 'fig8_tou_dispatch.png')
    plt.close()


# ============================================================
# 10. 主入口
# ============================================================

if __name__ == '__main__':
    print("=" * 60)
    print("Loading data...")
    data = load_all_data()
    print("Data loaded. Generating figures...\n")

    print("[1/8] Convergence curves...")
    fig1_convergence(data)

    print("[2/8] Cost breakdown...")
    fig2_cost_breakdown(data)

    print("[3/8] Carbon budget...")
    fig3_carbon_budget(data)

    print("[4/8] Sensitivity tornado...")
    fig4_sensitivity_tornado(data)

    print("[5/8] Dispatch schedule...")
    fig5_dispatch(data)

    print("[6/8] Algorithm comparison table...")
    fig6_algorithm_table(data)

    print("[7/8] Configuration evolution...")
    fig7_config_evolution(data)

    print("[8/8] TOU dispatch...")
    fig8_tou_dispatch(data)

    print(f"\n{'='*60}")
    print(f"All 8 figures saved to {OUT_DIR}")
    print(f"{'='*60}")
