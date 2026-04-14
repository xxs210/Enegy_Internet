import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bilevel_solver_v3_aging import run_optimization

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = OUTPUT_DIR

with open(os.path.join(DATA_DIR, "clustering_weights.json"), "r") as f:
    weights_data = json.load(f)

method_info = {"name": "DBSCAN", "key": "dbscan"}
pv_csv = os.path.join(DATA_DIR, f"typical_pv_{method_info['key']}.csv")
load_csv = os.path.join(DATA_DIR, f"typical_load_{method_info['key']}.csv")
weights = {int(k): v for k, v in weights_data[method_info["key"]].items()}

print(f"Running DBSCAN + Dynamic Lifespan + CB=500...")
t0 = time.time()
result = run_optimization(
    method_name=method_info["name"],
    pv_csv=pv_csv,
    load_csv=load_csv,
    weights=weights,
    output_dir=OUTPUT_DIR,
    population_size=20,
    generations=20,
    carbon_budget_daily=500,
    use_dynamic_lifespan=True,
)
elapsed = time.time() - t0
print(f"\nDone! LCC={result['lcc']:,.2f}, LER={result['weighted_ler']*100:.4f}%, Time={elapsed:.1f}s")
