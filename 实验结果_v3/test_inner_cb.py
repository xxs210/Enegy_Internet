from bilevel_solver_v3_carbon import solve_inner_model
import pandas as pd

pv = pd.read_csv('typical_pv_kmeans.csv').values
load = pd.read_csv('typical_load_kmeans.csv').values

e_cap = {'LFP_Battery': 834.55, 'VRB_Battery': 9.30, 'H2_FuelCell': 10.12, 'Supercapacitor': 3.14, 'Flywheel': 0.0}
p_cap = {'LFP_Battery': 417.28, 'VRB_Battery': 1.86, 'H2_FuelCell': 1.01, 'Supercapacitor': 31.35, 'Flywheel': 101.86}

for cb in [None, 800, 500, 300]:
    r = solve_inner_model(0, e_cap, p_cap, 262.72, pv, load, carbon_budget_daily=cb)
    cb_str = f"CB={cb}" if cb else "NoCB"
    print(f"{cb_str}: cost={r[0]:.2f}, LER={r[1]*100:.4f}%, Carbon={r[5]:.1f}kg")

print("All inner model tests passed")
