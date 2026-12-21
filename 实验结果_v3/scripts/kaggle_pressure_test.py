import pandas as pd
import numpy as np
import os, sys, json, time, gc
import warnings
warnings.filterwarnings('ignore')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bilevel_solver_v3_aging import run_optimization as run_ga

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
KAGGLE_DIR = os.path.join(OUTPUT_DIR, "kaggle_test")
os.makedirs(KAGGLE_DIR, exist_ok=True)

PV_CAPACITY_KW = 80
LOAD_BASE_KW = 20

def generate_synthetic_kaggle_data(region_name, pv_profile_type, n_days=365, seed=42):
    np.random.seed(seed)
    hours = np.arange(24)
    
    if pv_profile_type == "high_irradiance":
        pv_curve = PV_CAPACITY_KW * np.sin(np.pi * (hours - 6) / 12)
        pv_curve = np.maximum(pv_curve, 0)
        pv_curve *= (0.7 + 0.3 * np.random.rand(n_days, 1)[:, np.newaxis] if False else 1)
        daily_noise = 0.6 + 0.4 * np.random.rand(n_days)
    elif pv_profile_type == "low_irradiance":
        pv_curve = PV_CAPACITY_KW * 0.5 * np.sin(np.pi * (hours - 7) / 10)
        pv_curve = np.maximum(pv_curve, 0)
        daily_noise = 0.4 + 0.4 * np.random.rand(n_days)
    elif pv_profile_type == "variable":
        pv_curve = PV_CAPACITY_KW * 0.7 * np.sin(np.pi * (hours - 6.5) / 11)
        pv_curve = np.maximum(pv_curve, 0)
        daily_noise = 0.3 + 0.7 * np.random.rand(n_days)
    else:
        pv_curve = PV_CAPACITY_KW * 0.6 * np.sin(np.pi * (hours - 6) / 12)
        pv_curve = np.maximum(pv_curve, 0)
        daily_noise = 0.5 + 0.5 * np.random.rand(n_days)

    load_curve = np.zeros(24)
    for h in hours:
        if 0 <= h < 6:
            load_curve[h] = 0.6
        elif 6 <= h < 9:
            load_curve[h] = 0.6 + 0.4 * (h - 6) / 3
        elif 9 <= h < 12:
            load_curve[h] = 1.0
        elif 12 <= h < 14:
            load_curve[h] = 0.85
        elif 14 <= h < 18:
            load_curve[h] = 0.9 + 0.1 * (h - 14) / 4
        elif 18 <= h < 21:
            load_curve[h] = 1.0
        elif 21 <= h < 23:
            load_curve[h] = 0.8 - 0.2 * (h - 21) / 2
        else:
            load_curve[h] = 0.6
    load_curve *= LOAD_BASE_KW

    pv_data = []
    load_data = []
    dates = pd.date_range("2024-01-01", periods=n_days, freq="D")
    
    for d in range(n_days):
        pv_day = pv_curve * daily_noise[d]
        pv_day += np.random.normal(0, 10, 24)
        pv_day = np.maximum(pv_day, 0)
        
        load_day = load_curve * (0.85 + 0.15 * np.random.rand())
        load_day += np.random.normal(0, 20, 24)
        load_day = np.maximum(load_day, 0)
        
        pv_data.append(pv_day)
        load_data.append(load_day)

    pv_df = pd.DataFrame(pv_data, index=dates)
    load_df = pd.DataFrame(load_data, index=dates)
    
    return pv_df, load_df


def process_and_optimize(region_name, pv_profile_type, method_name="kmeans"):
    region_dir = os.path.join(KAGGLE_DIR, f"{region_name}_{method_name}")
    os.makedirs(region_dir, exist_ok=True)
    
    result_file = os.path.join(region_dir, "optimization_results.txt")
    if os.path.exists(result_file):
        print(f"[SKIP] {region_name}+{method_name} already completed")
        with open(result_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("LCC:"):
                    existing_lcc = float(line.split(":")[1].replace(",", "").strip())
                    print(f"  Existing LCC: {existing_lcc:,.2f}")
        return {"region": region_name, "method": method_name, "status": "skipped"}

    print(f"\n{'='*70}")
    print(f"  Kaggle Pressure Test: {region_name} ({pv_profile_type}) + {method_name}")
    print(f"{'='*70}")

    pv_df, load_df = generate_synthetic_kaggle_data(region_name, pv_profile_type)
    
    pv_daily = pv_df.values
    load_daily = load_df.values
    
    n_days = pv_daily.shape[0]
    print(f"Generated {n_days} days of synthetic data")
    print(f"  PV: mean={pv_daily.mean():.1f}kWh/day, std={pv_daily.std():.1f}")
    print(f"  Load: mean={load_daily.mean():.1f}kWh/day, std={load_daily.std():.1f}")

    pv_means = pv_daily.mean(axis=1)
    pv_stds = pv_daily.std(axis=1)
    pv_z_mean = np.abs((pv_means - pv_means.mean()) / (pv_stds.mean() + 1e-10))
    pv_z_std = np.abs((pv_stds - pv_stds.mean()) / (pv_stds.std() + 1e-10))
    
    outlier_mask = (pv_z_mean > 3.5) | (pv_z_std > 3.5)
    clean_pv = pv_daily[~outlier_mask]
    clean_load = load_daily[~outlier_mask]
    print(f"Z-score cleaning: {n_days} -> {clean_pv.shape[0]} days (removed {outlier_mask.sum()})")

    from sklearn.cluster import KMeans, AgglomerativeClustering, DBSCAN
    from sklearn.preprocessing import StandardScaler
    
    scaler = StandardScaler()
    X_pv = scaler.fit_transform(clean_pv)
    
    if method_name == "kmeans":
        n_clusters = 3
        clusterer = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        labels = clusterer.fit_predict(X_pv)
    elif method_name == "hierarchical":
        n_clusters = 3
        clusterer = AgglomerativeClustering(n_clusters=n_clusters, linkage='ward')
        labels = clusterer.fit_predict(X_pv)
    elif method_name == "dbscan":
        from sklearn.neighbors import NearestNeighbors
        nn = NearestNeighbors(n_neighbors=5)
        nn.fit(X_pv)
        distances, _ = nn.kneighbors(X_pv)
        k_dist = np.sort(distances[:, -1])
        eps = np.median(k_dist) * 0.8
        clusterer = DBSCAN(eps=eps, min_samples=5)
        labels = clusterer.fit_predict(X_pv)
        n_clusters = len(set(labels) - {-1})
        if n_clusters < 2:
            eps *= 1.5
            clusterer = DBSCAN(eps=eps, min_samples=3)
            labels = clusterer.fit_predict(X_pv)
            n_clusters = len(set(labels) - {-1})
        print(f"DBSCAN: eps={eps:.2f}, n_clusters={n_clusters}")
    else:
        raise ValueError(f"Unknown method: {method_name}")

    unique_labels = sorted(set(labels) - {-1}) if -1 in labels else sorted(set(labels))
    n_clusters = len(unique_labels)
    print(f"Clustering: {n_clusters} clusters found")

    typical_pv = {}
    typical_load = {}
    weights = {}
    
    for i, label in enumerate(unique_labels):
        mask = labels == label
        cluster_pv = clean_pv[mask]
        cluster_load = clean_load[mask]
        
        typical_pv[i] = cluster_pv.mean(axis=0)
        typical_load[i] = cluster_load.mean(axis=0)
        weights[i] = mask.sum() / len(labels)
    
    print(f"Weights: {weights}")

    pv_csv = os.path.join(region_dir, "typical_pv.csv")
    load_csv = os.path.join(region_dir, "typical_load.csv")
    
    pv_out = pd.DataFrame(typical_pv)
    load_out = pd.DataFrame(typical_load)
    
    pv_interp = {}
    load_interp = {}
    for i in typical_pv:
        pv_24 = typical_pv[i]
        load_24 = typical_load[i]
        pv_96 = np.interp(np.linspace(0, 23, 96), np.arange(24), pv_24)
        load_96 = np.interp(np.linspace(0, 23, 96), np.arange(24), load_24)
        pv_interp[i] = pv_96
        load_interp[i] = load_96
    
    pv_out = pd.DataFrame(pv_interp).T
    load_out = pd.DataFrame(load_interp).T
    pv_out.to_csv(pv_csv, index=False)
    load_out.to_csv(load_csv, index=False)
    
    weights_file = os.path.join(region_dir, "weights.json")
    with open(weights_file, "w") as f:
        json.dump({str(k): v for k, v in weights.items()}, f)

    print(f"\nStarting GA optimization (Pop=20, Gen=15)...")
    t0 = time.time()
    try:
        result = run_ga(
            method_name=method_name,
            pv_csv=pv_csv, load_csv=load_csv, weights=weights,
            output_dir=region_dir,
            population_size=20, generations=15,
            carbon_budget_daily=500,
            use_dynamic_lifespan=True,
        )
        elapsed = time.time() - t0
        
        with open(result_file, "w", encoding="utf-8") as f:
            f.write(f"Region: {region_name}\n")
            f.write(f"PV Profile: {pv_profile_type}\n")
            f.write(f"Method: {method_name}\n")
            f.write(f"LCC: {result['lcc']:,.2f}\n")
            f.write(f"LER: {result['weighted_ler']*100:.4f}%\n")
            f.write(f"Grid: {result['p_grid_max']:.1f}kW\n")
            f.write(f"Time: {elapsed:.1f}s ({elapsed/60:.1f}min)\n\n")
            
            f.write(f"{'ESS':<16} {'E(kWh)':>12} {'P(kW)':>12}\n")
            f.write("-" * 42 + "\n")
            for ess in result.get("e_cap", {}):
                e = result["e_cap"][ess]
                p = result["p_cap"][ess]
                if e > 0 or p > 0:
                    f.write(f"{ess:<16} {e:>12.2f} {p:>12.2f}\n")
            f.write(f"{'Grid':<16} {'':>12} {result['p_grid_max']:>12.2f}\n")

        print(f"Done: LCC={result['lcc']:,.2f}, LER={result['weighted_ler']*100:.4f}%, "
              f"Grid={result['p_grid_max']:.1f}kW, Time={elapsed/60:.1f}min")
        
        return {
            "region": region_name, "method": method_name, "status": "completed",
            "lcc": result["lcc"], "ler": result["weighted_ler"],
            "grid": result["p_grid_max"], "time_s": elapsed,
            "e_cap": result["e_cap"], "p_cap": result["p_cap"],
        }
    except Exception as e:
        print(f"[ERROR] {region_name}+{method_name}: {e}")
        import traceback
        traceback.print_exc()
        return {"region": region_name, "method": method_name, "status": "failed", "error": str(e)}
    finally:
        gc.collect()


regions = [
    {"name": "Desert", "pv_type": "high_irradiance", "desc": "沙漠高辐照区"},
    {"name": "Nordic", "pv_type": "low_irradiance", "desc": "北欧低辐照区"},
    {"name": "Monsoon", "pv_type": "variable", "desc": "季风多变区"},
]

methods = [
    {"name": "kmeans", "label": "K-means"},
    {"name": "hierarchical", "label": "Hierarchical"},
]

all_results = []

for region in regions:
    for method in methods:
        r = process_and_optimize(region["name"], region["pv_type"], method["name"])
        all_results.append(r)

print(f"\n{'='*80}")
print("  Kaggle Pressure Test Summary")
print(f"{'='*80}")

print(f"\n{'Region':<12} {'Method':<14} {'LCC(万元)':>12} {'LER(%)':>10} {'Grid(kW)':>10} {'Status':>10}")
print("-" * 70)
for r in all_results:
    if r["status"] == "completed":
        print(f"{r['region']:<12} {r['method']:<14} {r['lcc']/10000:>12,.2f} "
              f"{r['ler']*100:>10.4f} {r['grid']:>10.1f} {r['status']:>10}")
    else:
        print(f"{r['region']:<12} {r['method']:<14} {'N/A':>12} {'N/A':>10} {'N/A':>10} {r['status']:>10}")

print(f"\n--- Cross-Region Robustness ---")
for method in methods:
    method_results = [r for r in all_results if r["method"] == method["name"] and r["status"] == "completed"]
    if len(method_results) >= 2:
        lccs = [r["lcc"] for r in method_results]
        lcc_range = max(lccs) - min(lccs)
        lcc_cv = np.std(lccs) / np.mean(lccs) * 100
        print(f"  {method['label']}: LCC range={lcc_range/10000:,.2f}万元, CV={lcc_cv:.1f}%")

with open(os.path.join(KAGGLE_DIR, "pressure_test_summary.json"), "w", encoding="utf-8") as f:
    json.dump({"results": all_results}, f, indent=2, ensure_ascii=False, default=str)

print(f"\nSaved: pressure_test_summary.json")
