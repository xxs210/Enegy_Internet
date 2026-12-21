"""层次聚类 28 组扫描结果全貌图"""
import numpy as np
import json, warnings
warnings.filterwarnings("ignore")
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# ── 加载 ──
with open(r'D:\能源互联网综合实验\中期改进\04_运行日志\clustering_sweep.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
hc = data['hierarchical']

linkages = ['ward', 'complete', 'average', 'single']
ks = list(range(2, 9))
n_k = len(ks)
n_link = len(linkages)

# 构建矩阵
sil_mat = np.full((n_k, n_link), np.nan)
min_mat = np.full((n_k, n_link), np.nan)
has_singleton_mat = np.zeros((n_k, n_link), dtype=bool)
size_data = {}  # (k, linkage) -> cluster_sizes

for entry in hc:
    ki = ks.index(entry['k'])
    li = linkages.index(entry['linkage'])
    sil_mat[ki, li] = entry['silhouette_score']
    min_mat[ki, li] = entry['min_cluster_size']
    has_singleton_mat[ki, li] = entry.get('has_singleton', entry['min_cluster_size'] <= 2)
    size_data[(entry['k'], entry['linkage'])] = entry['cluster_sizes']

# ── 画图 ──
fig = plt.figure(figsize=(22, 13))
gs = fig.add_gridspec(2, 2, height_ratios=[0.7, 1], hspace=0.45, wspace=0.35)

# ============================================================
# 左上：Silhouette 热力图
# ============================================================
ax1 = fig.add_subplot(gs[0, 0])
im1 = ax1.imshow(sil_mat, aspect='auto', cmap='RdYlGn', vmin=0.2, vmax=0.85)
for i in range(n_k):
    for j in range(n_link):
        val = sil_mat[i, j]
        if not np.isnan(val):
            c = 'white' if val < 0.5 else 'black'
            ax1.text(j, i, f'{val:.4f}', ha='center', va='center', fontsize=11, fontweight='bold', color=c)
            # 红框标孤簇
            if has_singleton_mat[i, j]:
                ax1.add_patch(plt.Rectangle((j-0.5, i-0.5), 1, 1, fill=False,
                                           edgecolor='#B2182B', lw=3.5, zorder=10))

ax1.set_xticks(range(n_link))
ax1.set_xticklabels(['Ward', 'Complete', 'Average', 'Single'], fontsize=12)
ax1.set_yticks(range(n_k))
ax1.set_yticklabels([f'k={k}' for k in ks], fontsize=12)
ax1.set_title('Silhouette Score\n(Red box = has singleton ≤2 days)', fontsize=13, fontweight='bold', loc='left')
cbar = plt.colorbar(im1, ax=ax1, shrink=0.85)
cbar.set_label('Silhouette', fontsize=11)

# 添加解释注释
ax1.annotate('0.82 is FAKE HIGH:\n[1, 394] structure\nsingle point inflates score',
            xy=(1, 0), xytext=(2.5, -0.8),
            arrowprops=dict(arrowstyle='->', color='#B2182B', lw=1.5),
            fontsize=8, color='#B2182B', fontweight='bold',
            bbox=dict(facecolor='white', alpha=0.85, edgecolor='#B2182B'))

# ============================================================
# 右上：最小簇大小热力图
# ============================================================
ax2 = fig.add_subplot(gs[0, 1])
im2 = ax2.imshow(min_mat, aspect='auto', cmap='Reds_r', vmin=0, vmax=110)
for i in range(n_k):
    for j in range(n_link):
        val = min_mat[i, j]
        if not np.isnan(val):
            c = 'white' if val <= 5 else 'black'
            ax2.text(j, i, f'{int(val)}', ha='center', va='center', fontsize=13, fontweight='bold', color=c)
            if val <= 2:
                ax2.add_patch(plt.Rectangle((j-0.5, i-0.5), 1, 1, fill=False,
                                           edgecolor='#B2182B', lw=3.5, zorder=10))

ax2.set_xticks(range(n_link))
ax2.set_xticklabels(['Ward', 'Complete', 'Average', 'Single'], fontsize=12)
ax2.set_yticks(range(n_k))
ax2.set_yticklabels([f'k={k}' for k in ks], fontsize=12)
ax2.set_title('Min Cluster Size (days)\n(Red box = ≤2 = singleton)', fontsize=13, fontweight='bold', loc='left')
cbar2 = plt.colorbar(im2, ax=ax2, shrink=0.85)
cbar2.set_label('Days', fontsize=11)

# ============================================================
# 左下：Ward 簇构成演化
# ============================================================
ax3 = fig.add_subplot(gs[1, 0])
import matplotlib.cm as cm
colors_ward = cm.YlOrRd(np.linspace(0.25, 0.85, 8))
for idx, k in enumerate(ks):
    sizes = size_data[(k, 'ward')]
    # 从小到大排列
    sz_sorted = sorted(sizes)
    left = 0
    for sz in sz_sorted:
        pct = sz / 395 * 100
        color_idx = sz_sorted.index(sz)
        ax3.barh(idx, sz, left=left, height=0.6, color=colors_ward[color_idx % len(colors_ward)],
                edgecolor='white', linewidth=1)
        if sz <= 2:
            ax3.text(left + sz/2, idx, f'{sz}d', ha='center', va='center', fontsize=8,
                    fontweight='bold', color='#B2182B')
        elif pct > 10:
            ax3.text(left + sz/2, idx, f'{sz}d', ha='center', va='center', fontsize=8,
                    color='white' if pct > 20 else 'black')
        left += sz
    # 标注总天数
    ax3.text(left + 5, idx, f'={sum(sizes)}d', va='center', fontsize=8, color='grey')

ax3.set_yticks(range(n_k))
ax3.set_yticklabels([f'k={k}' for k in ks], fontsize=12)
ax3.set_xlabel('Number of Days', fontsize=12, fontweight='bold')
ax3.set_title('Ward Linkage: Cluster Composition vs k\n(Red label = singleton ≤2 days)',
             fontsize=13, fontweight='bold', loc='left')
ax3.set_xlim(0, 420)
ax3.grid(axis='x', alpha=0.2, zorder=0)

# 添加状态标记
for idx, k in enumerate(ks):
    sz = sorted(size_data[(k, 'ward')])
    if sz[0] <= 2:
        ax3.text(405, idx, 'HAS SINGLETON', va='center', fontsize=8, color='#B2182B', fontweight='bold')
    else:
        ax3.text(405, idx, 'OK', va='center', fontsize=8, color='#27AE60', fontweight='bold')

# ============================================================
# 右下：四种 linkage @ k=3 对比
# ============================================================
ax4 = fig.add_subplot(gs[1, 1])
link_colors_k3 = ['#2166AC', '#E67E22', '#27AE60', '#B2182B']
for j, link in enumerate(linkages):
    sizes = sorted(size_data[(3, link)])
    left = 0
    y_offset = j * 0.7
    for sz in sizes:
        ax4.barh(y_offset, sz, left=left, height=0.5, color=link_colors_k3[j],
                alpha=0.85, edgecolor='white', linewidth=1.5)
        if sz <= 2:
            ax4.text(left + sz/2, y_offset, f'{sz}d\nSINGLETON', ha='center', va='center',
                    fontsize=8, fontweight='bold', color='white')
        elif sz > 50:
            ax4.text(left + sz/2, y_offset, f'{sz}d ({sz/395*100:.0f}%)', ha='center', va='center',
                    fontsize=9, color='white', fontweight='bold')
        left += sz
    ax4.text(left + 5, y_offset, link.upper(), va='center', fontsize=11, fontweight='bold',
            color=link_colors_k3[j])

# K-means 对比线
ax4.axhline(y=4.2, color='#2C3E50', ls='--', lw=1.5)
ax4.text(200, 4.35, 'For reference: K-means k=3 → [110, 111, 174]  (all clusters ≥110 days)',
        fontsize=10, color='#2C3E50', fontweight='bold', ha='center')

ax4.set_ylim(-0.5, 4.8)
ax4.set_xlim(0, 420)
ax4.set_yticks([])
ax4.set_xlabel('Number of Days', fontsize=12, fontweight='bold')
ax4.set_title('All Four Linkages at k=3\n(Compare to K-means balanced [110, 111, 174])',
             fontsize=13, fontweight='bold', loc='left')
ax4.grid(axis='x', alpha=0.2, zorder=0)

# 框出 Ward
ax4.add_patch(plt.Rectangle((-1, -0.35), 410, 0.65, fill=False,
                           edgecolor='#2166AC', lw=3, zorder=10, ls='-'))
ax4.text(410, -0.1, '← Only candidate,\n   but still has singleton',
        fontsize=8, color='#2166AC', fontweight='bold', va='center')

# ── 总标题 ──
fig.suptitle('Hierarchical Clustering: Complete 28-Group Parameter Scan\n'
            f'395 days × 96 points, StandardScaler, 7 k-values × 4 linkage methods',
            fontsize=15, fontweight='bold', y=1.01)

# 底部总结文字
fig.text(0.5, 0.01,
        'Conclusion: Ward k=2 is the only combination without singletons. '
        'All other 27 combinations (k≥3 for Ward, all k for Complete/Average/Single) produce singletons. '
        'K-means k=3 uniquely achieves balanced clustering [110, 111, 174].',
        ha='center', fontsize=10, color='#2C3E50', fontweight='bold',
        transform=fig.transFigure)

plt.savefig(r'D:\能源互联网综合实验\中期改进\figures\M_N_hierarchical_28groups.png',
            dpi=300, bbox_inches='tight')
plt.close()
print("Done: M_N_hierarchical_28groups.png")
