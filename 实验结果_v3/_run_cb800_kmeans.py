
import sys, os, json, traceback
sys.path.insert(0, r'D:\能源互联网综合实验\实验结果_v3')
os.chdir(r'D:\能源互联网综合实验\实验结果_v3')
from bilevel_solver_v3_carbon import run_optimization

with open(r'D:\能源互联网综合实验\实验结果_v3\clustering_weights.json', 'r') as f:
    weights_data = json.load(f)
weights = {int(k): v for k, v in weights_data["kmeans"].items()}

try:
    result = run_optimization(
        method_name="K-means",
        pv_csv=r'D:\能源互联网综合实验\实验结果_v3\typical_pv_kmeans.csv',
        load_csv=r'D:\能源互联网综合实验\实验结果_v3\typical_load_kmeans.csv',
        weights=weights,
        output_dir=r'D:\能源互联网综合实验\实验结果_v3',
        population_size=20,
        generations=20,
        carbon_budget_daily=800,
    )
    lcc = result['lcc']
    ler = result['weighted_ler'] * 100
    print(f"DONE: LCC={lcc:,.2f}, LER={ler:.4f}%")
except Exception as e:
    traceback.print_exc()
    print(f"FAILED: {e}")
