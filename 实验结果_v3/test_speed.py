from bilevel_solver_v3_carbon import solve_inner_model, _LP_TEMPLATE_CACHE
import pandas as pd
import time

pv = pd.read_csv('typical_pv_kmeans.csv').values
load = pd.read_csv('typical_load_kmeans.csv').values

e_cap = {'LFP_Battery': 1053.77, 'VRB_Battery': 5.39, 'H2_FuelCell': 53.01, 'Supercapacitor': 0, 'Flywheel': 0}
p_cap = {'LFP_Battery': 263.77, 'VRB_Battery': 1.08, 'H2_FuelCell': 5.30, 'Supercapacitor': 85.87, 'Flywheel': 0}

r0 = solve_inner_model(0, e_cap, p_cap, 123.4, pv, load)
print(f"First call: cost={r0[0]:.2f}, LER={r0[1]*100:.4f}%")

r1 = solve_inner_model(0, e_cap, p_cap, 100, pv, load, carbon_budget_daily=500)
print(f"CB=500: cost={r1[0]:.2f}, LER={r1[1]*100:.4f}%, Carbon={r1[5]:.1f}")

t0 = time.time()
N = 50
for i in range(N):
    solve_inner_model(0, e_cap, p_cap, 100, pv, load, carbon_budget_daily=500)
t1 = time.time()
ms = (t1 - t0) / N * 1000

with open('speed_result.txt', 'w') as f:
    f.write(f"Template cache: {N} solves: {t1-t0:.2f}s ({ms:.0f}ms/solve)\n")
    f.write(f"Est 40pop*30gen*3td=3600: {ms*3600/1000/60:.1f}min\n")
    f.write(f"Est 12 scenarios: {ms*3600*12/1000/3600:.1f}hours\n")
    f.write(f"Cache keys: {list(_LP_TEMPLATE_CACHE.keys())}\n")
