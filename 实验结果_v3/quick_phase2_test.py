from bilevel_solver_v3_carbon import run_optimization
import json

with open('clustering_weights.json') as f:
    w = json.load(f)

weights = {int(k): v for k, v in w['kmeans'].items()}

r = run_optimization(
    'K-means', 'typical_pv_kmeans.csv', 'typical_load_kmeans.csv',
    weights, '.', population_size=5, generations=2, carbon_budget_daily=None
)

print(f"LCC={r['lcc']:,.2f}, LER={r['weighted_ler']*100:.4f}%")
print("Quick test PASSED")
