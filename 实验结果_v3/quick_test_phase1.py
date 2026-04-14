import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bilevel_solver_v3 import run_optimization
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
    generations=20,
)

print("\n\n===== QUICK TEST DONE =====")
print("LCC:", result["lcc"])
print("LER:", result["weighted_ler"] * 100, "%")
print("GridMax:", result["p_grid_max"], "kW")
print("Grid Annual Buy:", result["cost_breakdown"]["grid_annual_buy_kwh"], "kWh")
print("Grid Annual Sell:", result["cost_breakdown"]["grid_annual_sell_kwh"], "kWh")
print("Running(daily):", result["cost_breakdown"]["running_daily"])
print("Running(lifetime):", result["cost_breakdown"]["running_lifetime"])
