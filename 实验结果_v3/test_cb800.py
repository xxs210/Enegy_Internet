from bilevel_solver_v3_carbon import run_optimization
import json

with open('clustering_weights.json') as f:
    w = json.load(f)
weights = {int(k): v for k, v in w['kmeans'].items()}

print('Starting K-means + CB=800 quick test...')
r = run_optimization('K-means', 'typical_pv_kmeans.csv', 'typical_load_kmeans.csv',
                     weights, '.', population_size=5, generations=2, carbon_budget_daily=800)
lcc = r['lcc']
ler = r['weighted_ler'] * 100
print(f'LCC={lcc:,.2f}, LER={ler:.4f}%')
print('CB=800 quick test PASSED')
