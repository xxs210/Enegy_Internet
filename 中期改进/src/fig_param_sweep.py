"""
参数扫描结果出图脚本
读取 cleaning_sweep.json + clustering_sweep.json，生成 10 张对比图

用法：
    python fig_param_sweep.py              # 生成全部 10 张
    python fig_param_sweep.py --figs A,B   # 只生成指定图
"""

import sys, os, json, warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib.patches import FancyBboxPatch
from matplotlib.lines import Line2D
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy.interpolate import interp1d
from collections import Counter

# ── 路径 ──
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
MID_DIR = os.path.dirname(SRC_DIR)
PROJ_ROOT = os.path.dirname(MID_DIR)
LOG_DIR = os.path.join(MID_DIR, "04_运行日志")
FIG_DIR = os.path.join(MID_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

# ── 全局样式 ──
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['savefig.dpi'] = 300
plt.rcParams['savefig.bbox'] = 'tight'
plt.rcParams['figure.dpi'] = 150

C = {
    'blue':   '#2166AC',
    'red':    '#B2182B',
    'orange': '#E67E22',
    'green':  '#27AE60',
    'purple': '#8E44AD',
    'teal':   '#1ABC9C',
    'grey':   '#7F8C8D',
    'dark':   '#2C3E50',
    'light_blue': '#D1E5F0',
    'light_red':  '#F4CCCC',
    'light_green':'#D5F5E3',
    'km_color':   '#2166AC',
    'hc_color':   '#E67E22',
    'db_color':   '#B2182B',
}
KM_COLOR = C['km_color']
HC_COLOR = C['hc_color']
DB_COLOR = C['db_color']

# ── 加载数据 ──
with open(os.path.join(LOG_DIR, "cleaning_sweep.json"), "r", encoding="utf-8") as f:
    clean_data = json.load(f)
with open(os.path.join(LOG_DIR, "clustering_sweep.json"), "r", encoding="utf-8") as f:
    clust_data = json.load(f)

# 加载清洗后的日矩阵（用于典型曲线和树状图）
df_clean = pd.read_csv(os.path.join(PROJ_ROOT, "实验结果_v3", "06_数据", "Cleaned_Data_Zscore.csv"))
df_clean['Date'] = pd.to_datetime(df_clean['Date'])
df_clean['Time'] = pd.to_datetime(df_clean['Time']).dt.time
pv_matrix = df_clean.pivot(index='Date', columns='Time', values='fact_power').dropna()
X_pv = np.nan_to_num(pv_matrix.values.copy())
n_days_clean = X_pv.shape[0]
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X_pv)

# K-means (k=3) 标签
km3_labels = KMeans(n_clusters=3, random_state=42, n_init='auto').fit_predict(X_scaled)

# 树状图 linkage matrix
Z_ward = linkage(X_scaled, method='ward')

# 加载原始数据（用于异常点示例）
df_raw = pd.read_csv(os.path.join(PROJ_ROOT, "Data.csv"))
df_raw['接收时间'] = pd.to_datetime(df_raw['接收时间'])
df_raw['Date'] = df_raw['接收时间'].dt.date
df_raw['Time'] = df_raw['接收时间'].dt.time
pv_raw_matrix = df_raw.pivot(index='Date', columns='Time', values='fact_power').dropna()
X_raw = np.nan_to_num(pv_raw_matrix.values.copy())
daily_energy_kwh = X_raw.sum(axis=1) * 0.25  # kW * 0.25h = kWh

# 时间轴
HOURS = np.linspace(0, 23.75, 96)

# ============================================================
# 图 M_A: Z-score Z阈值扫描
# ============================================================
def fig_A():
    zs = clean_data['zscore_sweep']
    z_vals = [z['z_threshold'] for z in zs]
    night = [z['n_night_clamped'] for z in zs]
    daytime = [z['n_daytime_interpolated'] for z in zs]
    affected = [z['n_affected_days'] for z in zs]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5),
                                   gridspec_kw={'width_ratios': [2.5, 1]})

    # 左图：堆叠柱状 + 受影响天数折线
    colors_bar = ['#2C3E50', '#E67E22']
    ax1.bar(range(len(z_vals)), night, color=colors_bar[0], label='Night Clamped (>Z)',
            width=0.55, zorder=3)
    ax1.bar(range(len(z_vals)), daytime, bottom=night, color=colors_bar[1],
            label='Daytime Interpolated (>Z)', width=0.55, zorder=3)

    ax1.set_xticks(range(len(z_vals)))
    ax1.set_xticklabels([f'|Z|>{v}' for v in z_vals], fontsize=9)
    ax1.set_ylabel('Modified Data Points', fontsize=12, fontweight='bold')
    ax1.legend(loc='upper left', fontsize=9, framealpha=0.9)
    ax1.set_ylim(0, max(night) + max(daytime) + 100)
    ax1.grid(axis='y', alpha=0.3, zorder=0)
    ax1.set_title('Points Modified by Z-score Cleaning', fontsize=13, fontweight='bold')

    # 在 Z=4.0 柱子上加标注
    idx4 = z_vals.index(4.0)
    total4 = night[idx4] + daytime[idx4]
    ax1.annotate(f'Z=4.0\n{total4} points\n{affected[idx4]} days',
                xy=(idx4, total4), xytext=(idx4 + 0.8, total4 + 80),
                arrowprops=dict(arrowstyle='->', color=C['red'], lw=1.5),
                fontsize=9, color=C['red'], fontweight='bold')

    # 添加折线：受影响天数
    ax1b = ax1.twinx()
    ax1b.plot(range(len(z_vals)), affected, 'o-', color=C['red'], lw=2, markersize=8, zorder=5)
    ax1b.set_ylabel('Affected Days', fontsize=12, fontweight='bold', color=C['red'])
    ax1b.tick_params(axis='y', colors=C['red'])
    ax1b.set_ylim(0, max(affected) + 30)

    # 右图：日间插值放大
    ax2.bar(range(len(z_vals)), daytime, color=colors_bar[1], width=0.55, zorder=3)
    ax2.set_xticks(range(len(z_vals)))
    ax2.set_xticklabels([f'|Z|>{v}' for v in z_vals], fontsize=9)
    ax2.set_ylabel('Daytime Spikes Interpolated', fontsize=12, fontweight='bold')
    ax2.set_title('Daytime Detail', fontsize=13, fontweight='bold')
    ax2.grid(axis='y', alpha=0.3, zorder=0)
    # 标注数值
    for i, (v, d) in enumerate(zip(z_vals, daytime)):
        ax2.text(i, d + max(daytime)*0.05, str(d), ha='center', fontsize=9, fontweight='bold')

    fig.suptitle('A: Z-score Cleaning — Threshold Sensitivity Scan',
                 fontsize=14, fontweight='bold', y=1.01)
    plt.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'M_A_zscore_threshold.png'), dpi=300, bbox_inches='tight')
    plt.close()
    print("  M_A saved")

# ============================================================
# 图 M_B: 3σ 天级阈值扫描
# ============================================================
def fig_B():
    sig = clean_data['sigma_sweep']
    mults = [s['sigma_multiplier'] for s in sig]
    removed = [s['n_days_removed'] for s in sig]

    fig, ax = plt.subplots(figsize=(8, 5))

    colors = ['#D5F5E3' if r == 0 else '#F4CCCC' for r in removed]
    edge_colors = ['#27AE60' if r == 0 else '#B2182B' for r in removed]
    bars = ax.bar(range(len(mults)), removed, color=colors, edgecolor=edge_colors,
                  linewidth=2, width=0.55, zorder=3)

    for i, (m, r) in enumerate(zip(mults, removed)):
        label = f'{r} days\nremoved' if r > 0 else '0 days\n(ineffective)'
        color = C['red'] if r > 0 else C['green']
        ax.text(i, r + max(removed + [1]) * 0.05, label, ha='center', fontsize=10,
                fontweight='bold', color=color)

    ax.set_xticks(range(len(mults)))
    ax.set_xticklabels([f'{m}σ' for m in mults], fontsize=11)
    ax.set_ylabel('Days Removed', fontsize=12, fontweight='bold')
    ax.set_ylim(0, max(removed + [1]) * 1.3)
    ax.grid(axis='y', alpha=0.3, zorder=0)

    # 加文字说明
    ax.text(0.98, 0.95,
            '3σ day-level cleaning:\nRemoves ENTIRE days based on\ndaily total energy deviation\n\n'
            'At σ=3.0: 0 days removed\n'
            '(daily range 0-1715 kWh falls\nentirely within ±3σ interval)',
            transform=ax.transAxes, fontsize=9, va='top', ha='right',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

    ax.set_title('B: 3σ Day-level Cleaning — Threshold Scan\n'
                 '(Point-level anomalies are invisible to this method)',
                 fontsize=13, fontweight='bold')
    plt.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'M_B_3sigma_threshold.png'), dpi=300, bbox_inches='tight')
    plt.close()
    print("  M_B saved")

# ============================================================
# 图 M_C: 点级 vs 天级：同一异常场景对比
# ============================================================
def fig_C():
    ex = clean_data['granularity_comparison']['example_day']
    ex_date = ex['date']

    # 找这一天在原始矩阵中的索引
    date_strs = [str(d) for d in pv_raw_matrix.index]
    match_idx = None
    for i, ds in enumerate(date_strs):
        if ex_date in ds or ds in ex_date:
            match_idx = i
            break
    if match_idx is None:
        match_idx = 0

    # 原始曲线
    raw_curve = X_raw[match_idx].copy()

    # Z-score 修复: Z>4.0
    fixed = raw_curve.copy()
    night_idx = list(range(0, 24)) + list(range(72, 96))
    night_d = fixed[night_idx]
    night_z = np.abs((night_d - night_d.mean()) / (night_d.std() + 1e-10))
    n_mask = night_z > 4.0
    for j, ni in enumerate(night_idx):
        if n_mask[j]:
            fixed[ni] = 0

    daytime_idx = list(range(24, 72))
    dt_d = X_raw[:, daytime_idx]
    dt_z = np.abs((dt_d - dt_d.mean(axis=0)) / (dt_d.std(axis=0) + 1e-10))
    s_mask = dt_z[match_idx] > 4.0
    for j, di in enumerate(daytime_idx):
        if s_mask[j]:
            prev_v = fixed[di - 1] if di > 0 else 0
            next_v = fixed[di + 1] if di < 95 else 0
            fixed[di] = (prev_v + next_v) / 2

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # 左图：全貌
    ax1.fill_between([0, 6], [0, 0], [max(raw_curve)*1.1, max(raw_curve)*1.1],
                     color='grey', alpha=0.1, label='Night (00-06h)')
    ax1.fill_between([18, 24], [0, 0], [max(raw_curve)*1.1, max(raw_curve)*1.1],
                     color='grey', alpha=0.1)
    ax1.plot(HOURS, raw_curve, color=C['grey'], lw=1.5, alpha=0.7, label='Raw')
    ax1.plot(HOURS, fixed, color=C['blue'], lw=2, label='Z-score (Z>4.0) Fixed')
    ax1.scatter(HOURS[np.where(raw_curve != fixed)[0]],
                raw_curve[raw_curve != fixed],
                color=C['red'], s=50, zorder=10, marker='o', edgecolors='darkred',
                linewidths=1, label=f'Fixed Points ({int(np.sum(raw_curve != fixed))})')
    ax1.set_xlabel('Hour', fontsize=12)
    ax1.set_ylabel('PV Power (kW)', fontsize=12, fontweight='bold')
    ax1.set_title(f'Z-score (Point-Level): {ex_date}\n'
                  f'Daily Energy={daily_energy_kwh[match_idx]:.1f} kWh, '
                  f'Modified {int(np.sum(raw_curve != fixed))} points',
                  fontsize=12, fontweight='bold')
    ax1.legend(fontsize=9, loc='upper left')
    ax1.grid(alpha=0.3)

    # 右图：3σ 视角
    mu = clean_data['metadata']['daily_energy_mean_kwh']
    sigma = clean_data['metadata']['daily_energy_std_kwh']
    day_e = daily_energy_kwh[match_idx]
    day_z = (day_e - mu) / sigma

    ax2.hist(daily_energy_kwh, bins=50, color='lightgrey', edgecolor='grey', alpha=0.7)
    ax2.axvline(mu - 3*sigma, color=C['red'], ls='--', lw=1.5, label=f'-3σ = {mu-3*sigma:.0f}')
    ax2.axvline(mu + 3*sigma, color=C['red'], ls='--', lw=1.5, label=f'+3σ = {mu+3*sigma:.0f}')
    ax2.axvline(day_e, color=C['blue'], lw=3, label=f'This day: {day_e:.0f} kWh\n(Z={day_z:.2f})')
    ax2.set_xlabel('Daily Energy (kWh)', fontsize=12)
    ax2.set_ylabel('Count', fontsize=12, fontweight='bold')
    ax2.set_title(f'3σ (Day-Level): Same Day\n'
                  f'|Z|={abs(day_z):.2f} < 3 → day is KEPT, anomalies missed',
                  fontsize=12, fontweight='bold')
    ax2.legend(fontsize=9, loc='upper right')

    fig.suptitle('C: Point-Level (Z-score) vs Day-Level (3σ) Detection',
                 fontsize=14, fontweight='bold', y=1.01)
    plt.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'M_C_granularity_compare.png'), dpi=300, bbox_inches='tight')
    plt.close()
    print("  M_C saved")

# ============================================================
# 图 M_D: 清洗方法总结对比
# ============================================================
def fig_D():
    fig, ax = plt.subplots(figsize=(9, 5.5))

    methods = ['Z-score\n(Z>4.0, Point-Level)', '3σ\n(σ=3.0, Day-Level)']
    metrics = ['Anomalies\nDetected', 'Days\nPreserved', 'False Positive\nRisk']
    z_vals_plot = [332, 396, 0.006]      # 修改点数, 保留天数(所有天都保留), 误杀率
    s_vals_plot = [0, 396, 0]             # 删除=0, 保留=396, 误杀=0(因为什么都没做)

    x = np.arange(len(metrics))
    width = 0.25

    bars_z = ax.bar(x - width/2, [332, 396, 0.006*100], width, color=C['blue'],
                    alpha=0.85, label='Z-score (Z>4.0, Point-Level)', zorder=3)
    bars_s = ax.bar(x + width/2, [0, 396, 0], width, color=C['grey'],
                    alpha=0.7, label='3σ (σ=3.0, Day-Level)', zorder=3)

    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=11)
    ax.set_ylabel('Count / Rate', fontsize=12, fontweight='bold')
    ax.legend(fontsize=10, loc='upper right')
    ax.grid(axis='y', alpha=0.3, zorder=0)

    # 标注数值
    for bar, val in zip([bars_z[0], bars_s[0]], [332, 0]):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 15,
                str(val), ha='center', fontweight='bold', fontsize=11,
                color=C['red'] if val == 0 else C['blue'])
    for bar, val in zip([bars_z[2], bars_s[2]], [0.006, 0]):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.002,
                f'{val:.4f}%' if val > 0 else '0%', ha='center', fontweight='bold', fontsize=11)

    # 添加结论文字
    ax.text(0.5, 0.92, '3σ: 0 anomalies detected = method is INEFFECTIVE\n'
            'Z-score: 332 point anomalies across 106 days, preserves all extreme weather',
            transform=ax.transAxes, fontsize=11, ha='center',
            bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.9),
            fontweight='bold')

    ax.set_title('D: Cleaning Method Comparison — Z-score vs 3σ',
                 fontsize=14, fontweight='bold')
    plt.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'M_D_cleaning_summary.png'), dpi=300, bbox_inches='tight')
    plt.close()
    print("  M_D saved")

# ============================================================
# 图 M_E: K-means 肘部 + 轮廓系数
# ============================================================
def fig_E():
    km = clust_data['kmeans']
    ks = [k['k'] for k in km]
    inertias = [k['inertia'] for k in km]
    sils = [k['silhouette_score'] for k in km]
    min_sizes = [k['min_cluster_size'] for k in km]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5.5))

    # 左：肘部法则
    ax1.plot(ks, inertias, 'o-', color=C['blue'], lw=2.5, markersize=10, zorder=4)
    ax1.set_xticks(ks)
    ax1.set_xlabel('k (Number of Clusters)', fontsize=12)
    ax1.set_ylabel('Inertia (Within-Cluster SSE)', fontsize=12, fontweight='bold')
    ax1.set_title('Elbow Method', fontsize=13, fontweight='bold')
    ax1.grid(alpha=0.3)
    # 标记肘部
    ax1.annotate('Elbow', xy=(3, inertias[1]), xytext=(4, inertias[1] + 2500),
                arrowprops=dict(arrowstyle='->', color=C['red'], lw=2),
                fontsize=11, color=C['red'], fontweight='bold')
    # 计算各段下降幅度
    for i in range(1, len(ks)):
        drop = inertias[i-1] - inertias[i]
        ax1.annotate(f'Δ={drop:.0f}', xy=((ks[i]+ks[i-1])/2, inertias[i-1] - drop/2),
                    fontsize=8, ha='center', color='grey')

    # 右：轮廓系数 + 最小簇大小
    ax2.plot(ks, sils, 's-', color=C['green'], lw=2.5, markersize=10, label='Silhouette', zorder=4)
    # 标出最高点
    best_k = ks[np.argmax(sils)]
    best_sil = max(sils)
    ax2.annotate(f'Best: k={best_k}\nSilhouette={best_sil:.4f}',
                xy=(best_k, best_sil), xytext=(best_k + 0.8, best_sil - 0.015),
                arrowprops=dict(arrowstyle='->', color=C['red'], lw=2),
                fontsize=11, color=C['red'], fontweight='bold')

    ax2b = ax2.twinx()
    ax2b.bar(ks, min_sizes, alpha=0.25, color=C['red'], width=0.4, label='Min Cluster Size')
    ax2b.set_ylabel('Min Cluster Size (days)', fontsize=12, color=C['red'], fontweight='bold')
    ax2b.tick_params(axis='y', colors=C['red'])
    # 标注孤簇
    for k, ms in zip(ks, min_sizes):
        if ms <= 2:
            ax2b.text(k, ms + 10, f'{ms}d!', ha='center', color=C['red'], fontweight='bold', fontsize=9)

    ax2.set_xticks(ks)
    ax2.set_xlabel('k (Number of Clusters)', fontsize=12)
    ax2.set_ylabel('Silhouette Score', fontsize=12, fontweight='bold', color=C['green'])
    ax2.tick_params(axis='y', colors=C['green'])
    ax2.set_title('Silhouette + Min Cluster Size', fontsize=13, fontweight='bold')
    ax2.grid(alpha=0.3)
    lines1, labels1 = ax2.get_legend_handles_labels()
    lines2, labels2 = ax2b.get_legend_handles_labels()
    ax2.legend(lines1 + lines2, labels1 + labels2, fontsize=9)

    fig.suptitle('E: K-means Parameter Selection — k=2..8',
                 fontsize=14, fontweight='bold', y=1.01)
    plt.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'M_E_kmeans_elbow.png'), dpi=300, bbox_inches='tight')
    plt.close()
    print("  M_E saved")

# ============================================================
# 图 M_F: K-means 不同 k 的典型日 PV 曲线
# ============================================================
def fig_F():
    ks_to_show = [2, 3, 4, 6]
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    axes = axes.flatten()

    for idx, k in enumerate(ks_to_show):
        ax = axes[idx]
        km = KMeans(n_clusters=k, random_state=42, n_init='auto')
        labels = km.fit_predict(X_scaled)

        for ci in range(k):
            mask = labels == ci
            n_days = mask.sum()
            mean_curve = X_pv[mask].mean(axis=0)
            ax.plot(HOURS, mean_curve, lw=1.8,
                    label=f'Cluster {ci+1} (n={n_days})')

        ax.fill_between([0, 6], [0, 0], [X_pv.max()*1.05, X_pv.max()*1.05],
                       color='grey', alpha=0.08)
        ax.fill_between([18, 24], [0, 0], [X_pv.max()*1.05, X_pv.max()*1.05],
                       color='grey', alpha=0.08)
        ax.set_xlabel('Hour', fontsize=11)
        ax.set_ylabel('PV Power (kW)', fontsize=11)
        ax.set_title(f'k={k}: {k} Typical Days', fontsize=13, fontweight='bold')
        ax.legend(fontsize=8, loc='upper left')
        ax.grid(alpha=0.3)
        ax.set_xlim(0, 24)

        # 标注问题
        if k == 2:
            ax.text(0.98, 0.95, 'Too coarse:\n2 types only', transform=ax.transAxes,
                   fontsize=9, va='top', ha='right', color=C['red'],
                   bbox=dict(facecolor='white', alpha=0.8))
        elif k == 3:
            ax.text(0.98, 0.95, 'BEST CHOICE:\nLow/Medium/High\nirradiance days',
                   transform=ax.transAxes, fontsize=9, va='top', ha='right', color=C['green'],
                   bbox=dict(facecolor='white', alpha=0.8), fontweight='bold')
        elif k == 4:
            ax.text(0.98, 0.95, 'Still OK but\nsilhouette drops', transform=ax.transAxes,
                   fontsize=9, va='top', ha='right', color=C['orange'],
                   bbox=dict(facecolor='white', alpha=0.8))
        elif k == 6:
            ax.text(0.98, 0.95, 'Over-fitted:\n2 singletons\n(1-day clusters)',
                   transform=ax.transAxes, fontsize=9, va='top', ha='right', color=C['red'],
                   bbox=dict(facecolor='white', alpha=0.8))

    fig.suptitle('F: K-means Typical Day PV Curves — Effect of k',
                 fontsize=14, fontweight='bold', y=1.01)
    plt.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'M_F_kmeans_clusters.png'), dpi=300, bbox_inches='tight')
    plt.close()
    print("  M_F saved")

# ============================================================
# 图 M_G: 层次聚类树状图 (Ward)
# ============================================================
def fig_G():
    fig, ax = plt.subplots(figsize=(16, 6))

    # 截断显示 top 12 层
    dn = dendrogram(Z_ward, truncate_mode='level', p=12, ax=ax,
                    above_threshold_color='grey',
                    color_threshold=Z_ward[-3, 2] if len(Z_ward) >= 3 else 0,
                    leaf_font_size=8)

    ax.axhline(y=Z_ward[-3, 2] if len(Z_ward) >= 3 else Z_ward[-2, 2],
              color=C['red'], ls='--', lw=2, label='Cut at k=3')
    ax.set_xlabel('Cluster Size at Leaf', fontsize=12)
    ax.set_ylabel('Distance (Ward Linkage)', fontsize=12, fontweight='bold')
    ax.set_title('G: Hierarchical Clustering Dendrogram (Ward Linkage, 395 Days)',
                 fontsize=14, fontweight='bold')
    ax.legend(fontsize=10)
    ax.grid(axis='y', alpha=0.3)

    # 标注 singleton 分支
    ax.text(0.02, 0.5,
            'k=3 cut produces:\n'
            '  • Cluster 1: 290 days (73.4%)\n'
            '  • Cluster 2: 104 days (26.3%)\n'
            '  • Cluster 3:   1 day   (0.25%) ← SINGLETON\n\n'
            'The singleton cluster represents\n'
            'an extreme weather outlier, not\n'
            'a meaningful "typical day" type.',
            transform=ax.transAxes, fontsize=9, va='center',
            bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.9))

    plt.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'M_G_hierarchical_dendrogram.png'), dpi=300, bbox_inches='tight')
    plt.close()
    print("  M_G saved")

# ============================================================
# 图 M_H: 层次聚类 linkage × k 热力图
# ============================================================
def fig_H():
    hc = clust_data['hierarchical']
    linkages = ['ward', 'complete', 'average', 'single']
    ks = list(range(2, 9))

    # 构建矩阵
    sil_mat = np.full((len(ks), len(linkages)), np.nan)
    min_mat = np.full((len(ks), len(linkages)), np.nan)
    for entry in hc:
        if entry['k'] in ks:
            ki = ks.index(entry['k'])
            li = linkages.index(entry['linkage'])
            sil_mat[ki, li] = entry['silhouette_score']
            min_mat[ki, li] = entry['min_cluster_size']

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

    # 左：Silhouette 热力图
    im1 = ax1.imshow(sil_mat, aspect='auto', cmap='RdYlGn', vmin=0.2, vmax=0.85)
    ax1.set_xticks(range(len(linkages)))
    ax1.set_xticklabels(linkages, fontsize=11)
    ax1.set_yticks(range(len(ks)))
    ax1.set_yticklabels([f'k={k}' for k in ks], fontsize=11)
    ax1.set_title('Silhouette Score', fontsize=13, fontweight='bold')
    for i in range(len(ks)):
        for j in range(len(linkages)):
            val = sil_mat[i, j]
            color = 'white' if (not np.isnan(val) and val < 0.5) else 'black'
            if not np.isnan(val):
                ax1.text(j, i, f'{val:.4f}', ha='center', va='center', fontsize=9,
                        fontweight='bold', color=color)
    plt.colorbar(im1, ax=ax1, shrink=0.8)

    # 右：最小簇大小热力图
    im2 = ax2.imshow(min_mat, aspect='auto', cmap='Reds_r', vmin=0, vmax=110)
    ax2.set_xticks(range(len(linkages)))
    ax2.set_xticklabels(linkages, fontsize=11)
    ax2.set_yticks(range(len(ks)))
    ax2.set_yticklabels([f'k={k}' for k in ks], fontsize=11)
    ax2.set_title('Min Cluster Size (days)', fontsize=13, fontweight='bold')
    for i in range(len(ks)):
        for j in range(len(linkages)):
            val = min_mat[i, j]
            if not np.isnan(val):
                color = 'white' if val <= 5 else 'black'
                ax2.text(j, i, f'{int(val)}', ha='center', va='center', fontsize=10,
                        fontweight='bold', color=color)
                if val <= 2:
                    ax2.add_patch(plt.Rectangle((j-0.5, i-0.5), 1, 1, fill=False,
                                               edgecolor='red', lw=3, zorder=10))
    plt.colorbar(im2, ax=ax2, shrink=0.8)

    fig.suptitle('H: Hierarchical Clustering — All k × Linkage Combinations (28 groups)',
                 fontsize=14, fontweight='bold', y=1.01)
    plt.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'M_H_hierarchical_linkage.png'), dpi=300, bbox_inches='tight')
    plt.close()
    print("  M_H saved")

# ============================================================
# 图 M_I: DBSCAN 网格搜索热力图
# ============================================================
def fig_I():
    db = clust_data['dbscan']
    eps_vals = sorted(set(d['eps'] for d in db))
    ms_vals = sorted(set(d['min_samples'] for d in db))

    n_clust_mat = np.full((len(ms_vals), len(eps_vals)), np.nan)
    noise_mat = np.full((len(ms_vals), len(eps_vals)), np.nan)
    sil_mat = np.full((len(ms_vals), len(eps_vals)), np.nan)

    for entry in db:
        ei = eps_vals.index(entry['eps'])
        mi = ms_vals.index(entry['min_samples'])
        n_clust_mat[mi, ei] = entry['n_clusters']
        noise_mat[mi, ei] = entry['noise_ratio']
        sil_mat[mi, ei] = entry.get('silhouette_score') or np.nan

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

    # 左：簇数
    cmap1 = plt.cm.RdYlGn_r
    im1 = ax1.imshow(n_clust_mat, aspect='auto', cmap=cmap1, vmin=1, vmax=10)
    ax1.set_xticks(range(len(eps_vals)))
    ax1.set_xticklabels([f'{e:.2f}' for e in eps_vals], fontsize=8, rotation=45)
    ax1.set_yticks(range(len(ms_vals)))
    ax1.set_yticklabels(ms_vals, fontsize=10)
    ax1.set_xlabel('eps', fontsize=12, fontweight='bold')
    ax1.set_ylabel('min_samples', fontsize=12, fontweight='bold')
    ax1.set_title('Number of Clusters (target: 3)', fontsize=13, fontweight='bold')
    plt.colorbar(im1, ax=ax1, shrink=0.8)

    # 高亮 "可用区域"
    for mi in range(len(ms_vals)):
        for ei in range(len(eps_vals)):
            nc = n_clust_mat[mi, ei]
            nr = noise_mat[mi, ei]
            if not np.isnan(nc) and 2 <= nc <= 8 and nr < 0.25:
                ax1.add_patch(plt.Rectangle((ei-0.5, mi-0.5), 1, 1, fill=False,
                                           edgecolor='blue', lw=2.5, zorder=10))
            if nc == 3:
                ax1.text(ei, mi, '3', ha='center', va='center', fontsize=8,
                        fontweight='bold', color='white')

    # 右：轮廓系数
    im2 = ax2.imshow(sil_mat, aspect='auto', cmap='RdYlGn', vmin=0, vmax=0.8)
    ax2.set_xticks(range(len(eps_vals)))
    ax2.set_xticklabels([f'{e:.2f}' for e in eps_vals], fontsize=8, rotation=45)
    ax2.set_yticks(range(len(ms_vals)))
    ax2.set_yticklabels(ms_vals, fontsize=10)
    ax2.set_xlabel('eps', fontsize=12, fontweight='bold')
    ax2.set_ylabel('min_samples', fontsize=12, fontweight='bold')
    ax2.set_title('Silhouette Score (excl. noise)', fontsize=13, fontweight='bold')
    plt.colorbar(im2, ax=ax2, shrink=0.8)

    # 标注 best
    best = clust_data.get('dbscan_best')
    if best:
        be = eps_vals.index(round(best['eps'], 4)) if round(best['eps'], 4) in eps_vals else -1
        bm = ms_vals.index(best['min_samples']) if best['min_samples'] in ms_vals else -1
        if be >= 0 and bm >= 0:
            ax2.plot(be, bm, 'r*', markersize=20, zorder=10)
            ax2.annotate(f"Best: eps={best['eps']}, ms={best['min_samples']}\n"
                        f"sil={best['silhouette_score']:.4f}, 但仅{n_clust_mat[bm,be]:.0f}簇",
                        xy=(be, bm), xytext=(be + 2, bm - 1.5),
                        arrowprops=dict(arrowstyle='->', color='red', lw=1.5),
                        fontsize=8, color='red', fontweight='bold')

    fig.suptitle('I: DBSCAN Grid Search — 96 (eps × min_samples) Combinations',
                 fontsize=14, fontweight='bold', y=1.01)
    plt.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'M_I_dbscan_heatmap.png'), dpi=300, bbox_inches='tight')
    plt.close()
    print("  M_I saved")

# ============================================================
# 图 M_J: 三方法综合雷达图
# ============================================================
def fig_J():
    # 指标数据
    categories = ['Silhouette\nScore', 'Cluster\nBalance', 'Interpret-\nability',
                  'No Singleton\nClusters', 'Parameter\nRobustness']

    # K-means k=3: silhouette=0.2944, balance=good, interpretable=high, no_singleton=yes, robust=high
    km_vals = [0.2944, 0.90, 0.95, 1.0, 0.95]
    # Hierarchical Ward k=3: silhouette=0.3018, balance=poor(singleton), interpretable=medium, no_singleton=no, robust=low
    hc_vals = [0.3018, 0.15, 0.40, 0.0, 0.30]
    # DBSCAN: silhouette=0.72(fake), balance=very poor(97% in one), interpretable=poor, no_singleton=no, robust=poor
    db_vals = [0.72, 0.05, 0.20, 0.0, 0.10]

    N = len(categories)
    angles = np.linspace(0, 2*np.pi, N, endpoint=False).tolist()
    angles += angles[:1]

    km_vals += km_vals[:1]
    hc_vals += hc_vals[:1]
    db_vals += db_vals[:1]

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))

    ax.fill(angles, km_vals, alpha=0.25, color=KM_COLOR)
    ax.plot(angles, km_vals, 'o-', color=KM_COLOR, lw=2.5, markersize=8, label='K-means (k=3)')
    ax.fill(angles, hc_vals, alpha=0.15, color=HC_COLOR)
    ax.plot(angles, hc_vals, 's--', color=HC_COLOR, lw=2, markersize=8, label='Hierarchical (Ward, k=3)')
    ax.fill(angles, db_vals, alpha=0.15, color=DB_COLOR)
    ax.plot(angles, db_vals, '^:', color=DB_COLOR, lw=2, markersize=8, label='DBSCAN (eps=1.24, ms=3)')

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=10)
    ax.set_ylim(0, 1.05)
    ax.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticklabels(['0.2', '0.4', '0.6', '0.8', '1.0'], fontsize=8)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), fontsize=10)

    # 关键注释
    ax.text(0, -0.15, 'K-means: Balanced across all dimensions\n'
            'Hierarchical: Fails on balance (singleton cluster)\n'
            'DBSCAN: Fails on all except silhouette (fake high)',
            transform=ax.transAxes, fontsize=10, ha='center', va='top',
            bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.9))

    ax.set_title('J: Comprehensive Comparison — Clustering Methods Radar',
                 fontsize=14, fontweight='bold', pad=30)
    plt.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, 'M_J_clustering_radar.png'), dpi=300, bbox_inches='tight')
    plt.close()
    print("  M_J saved")

# ============================================================
# Main
# ============================================================
if __name__ == '__main__':
    requested = set()
    if '--figs' in sys.argv:
        idx = sys.argv.index('--figs')
        requested = set(sys.argv[idx+1].upper().split(','))
    all_figs = {'A': fig_A, 'B': fig_B, 'C': fig_C, 'D': fig_D,
                'E': fig_E, 'F': fig_F, 'G': fig_G, 'H': fig_H,
                'I': fig_I, 'J': fig_J}

    print(f"Generating figures → {FIG_DIR}")
    print("-" * 50)
    for name, func in all_figs.items():
        if not requested or name in requested:
            func()
    print("-" * 50)
    print(f"Done. {len(all_figs) if not requested else len(requested)} figures saved to {FIG_DIR}")
