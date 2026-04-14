from bilevel_solver_v3_carbon import solve_inner_model
import pandas as pd
import time
import random
import sys

pv = pd.read_csv('typical_pv_kmeans.csv').values
load = pd.read_csv('typical_load_kmeans.csv').values

from bilevel_solver_v3_carbon import ESS_TYPE_LIST, ESS_SEARCH_RANGES, SYSTEM_PARAMS, GRID_SEARCH_RANGE

random.seed(42)
n_test = 20
results = []
for cb in [None, 800, 500, 300]:
    cb_str = f"CB={cb}" if cb else "NoCB"
    times = []
    for _ in range(n_test):
        e_cap = {ess: random.uniform(0, ESS_SEARCH_RANGES[ess]["E_MAX"]) for ess in ESS_TYPE_LIST}
        p_cap = {ess: random.uniform(0, ESS_SEARCH_RANGES[ess]["P_MAX"]) for ess in ESS_TYPE_LIST}
        p_grid = random.uniform(0, GRID_SEARCH_RANGE["P_GRID_MAX"])

        t0 = time.time()
        r = solve_inner_model(0, e_cap, p_cap, p_grid, pv, load, carbon_budget_daily=cb)
        dt = time.time() - t0
        times.append(dt)

    avg = sum(times) / len(times)
    mx = max(times)
    results.append(f"{cb_str}: avg={avg:.3f}s, max={mx:.3f}s, total={sum(times):.1f}s")

with open("test_lp_speed_results.txt", "w") as f:
    f.write("\n".join(results) + "\n")
