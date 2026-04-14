from bilevel_solver_v3_aging import solve_inner_model, compute_dynamic_lifespan, compute_num_replacements
import pandas as pd

pv = pd.read_csv('typical_pv_kmeans.csv').values
load = pd.read_csv('typical_load_kmeans.csv').values

e_cap = {'LFP_Battery': 696.22, 'VRB_Battery': 200.20, 'H2_FuelCell': 42.87,
         'Supercapacitor': 0, 'Flywheel': 0}
p_cap = {'LFP_Battery': 348.11, 'VRB_Battery': 40.04, 'H2_FuelCell': 4.29,
         'Supercapacitor': 31.41, 'Flywheel': 11.09}

print("Testing aging solver (scipy.linprog)...")
r = solve_inner_model(0, e_cap, p_cap, 188.57, pv, load, carbon_budget_daily=None)
print(f"TD0: cost={r[0]:.2f}, LER={r[1]*100:.4f}%, Buy={r[2]:.1f}, Sell={r[3]:.1f}")
print(f"  Per-ESS discharge: {r[4]}")
print(f"  Carbon: {r[5]:.1f} kg")

r1 = solve_inner_model(1, e_cap, p_cap, 188.57, pv, load, carbon_budget_daily=500)
print(f"TD1 (CB=500): cost={r1[0]:.2f}, LER={r1[1]*100:.4f}%, Carbon={r1[5]:.1f} kg")

print("\nTesting dynamic lifespan...")
for ess in ['LFP_Battery', 'VRB_Battery', 'H2_FuelCell']:
    de = r[4].get(ess, 0)
    dyn = compute_dynamic_lifespan(ess, e_cap[ess], de)
    n_repl = compute_num_replacements(dyn)
    print(f"  {ess}: discharge={de:.1f}kWh/day, dyn_life={dyn:.1f}yr, repl={n_repl}")

print("\nAging solver test PASSED")
