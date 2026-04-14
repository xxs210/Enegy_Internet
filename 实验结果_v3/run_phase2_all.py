import sys
import os
import json
import time
import gc

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bilevel_solver_v3_carbon import run_optimization

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = OUTPUT_DIR

with open(os.path.join(DATA_DIR, "clustering_weights.json"), "r") as f:
    weights_data = json.load(f)

methods = [
    {"name": "K-means", "key": "kmeans"},
    {"name": "Hierarchical", "key": "hierarchical"},
    {"name": "DBSCAN", "key": "dbscan"},
]

carbon_budgets = [None, 800, 500, 300]

all_results = []

for cb in carbon_budgets:
    cb_label = f"CB={cb:.0f}" if cb else "NoCB"
    print(f"\n{'#'*70}")
    print(f"#  Carbon Budget Scenario: {cb_label}")
    print(f"{'#'*70}")

    for method_info in methods:
        pv_csv = os.path.join(DATA_DIR, f"typical_pv_{method_info['key']}.csv")
        load_csv = os.path.join(DATA_DIR, f"typical_load_{method_info['key']}.csv")
        weights = {int(k): v for k, v in weights_data[method_info["key"]].items()}

        method_dir = os.path.join(OUTPUT_DIR, method_info["name"])
        suffix = f"_cb{cb:.0f}" if cb else "_nocb"
        result_file = os.path.join(method_dir, f"phase2_results{suffix}.txt")

        if os.path.exists(result_file):
            print(f"[SKIP] {method_info['name']} + {cb_label} already completed")
            continue

        if not os.path.exists(pv_csv):
            print(f"Skip {method_info['name']}: data file not found")
            continue

        try:
            result = run_optimization(
                method_name=method_info["name"],
                pv_csv=pv_csv,
                load_csv=load_csv,
                weights=weights,
                output_dir=OUTPUT_DIR,
                population_size=20,
                generations=20,
                carbon_budget_daily=cb,
            )
            all_results.append(result)
        except Exception as e:
            print(f"[ERROR] {method_info['name']} + {cb_label} failed: {e}")

        gc.collect()

print("\n" + "=" * 80)
print("  Phase2 - Carbon Constraint: Cross-scenario Comparison")
print("=" * 80)

print(f"\n{'Scenario':<14} {'Method':<14} {'LCC':>14} {'LER':>10} {'GridMax':>10} {'CO2(t/yr)':>10}")
print("-" * 76)
for r in all_results:
    cb_label = f"CB={r['carbon_budget_daily']:.0f}" if r['carbon_budget_daily'] else "NoCB"
    cb = r["cost_breakdown"]
    print(f"{cb_label:<14} {r['method']:<14} {r['lcc']:>14,.2f} {r['weighted_ler'] * 100:>9.4f}% "
          f"{r['p_grid_max']:>10.1f} "
          f"{cb['annual_carbon_tons']:>10.1f}")

comparison = {"phase": "2_carbon_constraint", "scenarios": []}
for r in all_results:
    comparison["scenarios"].append({
        "carbon_budget_daily": r["carbon_budget_daily"],
        "method": r["method"],
        "lcc": r["lcc"],
        "weighted_ler": r["weighted_ler"],
        "e_cap": r["e_cap"],
        "p_cap": r["p_cap"],
        "p_grid_max": r["p_grid_max"],
        "cost_breakdown": r["cost_breakdown"],
        "per_day_carbon": r["per_day_carbon"],
        "total_time": r["total_time"],
    })

with open(os.path.join(OUTPUT_DIR, "phase2_comparison.json"), "w", encoding="utf-8") as f:
    json.dump(comparison, f, indent=2, ensure_ascii=False, default=str)
print(f"\nResults saved: phase2_comparison.json")
print("\nAll Phase2 scenarios processed.")
