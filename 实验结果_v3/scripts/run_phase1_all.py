import sys
import os
import json
import time
import gc

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bilevel_solver_v3 import run_optimization

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = OUTPUT_DIR

with open(os.path.join(DATA_DIR, "clustering_weights.json"), "r") as f:
    weights_data = json.load(f)

methods = [
    {
        "name": "K-means",
        "pv_csv": os.path.join(DATA_DIR, "typical_pv_kmeans.csv"),
        "load_csv": os.path.join(DATA_DIR, "typical_load_kmeans.csv"),
        "weights": {int(k): v for k, v in weights_data["kmeans"].items()},
    },
    {
        "name": "Hierarchical",
        "pv_csv": os.path.join(DATA_DIR, "typical_pv_hierarchical.csv"),
        "load_csv": os.path.join(DATA_DIR, "typical_load_hierarchical.csv"),
        "weights": {int(k): v for k, v in weights_data["hierarchical"].items()},
    },
    {
        "name": "DBSCAN",
        "pv_csv": os.path.join(DATA_DIR, "typical_pv_dbscan.csv"),
        "load_csv": os.path.join(DATA_DIR, "typical_load_dbscan.csv"),
        "weights": {int(k): v for k, v in weights_data["dbscan"].items()},
    },
]

POPULATION_SIZE = 40
GENERATIONS = 30

all_results = []
for method in methods:
    method_dir = os.path.join(OUTPUT_DIR, method["name"])
    result_file = os.path.join(method_dir, "optimization_results.txt")

    if os.path.exists(result_file):
        print(f"\n[SKIP] {method['name']} already completed, loading existing result...")
        all_results.append({"method": method["name"], "status": "loaded_from_file"})
        continue

    if not os.path.exists(method["pv_csv"]):
        print(f"[SKIP] {method['name']}: data file not found")
        continue

    print(f"\n{'='*70}")
    print(f"  Running: {method['name']} (Pop={POPULATION_SIZE}, Gen={GENERATIONS})")
    print(f"{'='*70}")

    try:
        result = run_optimization(
            method_name=method["name"],
            pv_csv=method["pv_csv"],
            load_csv=method["load_csv"],
            weights=method["weights"],
            output_dir=OUTPUT_DIR,
            population_size=POPULATION_SIZE,
            generations=GENERATIONS,
        )
        all_results.append(result)
        print(f"[DONE] {method['name']} completed successfully!")
    except Exception as e:
        print(f"[ERROR] {method['name']} failed: {e}")
        all_results.append({"method": method["name"], "status": "failed", "error": str(e)})

    gc.collect()

print("\n" + "=" * 70)
print("  Phase1 - Grid Interaction: Cross-method Comparison")
print("=" * 70)

valid_results = [r for r in all_results if "lcc" in r]

if valid_results:
    print(f"\n{'Method':<16} {'LCC':>14} {'LER':>10} {'GridMax':>10}")
    print("-" * 54)
    for r in valid_results:
        print(f"{r['method']:<16} {r['lcc']:>14,.2f} {r['weighted_ler'] * 100:>9.4f}% "
              f"{r['p_grid_max']:>10.1f}")

    print(f"\n{'Method':<16} {'LFP':>10} {'VRB':>10} {'H2':>10} {'SC':>10} {'FW':>10} {'Grid':>10}")
    print("-" * 78)
    for r in valid_results:
        from bilevel_solver_v3 import ESS_TYPE_LIST
        vals = [r["e_cap"].get(ess, 0) for ess in ESS_TYPE_LIST]
        print(f"{r['method']:<16} " + " ".join(f"{v:>10.1f}" for v in vals) +
              f" {r['p_grid_max']:>10.1f}")

    comparison = {"phase": "1_grid_interaction", "methods": []}
    for r in valid_results:
        comparison["methods"].append({
            "name": r["method"],
            "lcc": r["lcc"],
            "weighted_ler": r["weighted_ler"],
            "per_day_ler": r["per_day_ler"],
            "e_cap": r["e_cap"],
            "p_cap": r["p_cap"],
            "p_grid_max": r["p_grid_max"],
            "cost_breakdown": r["cost_breakdown"],
            "total_time": r["total_time"],
        })

    with open(os.path.join(OUTPUT_DIR, "phase1_comparison.json"), "w", encoding="utf-8") as f:
        json.dump(comparison, f, indent=2, ensure_ascii=False, default=str)
    print(f"\nResults saved: phase1_comparison.json")
else:
    print("\nNo valid results to compare!")

print("\nAll methods processed.")
