"""只画下面两图：Ward 簇构成演化 + k=3 四种 linkage 对比（修复间距）"""
import numpy as np
import json, warnings
warnings.filterwarnings("ignore")
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

with open(r'D:\能源互联网综合实验\中期改进\04_运行日志\clustering_sweep.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
hc = data['hierarchical']

linkages = ['ward', 'complete', 'average', 'single']
ks = list(range(2, 9))

size_data = {}
for entry in hc:
    size_data[(entry['k'], entry['linkage'])] = entry['cluster_sizes']

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 11))
fig.subplots_adjust(hspace=0.45)

# ============================================================
# 上图：Ward 簇构成演化（水平堆叠柱状）
# ============================================================
colors_w = plt.cm.Blues(np.linspace(0.35, 0.9, 10))

for idx, k in enumerate(ks):
    sizes = sorted(size_data[(k, 'ward')])
    left = 0
    for si, sz in enumerate(sizes):
        ax1.barh(idx, sz, left=left, height=0.55,
                color=colors_w[min(si, 9)], edgecolor='white', linewidth=1.5)
        pct = sz / 395 * 100
        if sz <= 2:
            ax1.text(left + sz/2, idx, f'{sz}d', ha='center', va='center',
                    fontsize=9, fontweight='bold', color='#B2182B')
        elif pct > 12:
            ax1.text(left + sz/2, idx, f'{sz}d\n({pct:.0f}%)', ha='center', va='center',
                    fontsize=8.5, color='white', fontweight='bold')
        left += sz

    # 右侧状态标记
    has_singleton = sizes[0] <= 2
    if has_singleton:
        ax1.text(412, idx, 'SINGLETON', va='center', fontsize=8.5,
                color='#B2182B', fontweight='bold')
    else:
        ax1.text(412, idx, 'OK', va='center', fontsize=8.5,
                color='#27AE60', fontweight='bold')

# 最右侧统一标总数（图外）
ax1.text(485, len(ks) / 2 - 0.5, 'Σ=395\ndays', ha='center', va='center',
        fontsize=11, color='grey', fontweight='bold')

ax1.set_yticks(range(len(ks)))
ax1.set_yticklabels([f'k={k}' for k in ks], fontsize=12)
ax1.set_xlim(0, 460)
ax1.set_xlabel('Number of Days (total = 395)', fontsize=12, fontweight='bold')
ax1.set_title('Ward Linkage: Cluster Composition Across k Values', fontsize=14, fontweight='bold')
ax1.grid(axis='x', alpha=0.2, zorder=0)
ax1.invert_yaxis()

# 框住 k=2（唯一 OK）
ax1.add_patch(plt.Rectangle((-1, -0.4), 455, 0.75, fill=False,
                           edgecolor='#27AE60', lw=3, zorder=10))
ax1.text(455, -0.15, 'Only OK', fontsize=9, color='#27AE60', fontweight='bold', va='center')

# ============================================================
# 下图：k=3 四种 linkage 并排
# ============================================================
link_colors = ['#2166AC', '#E67E22', '#27AE60', '#B2182B']
bar_heights = [0.5, 0.5, 0.5, 0.5]
y_centers = [0, 1.2, 2.4, 3.6]  # 更大的间隔

for j, link in enumerate(linkages):
    sizes = sorted(size_data[(3, link)])
    yc = y_centers[j]
    left = 0
    for sz in sizes:
        pct = sz / 395 * 100
        ax2.barh(yc, sz, left=left, height=0.5, color=link_colors[j],
                alpha=0.85, edgecolor='white', linewidth=2)
        if pct > 15:
            ax2.text(left + sz/2, yc, f'{sz}d ({pct:.0f}%)', ha='center', va='center',
                    fontsize=9, color='white', fontweight='bold')
        elif sz <= 2:
            ax2.text(left + sz/2, yc, f'{sz}d', ha='center', va='center',
                    fontsize=9, color='white', fontweight='bold')
        left += sz

    # linkage 标签
    ax2.text(415, yc, link.upper(), va='center', fontsize=12, fontweight='bold',
            color=link_colors[j])

    # 状态
    has_s = size_data[(3, link)].count(1) + size_data[(3, link)].count(2) > 0
    if has_s:
        n_sing = sum(1 for sz in size_data[(3, link)] if sz <= 2)
        ax2.text(470, yc, f'{n_sing} singleton(s)', va='center', fontsize=9,
                color='#B2182B', fontweight='bold')

# K-means 参考
y_ref = 5.0
ax2.axhline(y=y_ref, color='#2C3E50', ls='-', lw=1.5)
ax2.text(200, y_ref + 0.15, 'K-means k=3 reference:  [110, 111, 174]  — all clusters ≥ 110 days',
        fontsize=11, color='#2C3E50', fontweight='bold', ha='center', va='bottom')

# 大括号标注 Ward
ax2.add_patch(plt.Rectangle((-1, y_centers[0] - 0.35), 505, 0.7, fill=False,
                           edgecolor='#2166AC', lw=3, zorder=10))
ax2.text(510, y_centers[0], 'Best\ncandidate', fontsize=9, color='#2166AC',
        fontweight='bold', va='center')

ax2.set_ylim(-1, 5.8)
ax2.set_xlim(0, 530)
ax2.set_yticks([])
ax2.set_xlabel('Number of Days (total = 395)', fontsize=12, fontweight='bold')
ax2.set_title('All Four Linkages at k=3 — Side-by-Side Comparison', fontsize=14, fontweight='bold')
ax2.grid(axis='x', alpha=0.2, zorder=0)


fig.suptitle('Hierarchical Clustering: All 28 Combinations — Bottom-Two-Panel Detail',
            fontsize=15, fontweight='bold', y=1.01)

plt.savefig(r'D:\能源互联网综合实验\中期改进\figures\M_O_hierarchical_bottom2.png',
            dpi=300, bbox_inches='tight')
plt.close()
print("Done: M_O_hierarchical_bottom2.png")
