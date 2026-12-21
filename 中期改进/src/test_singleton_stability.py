"""测试 k=5/k=6 在不同 random_state 下的孤簇稳定性"""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# 加载数据
df = pd.read_csv(r'D:\能源互联网综合实验\实验结果_v3\06_数据\Cleaned_Data_Zscore.csv')
df['Date'] = pd.to_datetime(df['Date'])
df['Time'] = pd.to_datetime(df['Time']).dt.time
pv = df.pivot(index='Date', columns='Time', values='fact_power').dropna()
X = np.nan_to_num(pv.values)
X_s = StandardScaler().fit_transform(X)
dates = pv.index.tolist()
HOURS = np.linspace(0, 23.75, 96)

# 测试 seeds
seeds = [0, 10, 42, 99, 123, 256, 512, 999]

print("=" * 80)
print("k=5: 不同 random_state 的簇分布")
print("=" * 80)
print(f"{'seed':<8} {'簇大小分布':<45} {'孤簇日期':<30} {'日能量(kWh)'}")
print("-" * 90)

all_singletons_k5 = {}  # seed -> list of singleton dates

for s in seeds:
    labels = KMeans(n_clusters=5, random_state=s, n_init='auto').fit_predict(X_s)
    sizes = sorted([(labels == i).sum() for i in range(5)])
    singleton_list = []
    for i in range(5):
        if (labels == i).sum() == 1:
            idx = np.where(labels == i)[0][0]
            d = str(dates[idx])
            e = X[idx].sum() * 0.25
            singleton_list.append((d, e))

    all_singletons_k5[s] = singleton_list
    if singleton_list:
        info = "; ".join(f"{d}({e:.0f}kWh)" for d, e in singleton_list)
    else:
        info = "无孤簇"
    print(f"{s:<8} {str(sizes):<45} {info}")

print()
print("=" * 80)
print("k=6: 不同 random_state 的簇分布")
print("=" * 80)
print(f"{'seed':<8} {'簇大小分布':<45} {'孤簇日期':<30} {'日能量(kWh)'}")
print("-" * 90)

all_singletons_k6 = {}

for s in seeds:
    labels = KMeans(n_clusters=6, random_state=s, n_init='auto').fit_predict(X_s)
    sizes = sorted([(labels == i).sum() for i in range(6)])
    singleton_list = []
    for i in range(6):
        if (labels == i).sum() == 1:
            idx = np.where(labels == i)[0][0]
            d = str(dates[idx])
            e = X[idx].sum() * 0.25
            singleton_list.append((d, e))

    all_singletons_k6[s] = singleton_list
    if singleton_list:
        info = "; ".join(f"{d}({e:.0f}kWh)" for d, e in singleton_list)
    else:
        info = "无孤簇"
    print(f"{s:<8} {str(sizes):<45} {info}")

# 汇总：出现过哪些孤簇日期
print()
print("=" * 80)
print("孤簇日期汇总")
print("=" * 80)
all_k5 = set()
for s, lst in all_singletons_k5.items():
    for d, e in lst:
        all_k5.add(d)
print(f"k=5: 8 个 seed 共出现 {len(all_k5)} 个不同的孤簇日期: {sorted(all_k5)}")

all_k6 = set()
for s, lst in all_singletons_k6.items():
    for d, e in lst:
        all_k6.add(d)
print(f"k=6: 8 个 seed 共出现 {len(all_k6)} 个不同的孤簇日期: {sorted(all_k6)}")

# ============================================================
# 画图：展示孤簇不稳定性
# ============================================================
fig, axes = plt.subplots(2, 4, figsize=(20, 10))
axes = axes.flatten()

for idx, s in enumerate(seeds):
    ax = axes[idx]
    labels = KMeans(n_clusters=5, random_state=s, n_init='auto').fit_predict(X_s)

    for ci in range(5):
        mask = labels == ci
        n = mask.sum()
        curve = X[mask].mean(axis=0)
        lw = 2.5 if n <= 2 else 1.2
        alpha = 1.0 if n <= 2 else 0.6
        label = f'C{ci+1} (n={n})'
        if n <= 2:
            label += ' [!孤簇]'
        ax.plot(HOURS, curve, lw=lw, alpha=alpha, label=label)

    ax.fill_between([0, 6], [0, 0], [X.max() * 1.05, X.max() * 1.05],
                   color='grey', alpha=0.06)
    ax.fill_between([18, 24], [0, 0], [X.max() * 1.05, X.max() * 1.05],
                   color='grey', alpha=0.06)
    ax.set_title(f'k=5, random_state={s}', fontsize=11, fontweight='bold')
    ax.set_xlabel('Hour')
    ax.set_ylabel('PV (kW)')
    ax.legend(fontsize=7, loc='upper left')
    ax.grid(alpha=0.3)
    ax.set_xlim(0, 24)

fig.suptitle('K-means k=5: Singleton Cluster Instability Across random_state Values\n'
             'Each panel = same algorithm, different random seed — singletons are NOT consistent',
             fontsize=14, fontweight='bold', y=1.01)
plt.tight_layout()
fig.savefig(r'D:\能源互联网综合实验\中期改进\figures\M_K_singleton_instability.png',
            dpi=300, bbox_inches='tight')
plt.close()
print()
print("图已保存: 中期改进/figures/M_K_singleton_instability.png")
print("(8 个子图 = 8 个 random_state, k=5, 粗线/高亮 = 孤簇)")
