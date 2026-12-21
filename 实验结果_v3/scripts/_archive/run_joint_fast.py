#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速联合优化 - 使用更小参数
"""

import json
import sys
import time
import random
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime
from deap import base, creator, tools, algorithms

sys.path.insert(0, str(Path(__file__).parent))

from bilevel_solver_v3_aging import (
    solve_inner_model, compute_dynamic_lifespan, compute_num_replacements,
    ESS_TYPE_LIST, SYSTEM_PARAMS, ESS_SEARCH_RANGES, GRID_SEARCH_RANGE,
    MICROGRID_LIFE_SPAN_YEARS, GRID_INV_COST_PER_KW, GRID_OM_COST_PER_YEAR,
    TIME_STEP_HOURS
)

NUM_ESS = len(ESS_TYPE_LIST)


def run_joint(clustering_name, pv_csv, load_csv, weights, output_dir, pop_size=8, n_gen=6):
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    log_path = f"{output_dir}/joint_log.txt"
    log_f = open(log_path, "w", encoding="utf-8")

    def log(msg):
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        print(line, flush=True)
        log_f.write(line + "\n")
        log_f.flush()

    log(f"联合优化: {clustering_name}, Pop={pop_size}, Gen={n_gen}")

    P_PV = pd.read_csv(pv_csv).values
    P_LOAD = pd.read_csv(load_csv).values
    num_td = P_PV.shape[0]

    def evaluate(individual):
        e_cap = {ess: max(0.0, individual[i]) for i, ess in enumerate(ESS_TYPE_LIST)}
        p_cap = {ess: max(0.0, individual[i + NUM_ESS]) for i, ess in enumerate(ESS_TYPE_LIST)}
        p_grid = max(0.0, individual[2 * NUM_ESS])

        for ess in ESS_TYPE_LIST:
            mr = max(SYSTEM_PARAMS[ess]["CHARGE_RATE_MAX"], SYSTEM_PARAMS[ess]["DISCHARGE_RATE_MAX"])
            if e_cap[ess] > 0 and p_cap[ess] > e_cap[ess] * mr:
                p_cap[ess] = e_cap[ess] * mr

        total_inv = sum(SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap[ess] +
                        SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap[ess]
                        for ess in ESS_TYPE_LIST)
        total_inv += GRID_INV_COST_PER_KW * p_grid

        total_om = sum(SYSTEM_PARAMS[ess]["OM_COST_PER_KWH_DAILY"] * e_cap[ess] * 365 * MICROGRID_LIFE_SPAN_YEARS
                       for ess in ESS_TYPE_LIST) + GRID_OM_COST_PER_YEAR * MICROGRID_LIFE_SPAN_YEARS

        daily_disc = {ess: 0.0 for ess in ESS_TYPE_LIST}
        total_run = 0.0
        total_ler = 0.0

        if sum(e_cap.values()) > 0 or sum(p_cap.values()) > 0 or p_grid > 0:
            for td_idx in range(num_td):
                cost, ler, _, _, disc, _ = solve_inner_model(
                    td_idx, e_cap, p_cap, p_grid, P_PV, P_LOAD, carbon_budget_daily=500
                )
                w = weights.get(td_idx, 0)
                total_run += w * cost
                total_ler += w * ler
                for ess in ESS_TYPE_LIST:
                    daily_disc[ess] += w * disc.get(ess, 0.0)
        else:
            return (1e10,)

        total_rep = 0.0
        total_res = 0.0
        for ess in ESS_TYPE_LIST:
            inv = SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap[ess] + \
                  SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap[ess]
            dyn = compute_dynamic_lifespan(ess, e_cap[ess], daily_disc[ess])
            nr = compute_num_replacements(dyn)
            total_rep += nr * SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * inv
            rem = MICROGRID_LIFE_SPAN_YEARS - nr * dyn
            if rem > 0 and dyn > 0:
                total_res += (rem / dyn) * SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"] * inv

        lcc = total_inv + total_om + total_rep - total_res + total_run * 365 * MICROGRID_LIFE_SPAN_YEARS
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
    tb.register("individual", tools.initCycle, creator.Individual, genes, n=1)
    tb.register("population", tools.initRepeat, list, tb.individual)
    tb.register("evaluate", evaluate)
    tb.register("mate", tools.cxBlend, alpha=0.5)
    tb.register("select", tools.selTournament, tournsize=3)

    def mutate(ind, indpb=0.2):
        for i, ess in enumerate(ESS_TYPE_LIST):
            if random.random() < indpb:
                ind[i] += random.gauss(0, ESS_SEARCH_RANGES[ess]["E_MAX"] * 0.1)
                ind[i] = max(0.0, min(ind[i], ESS_SEARCH_RANGES[ess]["E_MAX"]))
            if random.random() < indpb:
                ind[i + NUM_ESS] += random.gauss(0, ESS_SEARCH_RANGES[ess]["P_MAX"] * 0.1)
                ind[i + NUM_ESS] = max(0.0, min(ind[i + NUM_ESS], ESS_SEARCH_RANGES[ess]["P_MAX"]))
        if random.random() < indpb:
            ind[2 * NUM_ESS] += random.gauss(0, GRID_SEARCH_RANGE["P_GRID_MAX"] * 0.1)
            ind[2 * NUM_ESS] = max(0.0, min(ind[2 * NUM_ESS], GRID_SEARCH_RANGE["P_GRID_MAX"]))
        return (ind,)

    tb.register("mutate", mutate)

    log("Creating population...")
    pop = tb.population(n=pop_size)

    log(f"Evaluating {pop_size} individuals...")
    t0 = time.time()
    for i, ind in enumerate(pop):
        fit = tb.evaluate(ind)
        ind.fitness.values = fit
        if (i + 1) % 3 == 0 or i == 0:
            log(f"  {i+1}/{pop_size}: LCC={fit[0]/1e4:.1f}万")

    best_fitness = float('inf')
    best_individual = None

    for gen in range(1, n_gen + 1):
        offspring = algorithms.varAnd(pop, tb, cxpb=0.7, mutpb=0.3)
        invalid = [ind for ind in offspring if not ind.fitness.valid]
        for ind in invalid:
            fit = tb.evaluate(ind)
            ind.fitness.values = fit
        pop = tb.select(pop + offspring, k=pop_size)

        gen_best = min(pop, key=lambda x: x.fitness.values[0])
        if gen_best.fitness.values[0] < best_fitness:
            best_fitness = gen_best.fitness.values[0]
            best_individual = list(gen_best)

        if gen % 2 == 0 or gen == 1:
            elapsed = time.time() - t0
            log(f"Gen {gen:3d}: Best={best_fitness/1e4:.1f}万, Time={elapsed:.0f}s")

    total_time = time.time() - t0
    log(f"Done! Time={total_time:.1f}s")

    best = best_individual if best_individual else list(gen_best)
    e_cap = {ess: max(0.0, best[i]) for i, ess in enumerate(ESS_TYPE_LIST)}
    p_cap = {ess: max(0.0, best[i + NUM_ESS]) for i, ess in enumerate(ESS_TYPE_LIST)}
    p_grid = max(0.0, best[2 * NUM_ESS])

    log(f"Best LCC: {best_fitness/1e4:.2f}万")
    for ess in ESS_TYPE_LIST:
        if e_cap[ess] > 0.1:
            log(f"  {ess}: E={e_cap[ess]:.1f}kWh, P={p_cap[ess]:.1f}kW")
    log(f"  Grid: P={p_grid:.1f}kW")

    result = {
        "clustering": clustering_name,
        "mode": "joint",
        "best_lcc": best_fitness,
        "best_config": {ess: {"E": e_cap[ess], "P": p_cap[ess]} for ess in ESS_TYPE_LIST},
        "grid_capacity_kw": p_grid,
        "runtime": total_time,
        "timestamp": datetime.now().isoformat()
    }
    with open(f"{output_dir}/joint_result.json", "w") as f:
        json.dump(result, f, indent=2)
    log(f"Saved: {output_dir}/joint_result.json")
    log_f.close()
    return result


def main():
    with open("clustering_weights.json", "r") as f:
        w = json.load(f)

    configs = [
        ("Hierarchical", "typical_pv_hierarchical.csv", "typical_load_hierarchical.csv", "hierarchical"),
        ("K-means", "typical_pv_kmeans.csv", "typical_load_kmeans.csv", "kmeans"),
        ("DBSCAN", "typical_pv_dbscan.csv", "typical_load_dbscan.csv", "dbscan"),
    ]

    all_results = {}
    for name, pv, load, key in configs:
        weights = {int(k): v for k, v in w[key].items()}
        result = run_joint(name, pv, load, weights, f"results_joint_{name.lower()}", pop_size=8, n_gen=6)
        all_results[name] = result
        print(f"\n{'='*50}")

    print("\n" + "="*70)
    print("所有联合优化完成!")
    print("="*70)
    for name, res in all_results.items():
        print(f"{name}: LCC={res['best_lcc']/1e4:.1f}万, Time={res['runtime']:.1f}s")


if __name__ == "__main__":
    main()
