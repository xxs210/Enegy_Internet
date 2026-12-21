"""
独立聚类脚本 — 清洗后数据 → 三种聚类 → 完整 JSON 输出
不依赖 data_processor_v2.py, 可单独运行
"""
import pandas as pd, numpy as np, json, os, time, warnings
warnings.filterwarnings('ignore')

from sklearn.cluster import KMeans, AgglomerativeClustering, DBSCAN
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.neighbors import NearestNeighbors
from scipy.stats import skew, kurtosis

DATA_DIR = r"D:\能源互联网综合实验"
OUTPUT_DIR = r"D:\能源互联网综合实验\实验结果_v3\06_数据"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ============================================================
# Step 1: Load cleaned data
# ============================================================
print("Loading Z-score cleaned data...")
df = pd.read_csv(os.path.join(OUTPUT_DIR, "Cleaned_Data_Zscore.csv"))
df['Date'] = pd.to_datetime(df['接收时间']).dt.date
df['Time_idx'] = df.groupby('Date').cumcount()

pv_wide = df.pivot(index='Date', columns='Time_idx', values='fact_power')
X_pv = pv_wide.values                    # (395天, 96)
dates = pv_wide.index.tolist()
n_days = X_pv.shape[0]
print(f"  Loaded: {n_days} days × 96 points")

# Also generate load (same logic as original)
max_pv = X_pv.max()
load_scale = 0.7
base_load = np.array([0.1,0.08,0.07,0.06,0.06,0.08,0.15,0.3,0.5,0.6,0.55,0.5,
                      0.45,0.4,0.45,0.5,0.6,0.7,0.8,0.9,0.85,0.7,0.5,0.3]) * max_pv * load_scale
load_96 = np.interp(np.linspace(0, 23.75, 96), np.linspace(0, 23.75, 24), base_load)
np.random.seed(42)
X_load = np.zeros_like(X_pv)
for i in range(n_days):
    X_load[i] = load_96 * np.random.normal(1, 0.05, 96)

# Standardize for K-means and hierarchical
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X_pv)

# Daily energy per day
daily_energy = X_pv.sum(axis=1) * 0.25  # kWh

# ============================================================
# Step 2: K-means (k=3)
# ============================================================
print("\n=== K-means (k=3) ===")
t0 = time.time()
km = KMeans(n_clusters=3, random_state=42, n_init='auto')
labels_km = km.fit_predict(X_scaled)
t_km = time.time() - t0

km_centers = {}; km_sizes = {}; km_weights = {}; km_daily_e = {}
for c in range(3):
    mask = labels_km == c
    km_sizes[int(c)] = int(mask.sum())
    km_weights[str(c)] = float(mask.sum() / n_days)
    km_centers[str(c)] = [round(float(v), 3) for v in scaler.inverse_transform(km.cluster_centers_)[c]]
    km_daily_e[str(c)] = round(float(daily_energy[mask].mean()), 1)

# Sort by daily energy
km_order = sorted(range(3), key=lambda i: km_daily_e[str(i)])
km_sil = silhouette_score(X_scaled, labels_km)

print(f"  Sizes: {km_sizes}")
print(f"  Weights: {km_weights}")
print(f"  Mean daily energy: {km_daily_e}")
print(f"  Silhouette: {km_sil:.4f}")
print(f"  Time: {t_km:.2f}s")

# ============================================================
# Step 3: Hierarchical (Ward, k=3)
# ============================================================
print("\n=== Hierarchical (Ward, k=3) ===")
t0 = time.time()
hc = AgglomerativeClustering(n_clusters=3, linkage='ward')
labels_hc = hc.fit_predict(X_scaled)
t_hc = time.time() - t0

# Compute centers manually
hc_centers_arr = np.zeros((3, 96))
for c in range(3):
    hc_centers_arr[c] = X_pv[labels_hc == c].mean(axis=0)

hc_sizes = {}; hc_weights = {}; hc_daily_e = {}
for c in range(3):
    mask = labels_hc == c
    hc_sizes[int(c)] = int(mask.sum())
    hc_weights[str(c)] = float(mask.sum() / n_days)
    hc_daily_e[str(c)] = round(float(daily_energy[mask].mean()), 1)

# Sort by daily energy
hc_order = sorted(range(3), key=lambda i: hc_daily_e[str(i)])
hc_sil = silhouette_score(X_scaled, labels_hc)

print(f"  Sizes: {hc_sizes}")
print(f"  Weights: {hc_weights}")
print(f"  Mean daily energy: {hc_daily_e}")
print(f"  Silhouette: {hc_sil:.4f}")
print(f"  Time: {t_hc:.2f}s")

# ============================================================
# Step 4: DBSCAN (feature → PCA → density)
# ============================================================
print("\n=== DBSCAN (PCA + density) ===")

# Extract 8 daily features
feat = np.zeros((n_days, 8))
feat[:,0] = X_pv.sum(axis=1)
feat[:,1] = X_pv.max(axis=1)
feat[:,2] = X_pv.mean(axis=1)
feat[:,3] = X_pv.std(axis=1)
feat[:,4] = np.argmax(X_pv, axis=1)
morning = X_pv[:,24:48].sum(axis=1)
afternoon = X_pv[:,48:72].sum(axis=1)
feat[:,5] = np.where(afternoon>0, morning/(afternoon+1e-10), 0)
feat[:,6] = np.array([skew(X_pv[i]) if X_pv[i].std()>0 else 0 for i in range(n_days)])
feat[:,7] = np.array([kurtosis(X_pv[i]) if X_pv[i].std()>0 else 0 for i in range(n_days)])
feat = np.nan_to_num(feat, nan=0.0, posinf=0.0, neginf=0.0)

feat_scaler = StandardScaler()
X_feat = feat_scaler.fit_transform(feat)
pca = PCA(n_components=3)
X_pca = pca.fit_transform(X_feat)
print(f"  PCA explained variance: {pca.explained_variance_ratio_}, total: {pca.explained_variance_ratio_.sum():.1%}")

# Parameter search
t0 = time.time()
eps_candidates = [0.5,0.8,1.0,1.2,1.5,1.8,2.0,2.5,3.0]
min_s_candidates = [3,5,7]
best_config = None
best_score = -1

for eps in eps_candidates:
    for min_s in min_s_candidates:
        db = DBSCAN(eps=eps, min_samples=min_s)
        lb = db.fit_predict(X_pca)
        n_c = len(set(lb)) - (1 if -1 in lb else 0)
        n_noise = (lb == -1).sum()
        ratio = n_noise / len(lb)
        if n_c >= 2 and n_c <= 8 and ratio < 0.25:
            score = n_c * 10 - ratio * 100
            if abs(n_c - 3) <= 1:
                score += 50
            if score > best_score:
                best_score = score
                best_config = (eps, min_s, n_c, n_noise, lb.copy())

if best_config is None:
    eps_final, min_s_final = 1.5, 5
    db = DBSCAN(eps=1.5, min_samples=5)
    labels_db = db.fit_predict(X_pca)
    n_clusters_db = len(set(labels_db)) - (1 if -1 in labels_db else 0)
    n_noise = (labels_db == -1).sum()
else:
    eps_final, min_s_final, n_clusters_db, n_noise, labels_db = best_config

noise_mask = labels_db == -1

# Get actual unique cluster labels (may not be sequential 0,1,2...)
db_unique_labels = sorted(set(labels_db) - {-1})
n_clusters_db = len(db_unique_labels)

# Compute centers using actual labels
db_centers_arr = {}
db_sizes = {}
for c in db_unique_labels:
    mask = labels_db == c
    db_centers_arr[c] = X_pv[mask].mean(axis=0)
    db_sizes[int(c)] = int(mask.sum())

# Weights: distribute noise proportionally
total_valid = n_days - n_noise
db_weights = {}
for c in db_unique_labels:
    db_weights[str(c)] = float(db_sizes[c] / n_days)
if n_noise > 0 and total_valid > 0:
    noise_w = n_noise / n_days
    for c in db_unique_labels:
        db_weights[str(c)] += noise_w * (db_sizes[c] / total_valid)

db_daily_e = {}
for c in db_unique_labels:
    mask = labels_db == c
    db_daily_e[str(c)] = round(float(daily_energy[mask].mean()), 1)

# Sort by daily energy
db_order = sorted(db_unique_labels, key=lambda c: db_daily_e[str(c)])
t_db = time.time() - t0

# Silhouette (exclude noise points)
valid_idx = ~noise_mask
if valid_idx.sum() > 1 and n_clusters_db > 1:
    db_sil = silhouette_score(X_scaled[valid_idx], labels_db[valid_idx])
else:
    db_sil = -999

print(f"  eps={eps_final}, min_samples={min_s_final}, clusters={n_clusters_db}, noise={n_noise}")
print(f"  Sizes: {db_sizes}")
print(f"  Weights: {db_weights}")
print(f"  Mean daily energy: {db_daily_e}")
print(f"  Silhouette (ex-noise): {db_sil:.4f}")
print(f"  Time: {t_db:.2f}s")

# ============================================================
# Step 5: Save typical day CSVs (sorted by daily energy)
# ============================================================
# K-means sorted
km_pv_sorted = np.array([scaler.inverse_transform(km.cluster_centers_)[c] for c in km_order])
km_load_sorted = np.array([X_load[labels_km == c].mean(axis=0) for c in km_order])
pd.DataFrame(km_pv_sorted).to_csv(os.path.join(OUTPUT_DIR, "typical_pv_kmeans.csv"), index=False)
pd.DataFrame(km_load_sorted).to_csv(os.path.join(OUTPUT_DIR, "typical_load_kmeans.csv"), index=False)

# Hierarchical sorted
hc_pv_sorted = np.array([hc_centers_arr[c] for c in hc_order])
hc_load_sorted = np.array([X_load[labels_hc == c].mean(axis=0) for c in hc_order])
pd.DataFrame(hc_pv_sorted).to_csv(os.path.join(OUTPUT_DIR, "typical_pv_hierarchical.csv"), index=False)
pd.DataFrame(hc_load_sorted).to_csv(os.path.join(OUTPUT_DIR, "typical_load_hierarchical.csv"), index=False)

# DBSCAN sorted
db_pv_sorted = np.array([db_centers_arr[c] for c in db_order])
db_load_sorted = np.array([X_load[labels_db == c].mean(axis=0) for c in db_order])
pd.DataFrame(db_pv_sorted).to_csv(os.path.join(OUTPUT_DIR, "typical_pv_dbscan.csv"), index=False)
pd.DataFrame(db_load_sorted).to_csv(os.path.join(OUTPUT_DIR, "typical_load_dbscan.csv"), index=False)

print("\nTypical day CSVs saved.")

# ============================================================
# Step 6: Build comprehensive JSON
# ============================================================
result = {
    "meta": {
        "n_days_total": n_days,
        "time_step_hours": 0.25,
        "points_per_day": 96,
        "date_range": [str(dates[0]), str(dates[-1])],
        "pv_peak_kw": round(float(max_pv), 1),
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    },
    "daily_energy_stats": {
        "min_kwh": round(float(daily_energy.min()), 1),
        "p5_kwh": round(float(np.percentile(daily_energy, 5)), 1),
        "p25_kwh": round(float(np.percentile(daily_energy, 25)), 1),
        "median_kwh": round(float(np.median(daily_energy)), 1),
        "p75_kwh": round(float(np.percentile(daily_energy, 75)), 1),
        "p95_kwh": round(float(np.percentile(daily_energy, 95)), 1),
        "max_kwh": round(float(daily_energy.max()), 1),
        "mean_kwh": round(float(daily_energy.mean()), 1),
    },
    "kmeans": {
        "params": {"n_clusters": 3, "random_state": 42},
        "silhouette_score": round(float(km_sil), 4),
        "time_seconds": round(t_km, 2),
        "clusters": {},
    },
    "hierarchical": {
        "params": {"n_clusters": 3, "linkage": "ward"},
        "silhouette_score": round(float(hc_sil), 4),
        "time_seconds": round(t_hc, 2),
        "clusters": {},
    },
    "dbscan": {
        "params": {"eps": float(eps_final), "min_samples": int(min_s_final)},
        "pca_explained_variance": [round(float(v), 4) for v in pca.explained_variance_ratio_],
        "pca_total_variance": round(float(pca.explained_variance_ratio_.sum()), 4),
        "silhouette_score_ex_noise": round(float(db_sil), 4),
        "n_noise_points": int(n_noise),
        "time_seconds": round(t_db, 2),
        "clusters": {},
    },
}

# Fill k-means clusters (sorted order)
for new_i, old_i in enumerate(km_order):
    mask = labels_km == old_i
    cluster_dates = [str(dates[j]) for j in range(n_days) if mask[j]]
    result["kmeans"]["clusters"][str(new_i)] = {
        "original_index": int(old_i),
        "size": int(mask.sum()),
        "weight": round(float(mask.sum() / n_days), 6),
        "mean_daily_energy_kwh": round(float(daily_energy[mask].mean()), 1),
        "min_daily_energy_kwh": round(float(daily_energy[mask].min()), 1),
        "max_daily_energy_kwh": round(float(daily_energy[mask].max()), 1),
        "n_dates": len(cluster_dates),
        "sample_dates": cluster_dates[:5],  # first 5 dates as samples
    }

# Fill hierarchical clusters (sorted order)
for new_i, old_i in enumerate(hc_order):
    mask = labels_hc == old_i
    cluster_dates = [str(dates[j]) for j in range(n_days) if mask[j]]
    result["hierarchical"]["clusters"][str(new_i)] = {
        "original_index": int(old_i),
        "size": int(mask.sum()),
        "weight": round(float(mask.sum() / n_days), 6),
        "mean_daily_energy_kwh": round(float(daily_energy[mask].mean()), 1),
        "min_daily_energy_kwh": round(float(daily_energy[mask].min()), 1),
        "max_daily_energy_kwh": round(float(daily_energy[mask].max()), 1),
        "n_dates": len(cluster_dates),
        "sample_dates": cluster_dates[:5],
    }

# Fill DBSCAN clusters (sorted order)
for new_i, old_i in enumerate(db_order):
    mask = labels_db == old_i
    cluster_dates = [str(dates[j]) for j in range(n_days) if mask[j]]
    result["dbscan"]["clusters"][str(new_i)] = {
        "original_index": int(old_i),
        "size": int(mask.sum()),
        "weight": round(db_weights[str(old_i)], 6),
        "mean_daily_energy_kwh": round(float(daily_energy[mask].mean()), 1),
        "min_daily_energy_kwh": round(float(daily_energy[mask].min()), 1),
        "max_daily_energy_kwh": round(float(daily_energy[mask].max()), 1),
        "n_dates": len(cluster_dates),
        "sample_dates": cluster_dates[:5],
    }

# Also save a summary comparison
result["comparison_summary"] = {
    "kmeans": {
        "n_clusters": 3,
        "weights": {str(k): v for k, v in km_weights.items()},
        "mean_daily_energy": km_daily_e,
        "silhouette": round(float(km_sil), 4),
    },
    "hierarchical": {
        "n_clusters": 3,
        "weights": {str(k): v for k, v in hc_weights.items()},
        "mean_daily_energy": hc_daily_e,
        "silhouette": round(float(hc_sil), 4),
    },
    "dbscan": {
        "n_clusters": n_clusters_db,
        "weights": {str(k): v for k, v in db_weights.items()},
        "mean_daily_energy": db_daily_e,
        "silhouette": round(float(db_sil), 4),
    },
}

# Save
json_path = os.path.join(OUTPUT_DIR, "clustering_results_full.json")
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(result, f, indent=2, ensure_ascii=False)
print(f"\nFull results saved: {json_path}")

# Also save the simple weights file (backward compatible)
weights_simple = {
    "kmeans": {str(k): v for k, v in km_weights.items()},
    "hierarchical": {str(k): v for k, v in hc_weights.items()},
    "dbscan": {str(k): v for k, v in db_weights.items()},
    "dbscan_n_clusters": n_clusters_db,
    "dbscan_eps": eps_final,
    "dbscan_min_samples": min_s_final,
}
with open(os.path.join(OUTPUT_DIR, "clustering_weights.json"), "w", encoding="utf-8") as f:
    json.dump(weights_simple, f, indent=2, ensure_ascii=False)
print(f"Weights saved: clustering_weights.json")
print("\nDone.")
