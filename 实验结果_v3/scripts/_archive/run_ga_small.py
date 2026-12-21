#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
小参数GA优化测试
"""

import json
import sys
import time
import random
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime
from deap import base, creator, tools

sys.path.insert(0, str(Path(__file__).parent))

from bilevel_solver_v3_aging import (
    solve_inner_model, compute_dynamic_lifespan, compute_num_replacements,
    ESS_TYPE_LIST, SYSTEM_PARAMS, ESS_SEARCH_RANGES, GRID_SEARCH_RANGE,
    MICROGRID_LIFE_SPAN_YEARS, GRID_INV_COST_PER_KW, GRID_OM_COST_PER_YEAR,
    CARBON_TAX_RATE, CARBON_EMISSION_FACTOR, TIME_STEP_HOURS
)

NUM_ESS = len(ESS_TYPE_LIST)

log_path = "ga_small_log.txt"
log_f = open(log_path, "w", encoding="utf-8")
def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    log_f.write(line + "\n")
    log_f.flush()

log("Start")

P_PV = pd.read_csv("typical_pv_hierarchical.csv").values
P_LOAD = pd.read_csv("typical_load_hierarchical.csv").values
weights = {0: 0.296, 1: 0.003, 2: 0.701}

def eval_ind(ind):
    e_cap = {ess: max(0.0, ind[i]) for i, ess in enumerate(ESS_TYPE_LIST)}
    p_cap = {ess: max(0.0, ind[i + NUM_ESS]) for i, ess in enumerate(ESS_TYPE_LIST)}
    p_grid = max(0.0, ind[2 * NUM_ESS])

    for ess in ESS_TYPE_LIST:
        mr = max(SYSTEM_PARAMS[ess]["CHARGE_RATE_MAX"], SYSTEM_PARAMS[ess]["DISCHARGE_RATE_MAX"])
        if e_cap[ess] > 0 and p_cap[ess] > e_cap[ess] * mr:
            p_cap[ess] = e_cap[ess] * mr

    inv = sum(SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap[ess] +
              SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap[ess]
              for ess in ESS_TYPE_LIST)
    inv += GRID_INV_COST_PER_KW * p_grid

    om = sum(SYSTEM_PARAMS[ess]["OM_COST_PER_KWH_DAILY"] * e_cap[ess] * 365 * 20
             for ess in ESS_TYPE_LIST) + GRID_OM_COST_PER_YEAR * 20

    disc = {ess: 0.0 for ess in ESS_TYPE_LIST}
    run_cost = 0.0
    ler_val = 0.0

    if sum(e_cap.values()) > 0 or p_grid > 0:
        for td in range(P_PV.shape[0]):
            c, l, _, _, d, _ = solve_inner_model(
                td, e_cap, p_cap, p_grid, P_PV, P_LOAD, carbon_budget_daily=500
            )
            w = weights.get(td, 0)
            run_cost += w * c
            ler_val += w * l
            for ess in ESS_TYPE_LIST:
                disc[ess] += w * d.get(ess, 0.0)
    else:
        return (1e10,)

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
    return (lcc,)

try:
    del creator.FitnessMin; del creator.Individual
except: pass

creator.create("FitnessMin", base.Fitness, weights=(-1.0,))
creator.create("Individual", list, fitness=creator.FitnessMin)

tb = base.Toolbox()
for i, ess in enumerate(ESS_TYPE_LIST):
    tb.register(f"e{i}", random.uniform, 0, ESS_SEARCH_RANGES[ess]["E_MAX"])
for i, ess in enumerate(ESS_TYPE_LIST):
    tb.register(f"p{i}", random.uniform, 0, ESS_SEARCH_RANGES[ess]["P_MAX"])
tb.register("g", random.uniform, 0, GRID_SEARCH_RANGE["P_GRID_MAX"])

genes = ([getattr(tb, f"e{i}") for i in range(NUM_ESS)] +
         [getattr(tb, f"p{i}") for i in range(NUM_ESS)] + [tb.g])
tb.register("ind", tools.initCycle, creator.Individual, genes, n=1)
tb.register("pop", tools.initRepeat, list, tb.ind)
tb.register("eval", eval_ind)
tb.register("mate", tools.cxBlend, alpha=0.5)
tb.register("sel", tools.selTournament, tournsize=3)

POP, GEN = 5, 3
log(f"Pop={POP}, Gen={GEN}")

log("Creating population...")
pop = tb.pop(n=POP)
hof = tools.HallOfFame(2)

t0 = time.time()
log(f"Evaluating {POP} individuals...")
for i, ind in enumerate(pop):
    fit = tb.eval(ind)
    ind.fitness.values = fit
    log(f"  Eval {i+1}/{POP}: LCC={fit[0]:,.0f}")

hof.update(pop)
best = tools.selBest(pop, 1)[0]
log(f"Gen 0: Best={best.fitness.values[0]:,.0f}")

for gen in range(GEN):
    log(f"Gen {gen+1}...")
    off = tb.sel(pop, len(pop))
    off = list(map(tb.clone, off))

    for c1, c2 in zip(off[::2], off[1::2]):
        if random.random() < 0.7:
            tb.mate(c1, c2)
            del c1.fitness.values; del c2.fitness.values

    for m in off:
        if random.random() < 0.3:
            m[random.randint(0, len(m)-1)] *= 1.1
            del m.fitness.values

    invalid = [ind for ind in off if not ind.fitness.valid]
    for ind in invalid:
        fit = tb.eval(ind)
        ind.fitness.values = fit

    pop[:] = off
    hof.update(pop)
    best = tools.selBest(pop, 1)[0]
    log(f"  Best={best.fitness.values[0]:,.0f}")

elapsed = time.time() - t0
log(f"\nDone! Time={elapsed:.1f}s ({elapsed/60:.1f}min)")
log(f"Best LCC={best.fitness.values[0]:,.2f}")
log_f.close()
print(f"\nLog saved: {log_path}")
