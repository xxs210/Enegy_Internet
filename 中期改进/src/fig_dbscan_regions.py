"""DBSCAN 三区域对比图：eps太小/中等/太大"""
import numpy as np
import pandas as pd
import json, warnings
warnings.filterwarnings("ignore")
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.cluster import DBSCAN

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# ── 加载数据 ──
df = pd.read_csv(r'D:\能源互联网综合实验\实验结果_v3\06_数据\Cleaned_Data_Zscore.csv')
df['Date'] = pd.to_datetime(df['Date'])
df['Time'] = pd.to_datetime(df['Time']).dt.time
pv = df.pivot(index='Date', columns='Time', values='fact_power').dropna()
X = np.nan_to_num(pv.values)
n_days, n_pts = X.shape
HOURS = np.linspace(0, 23.75, 96)

# PCA 特征（同步扫描脚本）
daily_features = np.zeros((n_days, 8))
daily_features[:, 0] = X.sum(axis=1)
daily_features[:, 1] = X.max(axis=1)
daily_features[:, 2] = X.mean(axis=1)
daily_features[:, 3] = X.std(axis=1)
daily_features[:, 4] = np.argmax(X, axis=1)
morning = X[:, 24:48].sum(axis=1)
afternoon = X[:, 48:72].sum(axis=1)
daily_features[:, 5] = np.divide(morning, afternoon + 1e-10)
daily_features[:, 6] = pd.DataFrame(X).skew(axis=1).values
daily_features[:, 7] = pd.DataFrame(X).kurtosis(axis=1).values

pca = PCA(n_components=2)
X_pca = pca.fit_transform(StandardScaler().fit_transform(daily_features))
v1, v2 = pca.explained_variance_ratio_[:2]

# ── 三个代表性参数组合 ──
cases = [
    # (eps, min_samples, label, region)
    (0.30, 3,  'eps=0.30\nToo Small',   'fragments'),
    (1.24, 3,  'eps=1.24\nMedium (Best)', 'transition'),
    (3.12, 3,  'eps=3.12\nToo Large',    'one_giant'),
]

# ── 画图 ──
fig = plt.figure(figsize=(18, 14))
gs = fig.add_gridspec(2, 3, height_ratios=[1, 1], hspace=0.35, wspace=0.3)

colors_cluster = ['#2166AC', '#E67E22', '#27AE60', '#B2182B', '#8E44AD',
                  '#1ABC9C', '#F39C12', '#7F8C8D', '#2C3E50', '#E74C3C']

for idx, (eps, ms, label, region) in enumerate(cases):
    db = DBSCAN(eps=eps, min_samples=ms)
    labels = db.fit_predict(X_pca)

    n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
    n_noise = int((labels == -1).sum())
    noise_ratio = n_noise / n_days

    sizes = []
    for ci in range(n_clusters):
        sizes.append(int((labels == ci).sum()))
    sizes.sort()

    # ── 左列：PCA 散点图 ──
    ax_scatter = fig.add_subplot(gs[0, idx])

    # 噪声点用灰色
    noise_mask = labels == -1
    ax_scatter.scatter(X_pca[noise_mask, 0], X_pca[noise_mask, 1],
                      c='#CCCCCC', s=8, alpha=0.5, label=f'Noise ({n_noise})', zorder=2)

    for ci in range(n_clusters):
        mask = labels == ci
        n = mask.sum()
        ax_scatter.scatter(X_pca[mask, 0], X_pca[mask, 1],
                          c=colors_cluster[ci % len(colors_cluster)], s=12,
                          alpha=0.8, label=f'C{ci+1} (n={n})', zorder=3,
                          edgecolors='white', linewidths=0.3)

    ax_scatter.set_xlabel(f'PC1 ({v1:.1%})', fontsize=11)
    ax_scatter.set_ylabel(f'PC2 ({v2:.1%})', fontsize=11)
    ax_scatter.set_title(f'{label}\n{n_clusters} clusters, {noise_ratio:.1%} noise',
                        fontsize=11, fontweight='bold')
    ax_scatter.legend(fontsize=6.5, loc='upper right', ncol=2, markerscale=1.2)
    ax_scatter.grid(alpha=0.15)

    # ── 右列对应用：簇大小柱状 + 典型曲线 ──
    # But wait, we have 2 rows × 3 cols. Let me use row 1 for scatter and row 2 for cluster composition.

    # 右列：簇构成
    ax_bar = fig.add_subplot(gs[1, idx])

    if n_clusters > 0:
        bar_labels = [f'C{i+1}' for i in range(n_clusters)]
        if n_noise > 0:
            bar_labels.append('Noise')
            sizes_all = sizes + [n_noise]
            bar_colors = [colors_cluster[i % len(colors_cluster)] for i in range(n_clusters)] + ['#CCCCCC']
        else:
            sizes_all = sizes
            bar_colors = [colors_cluster[i % len(colors_cluster)] for i in range(n_clusters)]

        # 水平柱状图
        y_pos = range(len(bar_labels))
        bars = ax_bar.barh(y_pos, sizes_all, color=bar_colors, edgecolor='white', height=0.6, zorder=3)
        ax_bar.set_yticks(y_pos)
        ax_bar.set_yticklabels(bar_labels, fontsize=9)
        ax_bar.set_xlabel('Number of Days', fontsize=11, fontweight='bold')
        ax_bar.invert_yaxis()

        # 标注百分比
        for i, sz in enumerate(sizes_all):
            pct = sz / n_days * 100
            ax_bar.text(sz + 3, i, f'{sz}d ({pct:.1f}%)', fontsize=8, va='center', fontweight='bold')

        # 高亮主簇
        if sizes_all and max(sizes_all) / n_days > 0.75:
            max_i = sizes_all.index(max(sizes_all))
            ax_bar.patches[max_i].set_edgecolor('red')
            ax_bar.patches[max_i].set_linewidth(2.5)
            ax_bar.text(max(sizes_all) * 0.5, max_i, f'Dominant:\n{max(sizes_all)/n_days:.0%} of days',
                       ha='center', va='center', fontsize=8, color='white', fontweight='bold')

        ax_bar.set_xlim(0, n_days + 30)
        ax_bar.grid(axis='x', alpha=0.3, zorder=0)

    # 区域评定
    if region == 'fragments':
        verdict = 'TOO MANY CLUSTERS\n23 clusters, 38% noise\nUseless for typical-day analysis'
        v_color = '#B2182B'
    elif region == 'transition':
        verdict = 'ONE GIANT CLUSTER\n380 days (96%) in main cluster\nOnly 1 effective type'
        v_color = '#E67E22'
    else:
        verdict = 'ONE GIANT CLUSTER\n391 days (99%) in main cluster\nEssentially no clustering'
        v_color = '#B2182B'

    ax_bar.text(0.98, 0.12, verdict, transform=ax_bar.transAxes, fontsize=9,
               va='bottom', ha='right', color=v_color, fontweight='bold',
               bbox=dict(boxstyle='round', facecolor='white', alpha=0.85, edgecolor=v_color))

fig.suptitle('DBSCAN Parameter Space: Three Representative Regions\n'
            f'{n_days} days, PCA 8d→2d (explained variance: {v1+v2:.1%}), min_samples=3 fixed, eps varied',
            fontsize=14, fontweight='bold', y=1.01)

plt.savefig(r'D:\能源互联网综合实验\中期改进\figures\M_L_dbscan_three_regions.png',
            dpi=300, bbox_inches='tight')
plt.close()
print("Done: M_L_dbscan_three_regions.png")
