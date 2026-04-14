import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bilevel_solver_v3_carbon import run_optimization
import json

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = OUTPUT_DIR

with open(os.path.join(DATA_DIR, "clustering_weights.json"), "r") as f:
    weights_data = json.load(f)

result = run_optimization(
    method_name="K-means",
    pv_csv=os.path.join(DATA_DIR, "typical_pv_kmeans.csv"),
    load_csv=os.path.join(DATA_DIR, "typical_load_kmeans.csv"),
    weights={int(k): v for k, v in weights_data["kmeans"].items()},
    output_dir=OUTPUT_DIR,
    population_size=30,
    generations=15,
    carbon_budget_daily=500,
)

print("\n\n===== PHASE2 QUICK TEST DONE =====")
print("LCC:", result["lcc"])
print("LER:", result["weighted_ler"] * 100, "%")
print("GridMax:", result["p_grid_max"], "kW")
print("Annual Carbon:", result["cost_breakdown"]["annual_carbon_tons"], "tCO2")
print("Carbon Budget:", result["carbon_budget_daily"], "kgCO2/day")
