#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
逐步调试 - 找出卡住的位置
"""

import sys
import time
import random
import pandas as pd
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from bilevel_solver_v3_aging import (
    solve_inner_model, compute_dynamic_lifespan, compute_num_replacements,
    ESS_TYPE_LIST, SYSTEM_PARAMS, ESS_SEARCH_RANGES, GRID_SEARCH_RANGE,
    MICROGRID_LIFE_SPAN_YEARS, GRID_INV_COST_PER_KW, GRID_OM_COST_PER_YEAR,
    TIME_STEP_HOURS
)

NUM_ESS = len(ESS_TYPE_LIST)

P_PV = pd.read_csv("typical_pv_hierarchical.csv").values
P_LOAD = pd.read_csv("typical_load_hierarchical.csv").values
weights = {0: 0.296, 1: 0.003, 2: 0.701}

random.seed(42)
e_cap = {ess: random.uniform(0, ESS_SEARCH_RANGES[ess]["E_MAX"]) for ess in ESS_TYPE_LIST}
p_cap = {ess: random.uniform(0, ESS_SEARCH_RANGES[ess]["P_MAX"]) for ess in ESS_TYPE_LIST}
p_grid = random.uniform(0, GRID_SEARCH_RANGE["P_GRID_MAX"])

print(f"配置: p_grid={p_grid:.1f}")
for ess in ESS_TYPE_LIST:
    print(f"  {ess}: E={e_cap[ess]:.1f}, P={p_cap[ess]:.1f}")
sys.stdout.flush()

print("\nStep 1: solve_inner_model...")
sys.stdout.flush()
disc = {ess: 0.0 for ess in ESS_TYPE_LIST}
run_cost = 0.0
ler_val = 0.0
for td in range(P_PV.shape[0]):
    print(f"  TD{td}...", end=" ")
    sys.stdout.flush()
    c, l, _, _, d, _ = solve_inner_model(
        td, e_cap, p_cap, p_grid, P_PV, P_LOAD, carbon_budget_daily=500
    )
    w = weights.get(td, 0)
    run_cost += w * c
    ler_val += w * l
    for ess in ESS_TYPE_LIST:
        disc[ess] += w * d.get(ess, 0.0)
    print(f"cost={c:.2f}")
sys.stdout.flush()

print("\nStep 2: compute_dynamic_lifespan...")
sys.stdout.flush()
for ess in ESS_TYPE_LIST:
    inv_e = SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap[ess] + \
            SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap[ess]
    dyn = compute_dynamic_lifespan(ess, e_cap[ess], disc[ess])
    nr = compute_num_replacements(dyn)
    print(f"  {ess}: dyn={dyn:.2f}, nr={nr}")
    sys.stdout.flush()

print("\nStep 3: compute LCC...")
sys.stdout.flush()
inv = sum(SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap[ess] +
          SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap[ess]
          for ess in ESS_TYPE_LIST)
inv += GRID_INV_COST_PER_KW * p_grid
om = sum(SYSTEM_PARAMS[ess]["OM_COST_PER_KWH_DAILY"] * e_cap[ess] * 365 * 20
         for ess in ESS_TYPE_LIST) + GRID_OM_COST_PER_YEAR * 20

rep = 0.0
res = 0.0
for ess in ESS_TYPE_LIST:
    inv_e = SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap[ess] + \
            SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap[ess]
    dyn = compute_dynamic_lifespan(ess, e_cap[ess], disc[ess])
    nr = compute_num_replacements(dyn)
    rep += nr * SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * inv_e
    rem = 20 - nr * dyn
    if rem > 0 and dyn > 0:
        res += (rem / dyn) * SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"] * inv_e

lcc = inv + om + rep - res + run_cost * 365 * 20
if ler_val > 0.01:
    lcc += 1e8 + 5e7 * (ler_val - 0.01)
print(f"  LCC={lcc:,.0f}")

print("\n完成!")
