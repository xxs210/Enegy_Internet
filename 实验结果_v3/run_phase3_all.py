import sys, os, json, time, gc, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bilevel_solver_v3_aging import run_optimization

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = OUTPUT_DIR

with open(os.path.join(DATA_DIR, "clustering_weights.json"), "r") as f:
    weights_data = json.load(f)

methods = [
    {"name": "K-means", "key": "kmeans"},
    {"name": "Hierarchical", "key": "hierarchical"},
    {"name": "DBSCAN", "key": "dbscan"},
]

all_results = []
log_file = os.path.join(OUTPUT_DIR, "phase3_progress.txt")

def log(msg):
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(msg + "\n")
    print(msg)

log(f"Phase3 start: {time.strftime('%Y-%m-%d %H:%M:%S')}")

for aging_mode in [False, True]:
    aging_label = "Dynamic" if aging_mode else "Fixed"
    log(f"\n{'#'*70}")
    log(f"#  Aging Model: {aging_label}")
    log(f"{'#'*70}")

    for method_info in methods:
        pv_csv = os.path.join(DATA_DIR, f"typical_pv_{method_info['key']}.csv")
        load_csv = os.path.join(DATA_DIR, f"typical_load_{method_info['key']}.csv")
        weights = {int(k): v for k, v in weights_data[method_info["key"]].items()}

        method_dir = os.path.join(OUTPUT_DIR, method_info["name"])
        aging_suffix = "dynamic" if aging_mode else "fixed"
        result_file = os.path.join(method_dir, f"results_phase3_{aging_suffix}_nocb.txt")

        if os.path.exists(result_file):
            log(f"[SKIP] {method_info['name']} + {aging_label} already completed")
            continue

        if not os.path.exists(pv_csv):
            log(f"Skip {method_info['name']}: data file not found")
            continue

        log(f"Starting {method_info['name']} + {aging_label}...")
        t0 = time.time()
        try:
            result = run_optimization(
                method_name=method_info["name"],
                pv_csv=pv_csv,
                load_csv=load_csv,
                weights=weights,
                output_dir=OUTPUT_DIR,
                population_size=20,
                generations=20,
                carbon_budget_daily=None,
                use_dynamic_lifespan=aging_mode,
            )
            all_results.append(result)
            log(f"Done {method_info['name']} + {aging_label}: LCC={result['lcc']:,.2f}, LER={result['weighted_ler']*100:.4f}%, Time={time.time()-t0:.1f}s")
        except Exception as e:
            log(f"[ERROR] {method_info['name']} + {aging_label} failed: {e}")
            traceback.print_exc()

        gc.collect()

log(f"\n{'='*80}")
log("  Phase3 - Battery Aging: Fixed vs Dynamic Lifespan Comparison")
log(f"{'='*80}")

log(f"\n{'Aging':<10} {'Method':<14} {'LCC':>14} {'LER':>10} {'GridMax':>10} {'CO2(t/yr)':>10}")
log("-" * 70)
for r in all_results:
    aging_label = "Dynamic" if r["use_dynamic_lifespan"] else "Fixed"
    cb = r["cost_breakdown"]
    log(f"{aging_label:<10} {r['method']:<14} {r['lcc']:>14,.2f} {r['weighted_ler'] * 100:>9.4f}% "
          f"{r['p_grid_max']:>10.1f} "
          f"{cb['annual_carbon_tons']:>10.1f}")

log(f"\n{'Aging':<10} {'Method':<14} {'LFP_life':>10} {'LFP_repl':>10} {'VRB_life':>10} {'H2_life':>10}")
log("-" * 68)
for r in all_results:
    aging_label = "Dynamic" if r["use_dynamic_lifespan"] else "Fixed"
    info = r["ess_lifespan_info"]
    log(f"{aging_label:<10} {r['method']:<14} "
          f"{info['LFP_Battery']['dynamic_lifespan_years']:>10.1f} "
          f"{info['LFP_Battery']['num_replacements']:>10} "
          f"{info['VRB_Battery']['dynamic_lifespan_years']:>10.1f} "
          f"{info['H2_FuelCell']['dynamic_lifespan_years']:>10.1f}")

comparison = {"phase": "3_battery_aging", "scenarios": []}
for r in all_results:
    comparison["scenarios"].append({
        "use_dynamic_lifespan": r["use_dynamic_lifespan"],
        "method": r["method"],
        "lcc": r["lcc"],
        "weighted_ler": r["weighted_ler"],
        "e_cap": r["e_cap"],
        "p_cap": r["p_cap"],
        "p_grid_max": r["p_grid_max"],
        "cost_breakdown": r["cost_breakdown"],
        "ess_lifespan_info": r["ess_lifespan_info"],
        "total_time": r["total_time"],
    })

with open(os.path.join(OUTPUT_DIR, "phase3_comparison.json"), "w", encoding="utf-8") as f:
    json.dump(comparison, f, indent=2, ensure_ascii=False, default=str)
log(f"\nResults saved: phase3_comparison.json")
log(f"Phase3 end: {time.strftime('%Y-%m-%d %H:%M:%S')}")
