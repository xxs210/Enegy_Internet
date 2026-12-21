"""画孤簇稳定性对比图"""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

df = pd.read_csv(r'D:\能源互联网综合实验\实验结果_v3\06_数据\Cleaned_Data_Zscore.csv')
df['Date'] = pd.to_datetime(df['Date'])
df['Time'] = pd.to_datetime(df['Time']).dt.time
pv = df.pivot(index='Date', columns='Time', values='fact_power').dropna()
X = np.nan_to_num(pv.values)
X_s = StandardScaler().fit_transform(X)
dates_all = [str(d).split(' ')[0] for d in pv.index]
HOURS = np.linspace(0, 23.75, 96)

seeds = [0, 10, 42, 99, 123, 256, 512, 999]

# 收集数据
rows_k5 = []
rows_k6 = []
all_singleton_dates_k5 = set()
all_singleton_dates_k6 = set()

for s in seeds:
    for k, rows in [(5, rows_k5), (6, rows_k6)]:
        labels = KMeans(n_clusters=k, random_state=s, n_init='auto').fit_predict(X_s)
        sizes = sorted([(labels == i).sum() for i in range(k)])
        n_singletons = sum(1 for sz in sizes if sz <= 2)
        singleton_dates = []
        singleton_energies = []
        for i in range(k):
            if (labels == i).sum() <= 2:
                for idx in np.where(labels == i)[0]:
                    d = dates_all[idx]
                    e = X[idx].sum() * 0.25
                    singleton_dates.append(d)
                    singleton_energies.append(e)
        rows.append({
            'seed': s, 'n_singletons': n_singletons,
            'sizes': sizes,
            'singleton_dates': singleton_dates,
            'singleton_energies': singleton_energies,
            'labels': labels,
        })
        if k == 5:
            for d in singleton_dates:
                all_singleton_dates_k5.add(d)
        else:
            for d in singleton_dates:
                all_singleton_dates_k6.add(d)

singleton_pool_k5 = sorted(all_singleton_dates_k5)
singleton_pool_k6 = sorted(all_singleton_dates_k6)
all_pool = sorted(set(list(singleton_pool_k5) + list(singleton_pool_k6)))

# ============================================================
fig = plt.figure(figsize=(20, 12))
gs = fig.add_gridspec(2, 2, height_ratios=[1.3, 1], hspace=0.35, wspace=0.3)

# ── 左上：出现矩阵 (k=5 & k=6) ──
ax_mat = fig.add_subplot(gs[0, 0])
matrix_data = np.zeros((len(all_pool), len(seeds) * 2))
for j, s in enumerate(seeds):
    for i, d in enumerate(all_pool):
        # k=5
        r5 = rows_k5[seeds.index(s)]
        if d in r5['singleton_dates']:
            matrix_data[i, j * 2] = 1
        # k=6
        r6 = rows_k6[seeds.index(s)]
        if d in r6['singleton_dates']:
            matrix_data[i, j * 2 + 1] = 2

cmap = matplotlib.colors.ListedColormap(['#F5F5F5', '#2166AC', '#B2182B'])
ax_mat.imshow(matrix_data, aspect='auto', cmap=cmap, vmin=0, vmax=2)

# x轴: seed × k
xtick_labels = []
for s in seeds:
    xtick_labels.extend([f'k=5\ns={s}', f'k=6\ns={s}'])
ax_mat.set_xticks(range(len(seeds) * 2))
ax_mat.set_xticklabels(xtick_labels, fontsize=7, rotation=45, ha='right')
ax_mat.set_yticks(range(len(all_pool)))
ax_mat.set_yticklabels(all_pool, fontsize=9)
ax_mat.set_title('Singleton Date Occurrence Matrix\n(Blue=k5 singleton, Red=k6 singleton, Grey=none)',
                 fontsize=12, fontweight='bold')

# 添加分隔线 (每2列一组 = k5+k6)
for j in range(1, len(seeds)):
    ax_mat.axvline(x=j * 2 - 0.5, color='black', lw=0.8)

# 图例
legend_elements = [
    Patch(facecolor='#2166AC', label='k=5 singleton'),
    Patch(facecolor='#B2182B', label='k=6 singleton'),
    Patch(facecolor='#F5F5F5', label='Not a singleton'),
]
ax_mat.legend(handles=legend_elements, loc='upper right', fontsize=8, ncol=3,
             bbox_to_anchor=(1, 1.15))

# 标注: seed=256 k=5 无孤簇
s256_idx = seeds.index(256)
ax_mat.annotate('', xy=(s256_idx * 2 + 0.5, -0.8), xytext=(s256_idx * 2 - 0.2, -0.8),
               arrowprops=dict(arrowstyle='->', color='green', lw=2))
ax_mat.text(s256_idx * 2 + 0.15, -1.3, 'No\nsingleton!', ha='center', fontsize=9,
           color='green', fontweight='bold')

# ── 右上：孤簇出现频次 ──
ax_freq = fig.add_subplot(gs[0, 1])
freq_k5 = {d: sum(1 for r in rows_k5 if d in r['singleton_dates']) for d in all_pool}
freq_k6 = {d: sum(1 for r in rows_k6 if d in r['singleton_dates']) for d in all_pool}

x_freq = np.arange(len(all_pool))
w = 0.3
bars5 = ax_freq.bar(x_freq - w/2, [freq_k5[d] for d in all_pool], w,
                    color='#2166AC', alpha=0.85, label='k=5', zorder=3)
bars6 = ax_freq.bar(x_freq + w/2, [freq_k6[d] for d in all_pool], w,
                    color='#B2182B', alpha=0.85, label='k=6', zorder=3)

# 标注数值
for i, d in enumerate(all_pool):
    if freq_k5[d] > 0:
        ax_freq.text(i - w/2, freq_k5[d] + 0.2, str(freq_k5[d]), ha='center', fontsize=9,
                    fontweight='bold', color='#2166AC')
    if freq_k6[d] > 0:
        ax_freq.text(i + w/2, freq_k6[d] + 0.2, str(freq_k6[d]), ha='center', fontsize=9,
                    fontweight='bold', color='#B2182B')

ax_freq.set_xticks(x_freq)
ax_freq.set_xticklabels(all_pool, fontsize=9, rotation=30, ha='right')
ax_freq.set_ylabel('Times Appeared as Singleton (out of 8 seeds)', fontsize=11, fontweight='bold')
ax_freq.set_ylim(0, 9)
ax_freq.set_title('Singleton Frequency Across 8 Seeds\n(Unstable = low count per date)',
                 fontsize=12, fontweight='bold')
ax_freq.legend(fontsize=9, loc='upper left')
ax_freq.grid(axis='y', alpha=0.3, zorder=0)
ax_freq.axhline(y=8, color='green', ls='--', lw=1.5, alpha=0.7)
ax_freq.text(len(all_pool) - 0.3, 8.2, '8 = perfectly stable', fontsize=8, color='green', ha='right')

# ── 左下：典型曲线演示 (seed=42，最常见的孤簇) ──
ax_curve = fig.add_subplot(gs[1, 0])
s_demo = 42
r_demo = rows_k5[seeds.index(s_demo)]
labels_demo = r_demo['labels']

for ci in range(5):
    mask = labels_demo == ci
    n = mask.sum()
    curve = X[mask].mean(axis=0)
    is_singleton = n <= 2
    lw = 2.8 if is_singleton else 1.2
    alpha = 1.0 if is_singleton else 0.5
    ls = '--' if is_singleton else '-'
    label = f'C{ci+1} (n={n})'
    if is_singleton:
        d = dates_all[np.where(mask)[0][0]]
        label += f' [{d}]'
    ax_curve.plot(HOURS, curve, lw=lw, alpha=alpha, ls=ls, label=label)

ax_curve.fill_between([0, 6], [0, 0], [X.max()*1.05, X.max()*1.05], color='grey', alpha=0.06)
ax_curve.fill_between([18, 24], [0, 0], [X.max()*1.05, X.max()*1.05], color='grey', alpha=0.06)
ax_curve.set_xlabel('Hour', fontsize=11)
ax_curve.set_ylabel('PV Power (kW)', fontsize=11)
ax_curve.set_title(f'k=5, seed={s_demo}: Singleton curve (dashed) is a normal mid-irradiance day\n'
                  'Not an "extreme" pattern — just an unlucky outlier to current centroids',
                  fontsize=11, fontweight='bold')
ax_curve.legend(fontsize=7.5, loc='upper left')
ax_curve.grid(alpha=0.3)
ax_curve.set_xlim(0, 24)

# ── 右下：seed=256 (无孤簇) 对比 ──
ax_ok = fig.add_subplot(gs[1, 1])
s_ok = 256
r_ok = rows_k5[seeds.index(s_ok)]
labels_ok = r_ok['labels']
sizes_ok = [int((labels_ok == i).sum()) for i in range(5)]

colors_ok = plt.cm.Set2(np.linspace(0, 1, 5))
for ci in range(5):
    mask = labels_ok == ci
    n = mask.sum()
    curve = X[mask].mean(axis=0)
    ax_ok.plot(HOURS, curve, lw=1.8, color=colors_ok[ci], label=f'C{ci+1} (n={n})')

ax_ok.fill_between([0, 6], [0, 0], [X.max()*1.05, X.max()*1.05], color='grey', alpha=0.06)
ax_ok.fill_between([18, 24], [0, 0], [X.max()*1.05, X.max()*1.05], color='grey', alpha=0.06)
ax_ok.set_xlabel('Hour', fontsize=11)
ax_ok.set_ylabel('PV Power (kW)', fontsize=11)
ax_ok.set_title(f'k=5, seed={s_ok}: No singletons — min cluster = {min(sizes_ok)} days\n'
               f'Sizes: {sorted(sizes_ok)} — all clusters are meaningful',
               fontsize=11, fontweight='bold')
ax_ok.legend(fontsize=9, loc='upper left')
ax_ok.grid(alpha=0.3)
ax_ok.set_xlim(0, 24)

# ── 总标题 ──
fig.suptitle('K-means Singleton Instability: k=5 Across 8 random_state Values\n'
            'A stable "extreme day" pattern should appear consistently — these do not.',
            fontsize=15, fontweight='bold', y=1.01)

plt.savefig(r'D:\能源互联网综合实验\中期改进\figures\M_K_singleton_instability.png',
            dpi=300, bbox_inches='tight')
plt.close()
print("Done: M_K_singleton_instability.png")
