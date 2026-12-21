import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_comparison import run_optimization
import json

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = OUTPUT_DIR

with open(os.path.join(DATA_DIR, "clustering_weights.json"), "r") as f:
    weights_data = json.load(f)

result = run_optimization(
    method_name="DBSCAN",
    pv_csv=os.path.join(DATA_DIR, "typical_pv_dbscan.csv"),
    load_csv=os.path.join(DATA_DIR, "typical_load_dbscan.csv"),
    weights={int(k): v for k, v in weights_data["dbscan"].items()},
    output_dir=OUTPUT_DIR,
    population_size=20,
    generations=15,
)

print(f"\nDBSCAN优化完成!")
print(f"LCC: {result['lcc']:,.2f} 元")
print(f"加权LER: {result['weighted_ler']*100:.4f}%")
