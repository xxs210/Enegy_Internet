"""
参数全扫描脚本：清洗方法 + 聚类方法
输出：控制台打印全部结果 + JSON 文件

用法：
    python param_sweep.py              # 全量扫描
    python param_sweep.py --quick      # 快速测试（减少DBSCAN格点数）
"""
import sys, os, json, time, warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans, AgglomerativeClustering, DBSCAN
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from scipy.cluster.hierarchy import dendrogram, linkage

# 路径
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
MID_DIR = os.path.dirname(SRC_DIR)
PROJ_ROOT = os.path.dirname(MID_DIR)
LOG_DIR = os.path.join(MID_DIR, "04_运行日志")
os.makedirs(LOG_DIR, exist_ok=True)

RAW_DATA = os.path.join(PROJ_ROOT, "Data.csv")
CLEANED_DATA = os.path.join(PROJ_ROOT, "实验结果_v3", "06_数据", "Cleaned_Data_Zscore.csv")

# ============================================================
# Part 0: 数据加载
# ============================================================
print("=" * 70)
print("Part 0: 数据加载")
print("=" * 70)

# 原始数据
df_raw = pd.read_csv(RAW_DATA)
df_raw['接收时间'] = pd.to_datetime(df_raw['接收时间'])
df_raw['Date'] = df_raw['接收时间'].dt.date
df_raw['Time'] = df_raw['接收时间'].dt.time

pv_daily = df_raw.pivot(index='Date', columns='Time', values='fact_power').dropna()
X_raw = np.nan_to_num(pv_daily.values.copy())
n_days, n_points = X_raw.shape
dates_raw = pv_daily.index.tolist()
print(f"原始数据: {n_days} 天 × {n_points} 点 (15min)")
print(f"日期范围: {dates_raw[0]} ~ {dates_raw[-1]}")

# 清洗后数据（聚类用）
df_clean = pd.read_csv(CLEANED_DATA)
df_clean['Date'] = pd.to_datetime(df_clean['Date'])
df_clean['Time'] = pd.to_datetime(df_clean['Time']).dt.time
pv_daily_clean = df_clean.pivot(index='Date', columns='Time', values='fact_power').dropna()
X_clean = np.nan_to_num(pv_daily_clean.values.copy())
n_days_clean = X_clean.shape[0]
print(f"清洗后数据: {n_days_clean} 天 × {n_points} 点")
print()

# ============================================================
# Part 1: 清洗方法参数扫描
# ============================================================
print("=" * 70)
print("Part 1: 清洗方法参数扫描")
print("=" * 70)

night_idx = list(range(0, 24)) + list(range(72, 96))   # 00:00-06:00, 18:00-24:00
daytime_idx = list(range(24, 72))                        # 06:00-18:00

# ── 1A. Z-score 点级扫描 ──
print("\n--- 1A. Z-score (点级) 参数扫描 ---")
print(f"{'Z阈值':<8} {'夜间钳位':<10} {'日间插值':<10} {'总修改点':<10} {'受影响天':<10}")
print("-" * 50)

z_thresholds = [2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0]
zscore_results = []

for z_th in z_thresholds:
    X = X_raw.copy()

    # 夜间异常 → 钳位为0
    night_data = X[:, night_idx]
    night_mean = night_data.mean()
    night_std = night_data.std()
    if night_std < 1e-10:
        night_std = 1e-10
    night_z = np.abs((night_data - night_mean) / night_std)
    night_mask = night_z > z_th
    n_night = night_mask.sum()
    X[:, night_idx] = np.where(night_mask, 0, night_data)

    # 日间尖峰 → 线性插值
    daytime_data = X[:, daytime_idx]
    dt_mean = daytime_data.mean(axis=0)
    dt_std = daytime_data.std(axis=0)
    dt_std[dt_std < 1e-10] = 1e-10
    daytime_z = np.abs((daytime_data - dt_mean) / dt_std)
    spike_mask = daytime_z > z_th
    n_spike = spike_mask.sum()

    for d in range(n_days):
        for tp_off in range(len(daytime_idx)):
            if spike_mask[d, tp_off]:
                tp = daytime_idx[tp_off]
                prev_v = X[d, tp - 1] if tp > 0 else 0
                next_v = X[d, tp + 1] if tp < 95 else 0
                X[d, tp] = (prev_v + next_v) / 2

    total_mod = n_night + n_spike
    affected_days = int((night_mask.any(axis=1) | spike_mask.any(axis=1)).sum())

    # 物理上限 250kW
    over_cap = (X > 250).sum()

    print(f"{z_th:<8} {n_night:<10} {n_spike:<10} {total_mod:<10} {affected_days:<10}")

    zscore_results.append({
        "z_threshold": z_th,
        "n_night_clamped": int(n_night),
        "n_daytime_interpolated": int(n_spike),
        "n_total_modified": int(total_mod),
        "n_affected_days": int(affected_days),
        "n_over_capacity": int(over_cap),
    })

# ── 1B. 3σ 天级扫描 ──
print("\n--- 1B. 3σ (天级) 参数扫描 ---")
print(f"{'σ倍数':<8} {'删除天数':<10} {'保留天数':<10} {'删除比例':<10}")
print("-" * 40)

sigma_multipliers = [1.5, 2.0, 2.5, 3.0, 3.5, 4.0]
sigma_results = []

daily_energy = X_raw.sum(axis=1)
mu_daily = daily_energy.mean()
sigma_daily = daily_energy.std()

for mult in sigma_multipliers:
    keep = np.abs(daily_energy - mu_daily) <= mult * sigma_daily
    n_removed = int((~keep).sum())
    n_kept = int(keep.sum())

    print(f"{mult:<8} {n_removed:<10} {n_kept:<10} {n_removed/n_days*100:<10.2f}%")

    sigma_results.append({
        "sigma_multiplier": mult,
        "n_days_removed": n_removed,
        "n_days_kept": n_kept,
        "removal_ratio": n_removed / n_days,
    })

# ── 1C. 点级 vs 天级对比（Z=4.0 vs 3σ=3.0 的最佳参数对比） ──
print("\n--- 1C. 点级 vs 天级: 异常检测能力对比 ---")
print("选取 Z=4.0 (点级) vs 3σ=3.0 (天级) 做详细对比")

# Z-score 点级：找出被修改的天
X_test = X_raw.copy()
night_test = X_test[:, night_idx]
nz = np.abs((night_test - night_test.mean()) / (night_test.std() + 1e-10))
n_mask = nz > 4.0
X_test[:, night_idx] = np.where(n_mask, 0, night_test)
dt_test = X_test[:, daytime_idx]
dt_z = np.abs((dt_test - dt_test.mean(axis=0)) / (dt_test.std(axis=0) + 1e-10))
s_mask = dt_z > 4.0
z_affected_days = set(np.where(n_mask.any(axis=1) | s_mask.any(axis=1))[0].tolist())

# 3σ 天级：找出被删除的天
keep_3s = np.abs(daily_energy - mu_daily) <= 3.0 * sigma_daily
removed_3s_days = set(np.where(~keep_3s)[0].tolist())

# 找典型异常：Z-score 抓到但 3σ 漏掉的
z_only_days = z_affected_days - removed_3s_days
both_days = z_affected_days & removed_3s_days

print(f"Z-score(Z>4.0) 修改了 {len(z_affected_days)} 天")
print(f"3σ(σ=3.0) 删除了 {len(removed_3s_days)} 天")
print(f"Z-score 抓到但 3σ 漏掉: {len(z_only_days)} 天")
print(f"两者都抓到: {len(both_days)} 天")

# 挑一个典型案例：Z-score抓到但3σ漏掉的
example_day_idx = None
for d in sorted(z_only_days):
    # 找夜间有异常但日总能量正常的天
    n_mod = n_mask[d].sum()
    s_mod = s_mask[d].sum()
    if n_mod > 0:
        example_day_idx = d
        example_info = {
            "date": str(dates_raw[d]),
            "daily_energy_kwh": float(daily_energy[d]),
            "z_score_of_day": float((daily_energy[d] - mu_daily) / sigma_daily),
            "n_night_outliers": int(n_mod),
            "n_daytime_outliers": int(s_mod),
            "why_3sigma_missed": f"日总能量 {daily_energy[d]:.1f} kWh 在 {mu_daily:.1f}±{3*sigma_daily:.1f} 范围内，3σ 整日保留；但夜间 {int(n_mod)} 个点 Z>4.0 异常，Z-score 点级检测到"
        }
        break

if example_day_idx is None and z_only_days:
    example_day_idx = sorted(z_only_days)[0]

granularity_comparison = {
    "zscore_point_level": {"n_days_affected": len(z_affected_days)},
    "3sigma_day_level": {"n_days_removed": len(removed_3s_days)},
    "z_only_caught": len(z_only_days),
    "both_caught": len(both_days),
    "example_day": example_info if example_day_idx is not None else None,
}

# 保存清洗扫描结果
cleaning_sweep = {
    "metadata": {
        "raw_days": n_days,
        "raw_points_per_day": n_points,
        "daily_energy_mean_kwh": float(mu_daily),
        "daily_energy_std_kwh": float(sigma_daily),
        "daily_energy_range_kwh": [float(daily_energy.min()), float(daily_energy.max())],
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    },
    "zscore_sweep": zscore_results,
    "sigma_sweep": sigma_results,
    "granularity_comparison": granularity_comparison,
}

with open(os.path.join(LOG_DIR, "cleaning_sweep.json"), "w", encoding="utf-8") as f:
    json.dump(cleaning_sweep, f, ensure_ascii=False, indent=2)
print(f"\n清洗扫描结果已保存: {os.path.join(LOG_DIR, 'cleaning_sweep.json')}")

# ============================================================
# Part 2: 聚类方法参数扫描
# ============================================================
print("\n" + "=" * 70)
print("Part 2: 聚类方法参数扫描")
print("=" * 70)

# 标准化
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X_clean)
print(f"\n输入数据: {n_days_clean} 天 × {n_points} 点 (已 StandardScaler 标准化)")

# ── 2A. K-means k 扫描 ──
print("\n--- 2A. K-means: k 扫描 ---")
print(f"{'k':<6} {'Inertia':<14} {'Silhouette':<12} {'簇大小分布':<30} {'最小簇':<8}")
print("-" * 75)

k_values = list(range(2, 9))
kmeans_results = []

for k in k_values:
    km = KMeans(n_clusters=k, random_state=42, n_init='auto')
    labels = km.fit_predict(X_scaled)

    inertia = km.inertia_
    sil = silhouette_score(X_scaled, labels)

    cluster_sizes = [int((labels == i).sum()) for i in range(k)]
    cluster_sizes.sort()
    size_str = str(cluster_sizes)

    print(f"{k:<6} {inertia:<14.1f} {sil:<12.4f} {size_str:<30} {cluster_sizes[0]:<8}")

    kmeans_results.append({
        "k": k,
        "inertia": float(inertia),
        "silhouette_score": float(sil),
        "cluster_sizes": cluster_sizes,
        "min_cluster_size": cluster_sizes[0],
        "max_cluster_size": cluster_sizes[-1],
    })

# ── 2B. 层次聚类: k × linkage 扫描 ──
print("\n--- 2B. 层次聚类: k × linkage 扫描 ---")
print(f"{'k':<6} {'Linkage':<10} {'Silhouette':<12} {'簇大小分布':<35} {'最小簇':<8}")
print("-" * 75)

linkage_methods = ['ward', 'complete', 'average', 'single']
hierarchical_results = []

for k in k_values:
    for link in linkage_methods:
        try:
            agg = AgglomerativeClustering(n_clusters=k, linkage=link)
            labels = agg.fit_predict(X_scaled)

            sil = silhouette_score(X_scaled, labels)

            cluster_sizes = [int((labels == i).sum()) for i in range(k)]
            cluster_sizes.sort()
            size_str = str(cluster_sizes)
            min_sz = cluster_sizes[0]

            flag = ""
            if min_sz <= 2:
                flag = " [!] 孤簇"
            elif min_sz <= 5:
                flag = " [?] 小簇"

            print(f"{k:<6} {link:<10} {sil:<12.4f} {size_str:<35} {min_sz:<8}{flag}")

            hierarchical_results.append({
                "k": k,
                "linkage": link,
                "silhouette_score": float(sil),
                "cluster_sizes": cluster_sizes,
                "min_cluster_size": min_sz,
                "max_cluster_size": cluster_sizes[-1],
                "has_singleton": min_sz <= 2,
            })
        except Exception as e:
            print(f"{k:<6} {link:<10} ERROR: {str(e)[:40]}")

# 顺便算一下树状图需要的 linkage matrix（Ward）
Z_ward = linkage(X_scaled, method='ward')

# ── 2C. DBSCAN: eps × min_samples 网格扫描 ──
print("\n--- 2C. DBSCAN: eps × min_samples 网格扫描 ---")

# PCA 降维（8 日统计特征 → 3 维 PC，参考原始 pipeline）
daily_features = np.zeros((n_days_clean, 8))
daily_features[:, 0] = X_clean.sum(axis=1)
daily_features[:, 1] = X_clean.max(axis=1)
daily_features[:, 2] = X_clean.mean(axis=1)
daily_features[:, 3] = X_clean.std(axis=1)
daily_features[:, 4] = np.argmax(X_clean, axis=1)
# morning/afternoon ratio
morning = X_clean[:, 24:48].sum(axis=1)
afternoon = X_clean[:, 48:72].sum(axis=1)
daily_features[:, 5] = np.divide(morning, afternoon + 1e-10)
daily_features[:, 6] = pd.DataFrame(X_clean).skew(axis=1).values
daily_features[:, 7] = pd.DataFrame(X_clean).kurtosis(axis=1).values

pca = PCA(n_components=3)
X_pca = pca.fit_transform(StandardScaler().fit_transform(daily_features))
print(f"PCA: 8维日统计特征 → 3维 (解释方差比: {pca.explained_variance_ratio_.round(4)}, 合计={pca.explained_variance_ratio_.sum():.4f})")

is_quick = "--quick" in sys.argv
if is_quick:
    eps_values = np.linspace(0.5, 3.0, 6)
    min_samples_values = [3, 5, 10]
else:
    eps_values = np.linspace(0.3, 5.0, 16)
    min_samples_values = [2, 3, 5, 7, 10, 15]

print(f"扫描: eps {len(eps_values)} 档 × min_samples {len(min_samples_values)} 档 = {len(eps_values)*len(min_samples_values)} 组")
print(f"{'eps':<8} {'min_s':<8} {'簇数':<6} {'噪声%':<8} {'Silhouette':<12} {'簇大小分布'}")
print("-" * 80)

dbscan_results = []
best_combo = None

for eps in eps_values:
    for ms in min_samples_values:
        try:
            db = DBSCAN(eps=eps, min_samples=ms)
            labels = db.fit_predict(X_pca)

            n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
            n_noise = int((labels == -1).sum())
            noise_ratio = n_noise / len(labels)

            sil = None
            cluster_sizes = []
            if n_clusters >= 2 and n_noise < len(labels) * 0.5:
                try:
                    mask = labels != -1
                    sil = silhouette_score(X_pca[mask], labels[mask])
                except:
                    pass
                cluster_sizes = [int((labels == i).sum()) for i in range(n_clusters)]
                cluster_sizes.sort()

            # 筛选"可用"组合
            usable = (2 <= n_clusters <= 8) and (noise_ratio < 0.25)

            print(f"{eps:<8.2f} {ms:<8} {n_clusters:<6} {noise_ratio:<8.3f} {sil if sil else 'N/A':<12} {str(cluster_sizes) if cluster_sizes else 'N/A'}")

            dbscan_results.append({
                "eps": round(float(eps), 4),
                "min_samples": ms,
                "n_clusters": n_clusters,
                "n_noise": n_noise,
                "noise_ratio": round(float(noise_ratio), 4),
                "silhouette_score": round(float(sil), 4) if sil is not None else None,
                "cluster_sizes": cluster_sizes,
                "usable": usable and sil is not None and sil > 0.1,
            })

            if usable and sil is not None and (best_combo is None or sil > best_combo[0]):
                best_combo = (sil, eps, ms, n_clusters, noise_ratio)

        except Exception as e:
            print(f"{eps:<8.2f} {ms:<8} ERROR: {str(e)[:40]}")

if best_combo:
    print(f"\nDBSCAN 最佳可用组合: eps={best_combo[1]:.2f}, min_samples={best_combo[2]}, "
          f"簇数={best_combo[3]}, 噪声={best_combo[4]:.1%}, silhouette={best_combo[0]:.4f}")
else:
    print("\nDBSCAN: 无满足条件(2≤簇数≤8, 噪声<25%, silhouette>0.1)的组合")

# 保存聚类扫描结果
clustering_sweep = {
    "metadata": {
        "n_days": n_days_clean,
        "n_points": n_points,
        "pca_n_components": 3,
        "pca_explained_variance_ratio": [round(float(v), 4) for v in pca.explained_variance_ratio_],
        "pca_total_variance": round(float(pca.explained_variance_ratio_.sum()), 4),
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    },
    "kmeans": kmeans_results,
    "hierarchical": hierarchical_results,
    "dbscan": dbscan_results,
    "dbscan_best": {
        "eps": best_combo[1], "min_samples": best_combo[2],
        "n_clusters": best_combo[3], "noise_ratio": best_combo[4],
        "silhouette_score": best_combo[0],
    } if best_combo else None,
}

with open(os.path.join(LOG_DIR, "clustering_sweep.json"), "w", encoding="utf-8") as f:
    json.dump(clustering_sweep, f, ensure_ascii=False, indent=2)
print(f"\n聚类扫描结果已保存: {os.path.join(LOG_DIR, 'clustering_sweep.json')}")

# ============================================================
# 完成
# ============================================================
print("\n" + "=" * 70)
print("扫描完成！")
print(f"  清洗: {len(zscore_results)} Z-score档 + {len(sigma_results)} 3σ档")
print(f"  聚类: {len(kmeans_results)} K-means + {len(hierarchical_results)} 层次 + {len(dbscan_results)} DBSCAN")
print(f"  结果: {os.path.join(LOG_DIR, 'cleaning_sweep.json')}")
print(f"        {os.path.join(LOG_DIR, 'clustering_sweep.json')}")
print("=" * 70)
