import traceback
try:
    from bilevel_solver_v3_carbon import solve_inner_model
    import pandas as pd
    import time

    pv = pd.read_csv('typical_pv_kmeans.csv').values
    load = pd.read_csv('typical_load_kmeans.csv').values

    e_cap = {'LFP_Battery': 1053.77, 'VRB_Battery': 5.39, 'H2_FuelCell': 53.01, 'Supercapacitor': 0, 'Flywheel': 0}
    p_cap = {'LFP_Battery': 263.77, 'VRB_Battery': 1.08, 'H2_FuelCell': 5.30, 'Supercapacitor': 85.87, 'Flywheel': 0}

    with open('scipy_test_result.txt', 'w') as f:
        for td in range(3):
            result = solve_inner_model(td, e_cap, p_cap, 123.4, pv, load, carbon_budget_daily=None)
            f.write(f"TD{td}: cost={result[0]:.2f}, LER={result[1]*100:.4f}%, Buy={result[2]:.1f}, Sell={result[3]:.1f}, Carbon={result[5]:.1f}\n")

        t0 = time.time()
        N = 50
        for i in range(N):
            solve_inner_model(0, e_cap, p_cap, 100, pv, load, carbon_budget_daily=500)
        t1 = time.time()
        f.write(f"\n{N} solves in {t1-t0:.2f}s ({(t1-t0)/N*1000:.1f}ms/solve)\n")
        f.write(f"Estimated 20pop*20gen*3td = {20*20*3} evals = {(t1-t0)/N*20*20*3/60:.1f}min\n")

    print("Done")
except Exception as e:
    with open('scipy_test_result.txt', 'w') as f:
        f.write(f"ERROR: {e}\n")
        traceback.print_exc(file=f)
    print(f"Error: {e}")
