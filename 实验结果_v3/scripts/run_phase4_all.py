import sys, os, json, time, gc, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bilevel_solver_v3_aging import run_optimization as run_ga
from solvers_pso_de import run_pso, run_de

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = OUTPUT_DIR

with open(os.path.join(DATA_DIR, "clustering_weights.json"), "r") as f:
    weights_data = json.load(f)

POP_SIZE = 30
GEN_SIZE = 25
CARBON_BUDGET = 500
USE_DYNAMIC = True

methods = [
    {"name": "K-means", "key": "kmeans"},
    {"name": "Hierarchical", "key": "hierarchical"},
    {"name": "DBSCAN", "key": "dbscan"},
]

all_results = []
log_file = os.path.join(OUTPUT_DIR, "phase4_progress.txt")

def log(msg):
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(msg + "\n")
    print(msg)

log(f"Phase4 start: {time.strftime('%Y-%m-%d %H:%M:%S')}")
log(f"Params: Pop={POP_SIZE}, Gen={GEN_SIZE}, CB={CARBON_BUDGET}, Dynamic={USE_DYNAMIC}")

algorithms = [
    {"name": "GA", "func": "ga"},
    {"name": "PSO", "func": "pso"},
    {"name": "DE", "func": "de"},
]

for method_info in methods:
    pv_csv = os.path.join(DATA_DIR, f"typical_pv_{method_info['key']}.csv")
    load_csv = os.path.join(DATA_DIR, f"typical_load_{method_info['key']}.csv")
    weights = {int(k): v for k, v in weights_data[method_info["key"]].items()}

    if not os.path.exists(pv_csv):
        log(f"Skip {method_info['name']}: data file not found")
        continue

    for algo_info in algorithms:
        algo_name = algo_info["name"]
        result_label = f"{method_info['name']}+{algo_name}"

        method_dir = os.path.join(OUTPUT_DIR, method_info["name"])
        result_file = os.path.join(method_dir, f"phase4_{algo_name.lower()}_results.txt")
        if os.path.exists(result_file):
            log(f"[SKIP] {result_label} already completed")
            try:
                with open(result_file, "r", encoding="utf-8") as f:
                    content = f.read()
                lcc_val = None
                for line in content.split("\n"):
                    if line.startswith("LCC:"):
                        lcc_val = float(line.split(":")[1].replace(",", "").strip())
                if lcc_val:
                    log(f"  Existing LCC: {lcc_val:,.2f}")
            except:
                pass
            continue

        log(f"\n{'#'*70}")
        log(f"#  {result_label}")
        log(f"{'#'*70}")

        t0 = time.time()
        try:
            if algo_info["func"] == "ga":
                result = run_ga(
                    method_name=method_info["name"],
                    pv_csv=pv_csv, load_csv=load_csv, weights=weights,
                    output_dir=OUTPUT_DIR,
                    population_size=POP_SIZE, generations=GEN_SIZE,
                    carbon_budget_daily=CARBON_BUDGET,
                    use_dynamic_lifespan=USE_DYNAMIC,
                )
                result["algorithm"] = "GA"
                result["convergence_log"] = result.get("log", [])

            elif algo_info["func"] == "pso":
                result = run_pso(
                    method_name=method_info["name"],
                    pv_csv=pv_csv, load_csv=load_csv, weights=weights,
                    output_dir=OUTPUT_DIR,
                    population_size=POP_SIZE, generations=GEN_SIZE,
                    carbon_budget_daily=CARBON_BUDGET,
                    use_dynamic_lifespan=USE_DYNAMIC,
                )

            elif algo_info["func"] == "de":
                result = run_de(
                    method_name=method_info["name"],
                    pv_csv=pv_csv, load_csv=load_csv, weights=weights,
                    output_dir=OUTPUT_DIR,
                    population_size=POP_SIZE, generations=GEN_SIZE,
                    carbon_budget_daily=CARBON_BUDGET,
                    use_dynamic_lifespan=USE_DYNAMIC,
                )

            all_results.append(result)
            elapsed = time.time() - t0
            log(f"Done {result_label}: LCC={result['lcc']:,.2f}, "
                f"LER={result['weighted_ler']*100:.4f}%, "
                f"Grid={result['p_grid_max']:.1f}kW, "
                f"Time={elapsed:.1f}s ({elapsed/60:.1f}min)")

            method_dir = os.path.join(OUTPUT_DIR, method_info["name"])
            os.makedirs(method_dir, exist_ok=True)
            with open(result_file, "w", encoding="utf-8") as f:
                f.write(f"Algorithm: {algo_name}\n")
                f.write(f"Method: {method_info['name']}\n")
                f.write(f"LCC: {result['lcc']:,.2f}\n")
                f.write(f"LER: {result['weighted_ler']*100:.4f}%\n")
                f.write(f"Grid: {result['p_grid_max']:.1f}kW\n")
                f.write(f"Time: {elapsed:.1f}s ({elapsed/60:.1f}min)\n")
                f.write(f"Pop={POP_SIZE}, Gen={GEN_SIZE}, CB={CARBON_BUDGET}\n\n")

                f.write(f"{'ESS':<16} {'E(kWh)':>12} {'P(kW)':>12}\n")
                f.write("-" * 42 + "\n")
                for ess in result.get("e_cap", {}):
                    e = result["e_cap"][ess]
                    p = result["p_cap"][ess]
                    if e > 0 or p > 0:
                        f.write(f"{ess:<16} {e:>12.2f} {p:>12.2f}\n")
                f.write(f"{'Grid':<16} {'':>12} {result['p_grid_max']:>12.2f}\n")

                if "ess_lifespan_info" in result:
                    f.write(f"\nLifespan Info:\n")
                    for ess, info in result["ess_lifespan_info"].items():
                        if result["e_cap"].get(ess, 0) > 0:
                            f.write(f"  {ess}: Life={info.get('dynamic_lifespan_years', 'N/A'):.1f}yr, "
                                    f"Repl={info.get('num_replacements', 'N/A')}\n")

                if "convergence_log" in result or "log" in result:
                    log_data = result.get("convergence_log", result.get("log", []))
                    f.write(f"\nConvergence Log:\n")
                    for line in log_data:
                        f.write(f"  {line}\n")

        except Exception as e:
            log(f"[ERROR] {result_label} failed: {e}")
            traceback.print_exc()

        gc.collect()

log(f"\n{'='*80}")
log("  Phase4 - Algorithm Comparison: GA vs PSO vs DE")
log(f"{'='*80}")

log(f"\n{'Algorithm':<10} {'Method':<14} {'LCC':>14} {'LER':>10} {'Grid(kW)':>10} {'Time(min)':>10}")
log("-" * 72)
for r in all_results:
    algo = r.get("algorithm", "Unknown")
    log(f"{algo:<10} {r['method']:<14} {r['lcc']:>14,.2f} "
        f"{r['weighted_ler']*100:>9.4f}% {r['p_grid_max']:>10.1f} "
        f"{r['total_time']/60:>10.1f}")

log(f"\n--- Per-Method Best Algorithm ---")
for method_info in methods:
    method_results = [r for r in all_results if r["method"] == method_info["name"]]
    if method_results:
        best = min(method_results, key=lambda x: x["lcc"])
        worst = max(method_results, key=lambda x: x["lcc"])
        fastest = min(method_results, key=lambda x: x["total_time"])
        log(f"  {method_info['name']}: Best={best.get('algorithm','?')} (LCC={best['lcc']:,.0f}), "
            f"Worst={worst.get('algorithm','?')} (LCC={worst['lcc']:,.0f}), "
            f"Fastest={fastest.get('algorithm','?')} ({fastest['total_time']/60:.1f}min)")

comparison = {"phase": "4_algorithm_comparison", "params": {
    "population_size": POP_SIZE, "generations": GEN_SIZE,
    "carbon_budget_daily": CARBON_BUDGET, "use_dynamic_lifespan": USE_DYNAMIC,
}, "results": []}

for r in all_results:
    comparison["results"].append({
        "algorithm": r.get("algorithm", "Unknown"),
        "method": r["method"],
        "lcc": r["lcc"],
        "weighted_ler": r["weighted_ler"],
        "e_cap": r["e_cap"],
        "p_cap": r["p_cap"],
        "p_grid_max": r["p_grid_max"],
        "ess_lifespan_info": r.get("ess_lifespan_info", {}),
        "total_time": r["total_time"],
    })

with open(os.path.join(OUTPUT_DIR, "phase4_comparison.json"), "w", encoding="utf-8") as f:
    json.dump(comparison, f, indent=2, ensure_ascii=False, default=str)
log(f"\nSaved: phase4_comparison.json")
log(f"Phase4 end: {time.strftime('%Y-%m-%d %H:%M:%S')}")
