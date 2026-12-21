import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_comparison import run_optimization, ESS_TYPE_LIST, ESS_TYPES
import json

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = OUTPUT_DIR

with open(os.path.join(DATA_DIR, "clustering_weights.json"), "r") as f:
    weights_data = json.load(f)

methods_to_run = [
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

all_results = []

for method in methods_to_run:
    result = run_optimization(
        method_name=method["name"],
        pv_csv=method["pv_csv"],
        load_csv=method["load_csv"],
        weights=method["weights"],
        output_dir=OUTPUT_DIR,
        population_size=30,
        generations=20,
    )
    all_results.append(result)

print("\n" + "=" * 70)
print("  层次聚类 & DBSCAN 优化结果")
print("=" * 70)

for r in all_results:
    print(f"\n--- {r['method']} ---")
    print(f"LCC: {r['lcc']:,.2f} 元")
    print(f"加权LER: {r['weighted_ler']*100:.4f}%")
    for td, ler in r["per_day_ler"].items():
        print(f"  典型日{td} LER: {ler*100:.4f}% (权重={r['weights'].get(td, 0):.3f})")

with open(os.path.join(OUTPUT_DIR, "comparison_results_partial.json"), "w", encoding="utf-8") as f:
    json.dump({"methods": [{
        "name": r["method"],
        "lcc": r["lcc"],
        "weighted_ler": r["weighted_ler"],
        "per_day_ler": r["per_day_ler"],
        "e_cap": r["e_cap"],
        "p_cap": r["p_cap"],
        "cost_breakdown": r["cost_breakdown"],
        "num_typical_days": r["num_typical_days"],
    } for r in all_results]}, f, indent=2, ensure_ascii=False, default=str)

print("\n部分结果已保存: comparison_results_partial.json")
