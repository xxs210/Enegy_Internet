import sys, os, json, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bilevel_solver_v3_aging import run_optimization

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(OUTPUT_DIR, "clustering_weights.json"), "r") as f:
    wd = json.load(f)

weights = {int(k): v for k, v in wd["kmeans"].items()}
print("Starting K-means GA quick test (15pop/10gen)...", flush=True)
t0 = time.time()
try:
    result = run_optimization(
        method_name="K-means",
        pv_csv=os.path.join(OUTPUT_DIR, "typical_pv_kmeans.csv"),
        load_csv=os.path.join(OUTPUT_DIR, "typical_load_kmeans.csv"),
        weights=weights,
        output_dir=OUTPUT_DIR,
        population_size=15,
        generations=10,
        carbon_budget_daily=500,
        use_dynamic_lifespan=True,
    )
    elapsed = time.time() - t0
    lcc_val = result["lcc"]
    ler_val = result["weighted_ler"]
    print(f"Done! LCC={lcc_val:,.2f}, LER={ler_val*100:.4f}%, Time={elapsed:.1f}s", flush=True)
except Exception as e:
    print(f"ERROR: {e}", flush=True)
    traceback.print_exc()
