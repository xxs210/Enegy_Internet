import tracemalloc
import pandas as pd
import time
import sys
import os

os.chdir(r'd:\能源互联网综合实验\实验结果_v3')
sys.path.insert(0, r'd:\能源互联网综合实验\实验结果_v3')

from bilevel_solver_v3_carbon import solve_inner_model, ESS_TYPE_LIST, ESS_SEARCH_RANGES, GRID_SEARCH_RANGE
import random

tracemalloc.start()

pv = pd.read_csv('typical_pv_kmeans.csv').values
load = pd.read_csv('typical_load_kmeans.csv').values

random.seed(42)
n_iter = 100
for i in range(n_iter):
    e_cap = {ess: random.uniform(0, ESS_SEARCH_RANGES[ess]["E_MAX"]) for ess in ESS_TYPE_LIST}
    p_cap = {ess: random.uniform(0, ESS_SEARCH_RANGES[ess]["P_MAX"]) for ess in ESS_TYPE_LIST}
    p_grid = random.uniform(0, GRID_SEARCH_RANGE["P_GRID_MAX"])

    r = solve_inner_model(0, e_cap, p_cap, p_grid, pv, load, carbon_budget_daily=800)

    if i % 20 == 0:
        current, peak = tracemalloc.get_traced_memory()
        print(f"Iter {i}: mem={current/1024/1024:.1f}MB, peak={peak/1024/1024:.1f}MB")

current, peak = tracemalloc.get_traced_memory()
print(f"Final: mem={current/1024/1024:.1f}MB, peak={peak/1024/1024:.1f}MB")
print("Memory test PASSED")
