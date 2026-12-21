import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans, AgglomerativeClustering, DBSCAN
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.neighbors import NearestNeighbors
from scipy.cluster.hierarchy import dendrogram, linkage
import os
import time
import json
import warnings
warnings.filterwarnings('ignore')

os.environ["OMP_NUM_THREADS"] = "1"

DATA_DIR = r"D:\能源互联网综合实验"
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

print("=" * 70)
print("  数据处理：Z-score清洗(保留极端天气) + 层次聚类 / DBSCAN")
print("=" * 70)

# ============================================================
# 1. 读取原始数据
# ============================================================
print("\n--- 1. 读取原始数据 ---")
df = pd.read_csv(os.path.join(DATA_DIR, "Data.csv"))
df['接收时间'] = pd.to_datetime(df['接收时间'])
df['Date'] = df['接收时间'].dt.date
df['Time'] = df['接收时间'].dt.time
print(f"原始数据: {len(df)} 行, {df['Date'].nunique()} 天")
print(f"日期范围: {df['Date'].min()} ~ {df['Date'].max()}")

# ============================================================
# 2. Z-score 清洗 (保留极端天气日)
# ============================================================
print("\n--- 2. Z-score 清洗 (保留极端天气日) ---")
print("策略: 只清洗时间点级别的传感器异常, 保留极端天气日")

pv_daily_data = df.pivot(index='Date', columns='Time', values='fact_power').dropna()
X_pv_raw = pv_daily_data.values.copy()
X_pv_raw = np.nan_to_num(X_pv_raw)
n_days_raw = X_pv_raw.shape[0]
print(f"完整天数: {n_days_raw}")

# 2a. 检测夜间出力异常 (18:00-06:00 应该为0或接近0)
night_indices = list(range(0, 24)) + list(range(72, 96))  # 00:00-06:00, 18:00-24:00
night_data = X_pv_raw[:, night_indices]
night_z = np.abs((night_data - night_data.mean()) / (night_data.std() + 1e-10))
night_outlier_points = night_z > 4.0
n_night_outliers = night_outlier_points.sum()
print(f"夜间异常数据点: {n_night_outliers} (Z>4.0的夜间出力)")

# 将夜间异常点置0
X_pv_step1 = X_pv_raw.copy()
X_pv_step1[:, night_indices] = np.where(night_outlier_points, 0, X_pv_step1[:, night_indices])

# 2b. 检测白天突变尖峰 (同一时间点跨天的Z-score)
daytime_indices = list(range(24, 72))  # 06:00-18:00
daytime_data = X_pv_step1[:, daytime_indices]
daytime_mean = daytime_data.mean(axis=0)
daytime_std = daytime_data.std(axis=0)
daytime_z = np.abs((daytime_data - daytime_mean) / (daytime_std + 1e-10))

spike_mask = daytime_z > 4.0
n_spikes = spike_mask.sum()
print(f"白天突变尖峰: {n_spikes} 个数据点 (Z>4.0)")

# 用前后时间点线性插值替换尖峰
X_pv_step2 = X_pv_step1.copy()
for day_idx in range(X_pv_step2.shape[0]):
    for tp_offset in range(len(daytime_indices)):
        if spike_mask[day_idx, tp_offset]:
            tp = daytime_indices[tp_offset]
            prev_val = X_pv_step2[day_idx, tp - 1] if tp > 0 else 0
            next_val = X_pv_step2[day_idx, tp + 1] if tp < 95 else 0
            X_pv_step2[day_idx, tp] = (prev_val + next_val) / 2

# 2c. 检测物理不可能值 (出力超过装机容量)
# 最大光伏出力约为218kW, 设上限为250kW
pv_cap_limit = 250.0
phys_impossible = X_pv_step2 > pv_cap_limit
n_impossible = phys_impossible.sum()
print(f"物理不可能值(>{pv_cap_limit}kW): {n_impossible} 个")
X_pv_step2[X_pv_step2 > pv_cap_limit] = pv_cap_limit

# 2d. 检测全零天中是否有传感器故障 (vs 真正的极端天气)
# 全天0出力可能是传感器故障也可能是极端阴雨天
# 如果前后几天也都是低出力, 则更可能是天气原因
daily_totals = X_pv_step2.sum(axis=1)
zero_days = daily_totals == 0
n_zero_days = zero_days.sum()
print(f"\n全天0出力天数: {n_zero_days}")

if n_zero_days > 0:
    zero_day_indices = np.where(zero_days)[0]
    for idx in zero_day_indices:
        prev_total = daily_totals[idx - 1] if idx > 0 else -1
        next_total = daily_totals[idx + 1] if idx < n_days_raw - 1 else -1
        is_isolated = (prev_total > 100) and (next_total > 100)
        date = pv_daily_data.index[idx]
        if is_isolated:
            print(f"  {date}: 孤立零出力日 (前后天均有出力) → 可能是传感器故障")
        else:
            print(f"  {date}: 连续低出力期 → 保留为极端天气日")

# 2e. 标记并移除孤立零出力日 (传感器故障)
sensor_fault_mask = np.zeros(n_days_raw, dtype=bool)
for idx in zero_day_indices:
    prev_total = daily_totals[idx - 1] if idx > 0 else 0
    next_total = daily_totals[idx + 1] if idx < n_days_raw - 1 else 0
    if prev_total > 500 and next_total > 500:
        sensor_fault_mask[idx] = True

n_sensor_faults = sensor_fault_mask.sum()
print(f"\n判定为传感器故障的天数: {n_sensor_faults}")

X_pv_clean = X_pv_step2[~sensor_fault_mask]
clean_dates = pv_daily_data.index[~sensor_fault_mask]
n_days_clean = X_pv_clean.shape[0]
print(f"清洗后天数: {n_days_clean} (移除{n_days_raw - n_days_clean}天)")

# 2f. 展示Z-score清洗后的极端天气日分布
daily_totals_clean = X_pv_clean.sum(axis=1)
print(f"\n清洗后日总出力分布:")
print(f"  最小: {daily_totals_clean.min():.1f} kWh")
print(f"  5%分位: {np.percentile(daily_totals_clean, 5):.1f} kWh")
print(f"  25%分位: {np.percentile(daily_totals_clean, 25):.1f} kWh")
print(f"  中位数: {np.median(daily_totals_clean):.1f} kWh")
print(f"  75%分位: {np.percentile(daily_totals_clean, 75):.1f} kWh")
print(f"  最大: {daily_totals_clean.max():.1f} kWh")

low_pv_days = (daily_totals_clean < np.percentile(daily_totals_clean, 10)).sum()
print(f"  低出力天(<10%分位): {low_pv_days}天 → 已保留极端天气")

# 保存清洗后数据
clean_df = df[df['Date'].isin(clean_dates)]
clean_df.to_csv(os.path.join(OUTPUT_DIR, "Cleaned_Data_Zscore.csv"), index=False)
print("清洗后数据已保存: Cleaned_Data_Zscore.csv")

# ============================================================
# 3. 生成负载数据
# ============================================================
print("\n--- 3. 生成负载数据 ---")
max_pv_power = X_pv_clean.max()
load_scale_factor = 0.7
base_load_profile = np.array([
    0.1, 0.08, 0.07, 0.06, 0.06, 0.08, 0.15, 0.3, 0.5, 0.6, 0.55, 0.5,
    0.45, 0.4, 0.45, 0.5, 0.6, 0.7, 0.8, 0.9, 0.85, 0.7, 0.5, 0.3
]) * max_pv_power * load_scale_factor

load_profile_96 = np.interp(np.linspace(0, 23.75, 96), np.linspace(0, 23.75, 24), base_load_profile)

np.random.seed(42)
X_load_clean = np.zeros_like(X_pv_clean)
for i in range(n_days_clean):
    daily_variation = np.random.normal(1, 0.05, size=96)
    X_load_clean[i] = load_profile_96 * daily_variation

print(f"负载矩阵形状: {X_load_clean.shape}")

# ============================================================
# 4. 提取日统计特征 (用于DBSCAN降维)
# ============================================================
print("\n--- 4. 提取日统计特征 ---")

daily_features = np.zeros((n_days_clean, 8))
daily_features[:, 0] = X_pv_clean.sum(axis=1)          # 日总出力
daily_features[:, 1] = X_pv_clean.max(axis=1)           # 日最大出力
daily_features[:, 2] = X_pv_clean.mean(axis=1)          # 日均出力
daily_features[:, 3] = X_pv_clean.std(axis=1)           # 日出力标准差
# 峰值出现时间
peak_time = np.argmax(X_pv_clean, axis=1)
daily_features[:, 4] = peak_time                         # 峰值时间点
# 上午/下午出力比
morning = X_pv_clean[:, 24:48].sum(axis=1)  # 06:00-12:00
afternoon = X_pv_clean[:, 48:72].sum(axis=1)  # 12:00-18:00
daily_features[:, 5] = np.where(afternoon > 0, morning / (afternoon + 1e-10), 0)
# 出力曲线偏度
from scipy.stats import skew, kurtosis
daily_features[:, 6] = np.array([skew(X_pv_clean[i]) if X_pv_clean[i].std() > 0 else 0 for i in range(n_days_clean)])
daily_features[:, 7] = np.array([kurtosis(X_pv_clean[i]) if X_pv_clean[i].std() > 0 else 0 for i in range(n_days_clean)])

feature_names = ['日总出力', '日最大出力', '日均出力', '标准差', '峰值时间', '上午/下午比', '偏度', '峰度']
print("特征列表:", feature_names)

daily_features = np.nan_to_num(daily_features, nan=0.0, posinf=0.0, neginf=0.0)

scaler_feat = StandardScaler()
X_feat_scaled = scaler_feat.fit_transform(daily_features)

# PCA进一步降维到3维 (用于DBSCAN)
pca = PCA(n_components=3)
X_pca = pca.fit_transform(X_feat_scaled)
print(f"PCA降维: 8维 → 3维, 解释方差比: {pca.explained_variance_ratio_}")
print(f"累计解释方差: {pca.explained_variance_ratio_.sum():.1%}")

# ============================================================
# 5. 层次聚类 (Agglomerative Clustering)
# ============================================================
print("\n" + "=" * 70)
print("  方法A: 层次聚类 (Agglomerative Clustering)")
print("=" * 70)

scaler_pv = StandardScaler()
X_pv_scaled = scaler_pv.fit_transform(X_pv_clean)

n_clusters_hier = 3
print(f"聚类数: {n_clusters_hier}")
print(f"链接方式: ward")

start_time = time.time()
hier_clustering = AgglomerativeClustering(n_clusters=n_clusters_hier, linkage='ward')
labels_hier = hier_clustering.fit_predict(X_pv_scaled)
elapsed = time.time() - start_time
print(f"层次聚类完成! 耗时: {elapsed:.2f}s")

cluster_sizes_hier = {}
cluster_centers_hier = np.zeros((n_clusters_hier, 96))
for i in range(n_clusters_hier):
    mask = labels_hier == i
    cluster_sizes_hier[i] = int(mask.sum())
    cluster_centers_hier[i] = X_pv_clean[mask].mean(axis=0)

print("各簇大小:", cluster_sizes_hier)

weights_hier = {i: cluster_sizes_hier[i] / n_days_clean for i in range(n_clusters_hier)}
print("各簇权重:", {k: f"{v:.3f}" for k, v in weights_hier.items()})

sorted_indices_hier = sorted(range(n_clusters_hier), key=lambda i: cluster_centers_hier[i].sum())
typical_pv_hier = cluster_centers_hier[sorted_indices_hier]
typical_load_hier = np.zeros((n_clusters_hier, 96))
weights_hier_sorted = {}
for new_i, old_i in enumerate(sorted_indices_hier):
    mask = labels_hier == old_i
    typical_load_hier[new_i] = X_load_clean[mask].mean(axis=0)
    weights_hier_sorted[new_i] = weights_hier[old_i]

pd.DataFrame(typical_pv_hier).to_csv(os.path.join(OUTPUT_DIR, "typical_pv_hierarchical.csv"), index=False)
pd.DataFrame(typical_load_hier).to_csv(os.path.join(OUTPUT_DIR, "typical_load_hierarchical.csv"), index=False)
print("层次聚类典型日已保存: typical_pv_hierarchical.csv, typical_load_hierarchical.csv")

# 树状图
plt.figure(figsize=(14, 6))
linkage_matrix = linkage(X_pv_scaled, method='ward')
dendrogram(linkage_matrix, truncate_mode='lastp', p=20, leaf_rotation=45)
plt.title('层次聚类树状图 (Ward链接)')
plt.xlabel('样本')
plt.ylabel('距离')
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, "dendrogram.png"), dpi=150)
plt.close()
print("树状图已保存: dendrogram.png")

# 层次聚类典型日曲线
fig, axes = plt.subplots(1, 2, figsize=(16, 6))
for i in range(n_clusters_hier):
    axes[0].plot(typical_pv_hier[i], label=f"典型日{i} (权重={weights_hier_sorted[i]:.3f})")
axes[0].set_title('层次聚类 - 典型光伏日出力曲线')
axes[0].set_xlabel('时间点 (15分钟间隔)')
axes[0].set_ylabel('功率 (kW)')
axes[0].legend()
axes[0].grid(True)

for i in range(n_clusters_hier):
    axes[1].plot(typical_load_hier[i], label=f"典型日{i} (权重={weights_hier_sorted[i]:.3f})")
axes[1].set_title('层次聚类 - 典型负载日曲线')
axes[1].set_xlabel('时间点 (15分钟间隔)')
axes[1].set_ylabel('功率 (kW)')
axes[1].legend()
axes[1].grid(True)

plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, "typical_days_hierarchical.png"), dpi=150)
plt.close()
print("典型日曲线图已保存: typical_days_hierarchical.png")

# ============================================================
# 6. DBSCAN 聚类 (基于降维特征)
# ============================================================
print("\n" + "=" * 70)
print("  方法B: DBSCAN 聚类 (基于PCA降维特征)")
print("=" * 70)

# K-距离图确定eps
nn = NearestNeighbors(n_neighbors=5)
nn.fit(X_pca)
distances, _ = nn.kneighbors(X_pca)
k_distances = np.sort(distances[:, -1])

plt.figure(figsize=(10, 5))
plt.plot(k_distances)
plt.xlabel('样本序号(排序后)')
plt.ylabel('第5近邻距离')
plt.title('K-距离图 (PCA降维后, 用于确定DBSCAN的eps参数)')
plt.grid(True)
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, "k_distance_plot.png"), dpi=150)
plt.close()
print("K-距离图已保存: k_distance_plot.png")

# 参数搜索
eps_candidates = [0.5, 0.8, 1.0, 1.2, 1.5, 1.8, 2.0, 2.5, 3.0]
min_samples_candidates = [3, 5, 7]

print(f"\nDBSCAN参数搜索:")
print(f"{'eps':>6} {'min_s':>6} {'簇数':>6} {'噪声点':>8} {'噪声率':>8}")
print("-" * 40)

best_config = None
best_score = -1

for eps in eps_candidates:
    for min_s in min_samples_candidates:
        db = DBSCAN(eps=eps, min_samples=min_s)
        labels_db = db.fit_predict(X_pca)
        n_clusters_db = len(set(labels_db)) - (1 if -1 in labels_db else 0)
        n_noise = (labels_db == -1).sum()
        noise_ratio = n_noise / len(labels_db)

        if n_clusters_db >= 2 and n_clusters_db <= 8 and noise_ratio < 0.25:
            score = n_clusters_db * 10 - noise_ratio * 100
            if abs(n_clusters_db - 3) <= 1:
                score += 50
            if score > best_score:
                best_score = score
                best_config = (eps, min_s, n_clusters_db, n_noise, noise_ratio, labels_db.copy())

        print(f"{eps:>6.1f} {min_s:>6d} {n_clusters_db:>6d} {n_noise:>8d} {noise_ratio:>8.1%}")

if best_config is None:
    print("\n未找到理想参数, 使用eps=1.5, min_samples=5")
    db = DBSCAN(eps=1.5, min_samples=5)
    labels_dbscan = db.fit_predict(X_pca)
    n_clusters_dbscan = len(set(labels_dbscan)) - (1 if -1 in labels_dbscan else 0)
else:
    best_eps, best_min_s, n_clusters_dbscan, n_noise, noise_ratio, labels_dbscan = best_config
    print(f"\n选择: eps={best_eps}, min_samples={best_min_s}, 簇数={n_clusters_dbscan}, 噪声率={noise_ratio:.1%}")

# 处理DBSCAN结果
noise_mask = labels_dbscan == -1
n_noise = noise_mask.sum()
print(f"噪声点数: {n_noise} ({n_noise/len(labels_dbscan)*100:.1f}%)")

# 如果噪声点中有极端低光伏日, 单独标记
if n_noise > 0:
    noise_totals = daily_totals_clean[noise_mask]
    noise_dates = clean_dates[noise_mask]
    low_noise = noise_totals < np.percentile(daily_totals_clean, 10)
    print(f"噪声点中低出力天: {low_noise.sum()}天")
    for i, (date, total) in enumerate(zip(noise_dates, noise_totals)):
        if total < np.percentile(daily_totals_clean, 10):
            print(f"  {date}: 日总出力={total:.1f}kWh (极端天气)")

cluster_sizes_dbscan = {}
cluster_centers_dbscan = {}
for i in range(n_clusters_dbscan):
    mask = labels_dbscan == i
    cluster_sizes_dbscan[i] = int(mask.sum())
    cluster_centers_dbscan[i] = X_pv_clean[mask].mean(axis=0)

print("各簇大小:", cluster_sizes_dbscan)

# DBSCAN权重: 噪声点按比例分配
total_valid = len(labels_dbscan) - n_noise
weights_dbscan_raw = {i: cluster_sizes_dbscan[i] / len(labels_dbscan) for i in range(n_clusters_dbscan)}
if n_noise > 0 and total_valid > 0:
    noise_weight = n_noise / len(labels_dbscan)
    for i in weights_dbscan_raw:
        weights_dbscan_raw[i] += noise_weight * (cluster_sizes_dbscan[i] / total_valid)

print("各簇权重(含噪声分配):", {k: f"{v:.3f}" for k, v in weights_dbscan_raw.items()})

# 按总出力排序
sorted_indices_db = sorted(range(n_clusters_dbscan), key=lambda i: cluster_centers_dbscan[i].sum())
typical_pv_dbscan = np.zeros((n_clusters_dbscan, 96))
typical_load_dbscan = np.zeros((n_clusters_dbscan, 96))
weights_dbscan_sorted = {}

for new_i, old_i in enumerate(sorted_indices_db):
    typical_pv_dbscan[new_i] = cluster_centers_dbscan[old_i]
    mask = labels_dbscan == old_i
    typical_load_dbscan[new_i] = X_load_clean[mask].mean(axis=0)
    weights_dbscan_sorted[new_i] = weights_dbscan_raw[old_i]

pd.DataFrame(typical_pv_dbscan).to_csv(os.path.join(OUTPUT_DIR, "typical_pv_dbscan.csv"), index=False)
pd.DataFrame(typical_load_dbscan).to_csv(os.path.join(OUTPUT_DIR, "typical_load_dbscan.csv"), index=False)
print("DBSCAN典型日已保存: typical_pv_dbscan.csv, typical_load_dbscan.csv")

# DBSCAN典型日曲线
fig, axes = plt.subplots(1, 2, figsize=(16, 6))
for i in range(n_clusters_dbscan):
    axes[0].plot(typical_pv_dbscan[i], label=f"典型日{i} (权重={weights_dbscan_sorted[i]:.3f})")
axes[0].set_title(f'DBSCAN - 典型光伏日出力曲线')
axes[0].set_xlabel('时间点 (15分钟间隔)')
axes[0].set_ylabel('功率 (kW)')
axes[0].legend()
axes[0].grid(True)

for i in range(n_clusters_dbscan):
    axes[1].plot(typical_load_dbscan[i], label=f"典型日{i} (权重={weights_dbscan_sorted[i]:.3f})")
axes[1].set_title(f'DBSCAN - 典型负载日曲线')
axes[1].set_xlabel('时间点 (15分钟间隔)')
axes[1].set_ylabel('功率 (kW)')
axes[1].legend()
axes[1].grid(True)

plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, "typical_days_dbscan.png"), dpi=150)
plt.close()
print("典型日曲线图已保存: typical_days_dbscan.png")

# DBSCAN PCA散点图
fig = plt.figure(figsize=(10, 8))
ax = fig.add_subplot(111, projection='3d')
colors = plt.cm.Set1(np.linspace(0, 1, max(n_clusters_dbscan + 1, 3)))
for i in range(n_clusters_dbscan):
    mask = labels_dbscan == sorted_indices_db[i]
    ax.scatter(X_pca[mask, 0], X_pca[mask, 1], X_pca[mask, 2],
               c=[colors[i]], label=f'簇{i} (n={cluster_sizes_dbscan[sorted_indices_db[i]]})', alpha=0.6, s=20)
if n_noise > 0:
    ax.scatter(X_pca[noise_mask, 0], X_pca[noise_mask, 1], X_pca[noise_mask, 2],
               c='gray', label=f'噪声 (n={n_noise})', alpha=0.3, s=10, marker='x')
ax.set_xlabel('PC1')
ax.set_ylabel('PC2')
ax.set_zlabel('PC3')
ax.set_title('DBSCAN聚类结果 (PCA空间)')
ax.legend()
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, "dbscan_pca_scatter.png"), dpi=150)
plt.close()
print("PCA散点图已保存: dbscan_pca_scatter.png")

# ============================================================
# 7. 三种方法对比
# ============================================================
print("\n" + "=" * 70)
print("  三种方法对比")
print("=" * 70)

# K-means
kmeans = KMeans(n_clusters=3, random_state=42, n_init='auto')
labels_kmeans = kmeans.fit_predict(X_pv_scaled)
km_centers_scaled = kmeans.cluster_centers_
km_centers = scaler_pv.inverse_transform(km_centers_scaled)
sorted_idx_km = sorted(range(3), key=lambda i: km_centers[i].sum())

print("\n--- K-means (原始方法, Z-score清洗后数据) ---")
km_weights = {}
km_pv_sorted = np.zeros((3, 96))
km_load_sorted = np.zeros((3, 96))
for new_i, old_i in enumerate(sorted_idx_km):
    mask = labels_kmeans == old_i
    total_pv = km_centers[old_i].sum() * 0.25
    weight = mask.sum() / n_days_clean
    km_weights[new_i] = weight
    km_pv_sorted[new_i] = km_centers[old_i]
    km_load_sorted[new_i] = X_load_clean[mask].mean(axis=0)
    print(f"  典型日{new_i}: 日总光伏={total_pv:.1f}kWh, 权重={weight:.3f}, 天数={mask.sum()}")

pd.DataFrame(km_pv_sorted).to_csv(os.path.join(OUTPUT_DIR, "typical_pv_kmeans.csv"), index=False)
pd.DataFrame(km_load_sorted).to_csv(os.path.join(OUTPUT_DIR, "typical_load_kmeans.csv"), index=False)
print("K-means典型日已保存: typical_pv_kmeans.csv, typical_load_kmeans.csv")

print("\n--- 层次聚类 ---")
for i in range(n_clusters_hier):
    total_pv = typical_pv_hier[i].sum() * 0.25
    print(f"  典型日{i}: 日总光伏={total_pv:.1f}kWh, 权重={weights_hier_sorted[i]:.3f}")

print("\n--- DBSCAN ---")
for i in range(n_clusters_dbscan):
    total_pv = typical_pv_dbscan[i].sum() * 0.25
    print(f"  典型日{i}: 日总光伏={total_pv:.1f}kWh, 权重={weights_dbscan_sorted[i]:.3f}")

# 关键对比: 最低光伏典型日
print("\n--- 关键对比: 最低光伏典型日 ---")
km_min = km_centers[sorted_idx_km[0]].sum() * 0.25
hier_min = typical_pv_hier[0].sum() * 0.25
db_min = typical_pv_dbscan[0].sum() * 0.25
print(f"  K-means最低日: {km_min:.1f}kWh")
print(f"  层次聚类最低日: {hier_min:.1f}kWh")
print(f"  DBSCAN最低日: {db_min:.1f}kWh")
print(f"  实际数据最低日: {daily_totals_clean.min() * 0.25:.1f}kWh")

# 保存权重信息
weights_info = {
    "kmeans": {str(k): v for k, v in km_weights.items()},
    "hierarchical": {str(k): v for k, v in weights_hier_sorted.items()},
    "dbscan": {str(k): v for k, v in weights_dbscan_sorted.items()},
    "dbscan_n_clusters": n_clusters_dbscan,
    "dbscan_eps": best_config[0] if best_config else 1.5,
    "dbscan_min_samples": best_config[1] if best_config else 5,
}

with open(os.path.join(OUTPUT_DIR, "clustering_weights.json"), "w") as f:
    json.dump(weights_info, f, indent=2, ensure_ascii=False)
print("\n权重信息已保存: clustering_weights.json")

# 综合对比图
n_rows = max(3, n_clusters_dbscan)
fig, axes = plt.subplots(n_rows, 2, figsize=(18, 5 * n_rows))

# K-means
for i in range(3):
    w = km_weights[i]
    axes[0, 0].plot(km_pv_sorted[i], label=f"典型日{i} (权重={w:.3f})")
axes[0, 0].set_title('K-means - 光伏')
axes[0, 0].legend(fontsize=8)
axes[0, 0].grid(True)

for i in range(3):
    w = km_weights[i]
    axes[0, 1].plot(km_load_sorted[i], label=f"典型日{i} (权重={w:.3f})")
axes[0, 1].set_title('K-means - 负载')
axes[0, 1].legend(fontsize=8)
axes[0, 1].grid(True)

# 层次聚类
for i in range(n_clusters_hier):
    axes[1, 0].plot(typical_pv_hier[i], label=f"典型日{i} (权重={weights_hier_sorted[i]:.3f})")
axes[1, 0].set_title('层次聚类 - 光伏')
axes[1, 0].legend(fontsize=8)
axes[1, 0].grid(True)

for i in range(n_clusters_hier):
    axes[1, 1].plot(typical_load_hier[i], label=f"典型日{i} (权重={weights_hier_sorted[i]:.3f})")
axes[1, 1].set_title('层次聚类 - 负载')
axes[1, 1].legend(fontsize=8)
axes[1, 1].grid(True)

# DBSCAN
for i in range(n_clusters_dbscan):
    axes[2, 0].plot(typical_pv_dbscan[i], label=f"典型日{i} (权重={weights_dbscan_sorted[i]:.3f})")
axes[2, 0].set_title('DBSCAN - 光伏')
axes[2, 0].legend(fontsize=8)
axes[2, 0].grid(True)

for i in range(n_clusters_dbscan):
    axes[2, 1].plot(typical_load_dbscan[i], label=f"典型日{i} (权重={weights_dbscan_sorted[i]:.3f})")
axes[2, 1].set_title('DBSCAN - 负载')
axes[2, 1].legend(fontsize=8)
axes[2, 1].grid(True)

for row in range(3, n_rows):
    axes[row, 0].set_visible(False)
    axes[row, 1].set_visible(False)

plt.suptitle('三种聚类方法对比 (Z-score清洗, 保留极端天气)', fontsize=14)
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, "clustering_comparison.png"), dpi=150)
plt.close()
print("对比图已保存: clustering_comparison.png")

# 日出力分布直方图 (标注各方法的聚类边界)
plt.figure(figsize=(12, 6))
plt.hist(daily_totals_clean * 0.25, bins=40, alpha=0.5, color='steelblue', edgecolor='white')
plt.axvline(x=km_min, color='red', linestyle='--', label=f'K-means最低日: {km_min:.0f}kWh')
plt.axvline(x=hier_min, color='green', linestyle='--', label=f'层次聚类最低日: {hier_min:.0f}kWh')
plt.axvline(x=db_min, color='purple', linestyle='--', label=f'DBSCAN最低日: {db_min:.0f}kWh')
plt.xlabel('日总光伏出力 (kWh)')
plt.ylabel('天数')
plt.title('日总光伏出力分布与各聚类方法最低典型日对比')
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(os.path.join(OUTPUT_DIR, "daily_pv_distribution.png"), dpi=150)
plt.close()
print("日出力分布图已保存: daily_pv_distribution.png")

print("\n--- 数据处理完成 ---")
