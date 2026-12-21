#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
独立GA优化脚本 - 顺序运行三种聚类方法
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
LER_THRESHOLD = 0.01
LER_PENALTY_BASE = 1e8
LER_PENALTY_FACTOR = 5e7

P = lambda *a, **k: print(*a, **{**k, 'flush': True})


def run_ga(clustering_name, pv_csv, load_csv, weights,
           output_dir, pop_size=30, n_gen=25):
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    log_path = f"{output_dir}/optimization_log.txt"
    log_f = open(log_path, "w", encoding="utf-8")

    def log(msg):
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        print(line, flush=True)
        log_f.write(line + "\n")
        log_f.flush()

    P(f"{'='*70}")
    log(f"GA Optimization: {clustering_name}")
    log(f"Pop={pop_size}, Gen={n_gen}")

    P_PV = pd.read_csv(pv_csv).values
    P_LOAD = pd.read_csv(load_csv).values
    num_td = P_PV.shape[0]

    for td in range(num_td):
        total_pv = sum(max(0, P_PV[td, tp]) * TIME_STEP_HOURS for tp in range(96))
        total_load = sum(P_LOAD[td, tp] * TIME_STEP_HOURS for tp in range(96))
        log(f"  TD{td}: PV={total_pv:.1f}kWh, Load={total_load:.1f}kWh, W={weights.get(td, 0):.3f}")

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
        if total_ler > LER_THRESHOLD:
            lcc += LER_PENALTY_BASE + LER_PENALTY_FACTOR * (total_ler - LER_THRESHOLD)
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
    hof = tools.HallOfFame(3)

    log(f"Evaluating {pop_size} individuals...")
    t0 = time.time()
    for i, ind in enumerate(pop):
        fit = tb.evaluate(ind)
        ind.fitness.values = fit
        if (i + 1) % 5 == 0 or i == 0:
            log(f"  {i+1}/{pop_size}: LCC={fit[0]:,.0f}")

    hof.update(pop)
    best = tools.selBest(pop, 1)[0]
    log(f"Gen 0: Best LCC={best.fitness.values[0]:,.0f}")

    for gen in range(1, n_gen + 1):
        offspring = tb.select(pop, len(pop))
        offspring = list(map(tb.clone, offspring))

        for c1, c2 in zip(offspring[::2], offspring[1::2]):
            if random.random() < 0.7:
                tb.mate(c1, c2)
                del c1.fitness.values; del c2.fitness.values

        for m in offspring:
            if random.random() < 0.3:
                tb.mutate(m)
                del m.fitness.values

        invalid = [ind for ind in offspring if not ind.fitness.valid]
        for ind in invalid:
            fit = tb.evaluate(ind)
            ind.fitness.values = fit

        pop[:] = offspring
        hof.update(pop)
        best = tools.selBest(pop, 1)[0]
        elapsed = time.time() - t0

        if gen % 5 == 0 or gen == 1:
            log(f"Gen {gen:3d}: Best LCC={best.fitness.values[0]:,.0f}, "
                f"Elapsed={elapsed:.0f}s ({elapsed/60:.1f}min)")

    total_time = time.time() - t0
    log(f"Optimization done! Total: {total_time:.1f}s ({total_time/60:.1f}min)")

    best = tools.selBest(pop, 1)[0]
    best_e = {ess: max(0.0, best[i]) for i, ess in enumerate(ESS_TYPE_LIST)}
    best_p = {ess: max(0.0, best[i + NUM_ESS]) for i, ess in enumerate(ESS_TYPE_LIST)}
    best_g = max(0.0, best[2 * NUM_ESS])

    log(f"Best LCC: {best.fitness.values[0]:,.2f}")
    log("Configuration:")
    for ess in ESS_TYPE_LIST:
        log(f"  {ess}: E={best_e[ess]:.1f}kWh, P={best_p[ess]:.1f}kW")
    log(f"  Grid: {best_g:.1f}kW")

    daily_disc = {ess: 0.0 for ess in ESS_TYPE_LIST}
    total_ler = 0.0
    for td_idx in range(num_td):
        _, ler, _, _, disc, _ = solve_inner_model(
            td_idx, best_e, best_p, best_g, P_PV, P_LOAD, carbon_budget_daily=500
        )
        w = weights.get(td_idx, 0)
        total_ler += w * ler
        for ess in ESS_TYPE_LIST:
            daily_disc[ess] += w * disc.get(ess, 0.0)
    log(f"LER: {total_ler:.6f}")

    result = {
        "clustering": clustering_name,
        "lcc": best.fitness.values[0],
        "ler": total_ler,
        "ess_config": {
            ess: {"energy_capacity_kwh": best_e[ess], "power_capacity_kw": best_p[ess]}
            for ess in ESS_TYPE_LIST
        },
        "grid_capacity_kw": best_g,
        "runtime": total_time,
        "population_size": pop_size,
        "generations": n_gen,
        "timestamp": datetime.now().isoformat()
    }

    with open(f"{output_dir}/result.json", "w") as f:
        json.dump(result, f, indent=2)

    log(f"Result saved: {output_dir}/result.json")
    log(f"End: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    log_f.close()
    return result


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('clustering', choices=['Hierarchical', 'K-means', 'DBSCAN'])
    args = parser.parse_args()

    with open("clustering_weights.json", "r") as f:
        w = json.load(f)

    configs = {
        "Hierarchical": ("typical_pv_hierarchical.csv", "typical_load_hierarchical.csv", "hierarchical"),
        "K-means": ("typical_pv_kmeans.csv", "typical_load_kmeans.csv", "kmeans"),
        "DBSCAN": ("typical_pv_dbscan.csv", "typical_load_dbscan.csv", "dbscan"),
    }

    pv, load, key = configs[args.clustering]
    weights = {int(k): v for k, v in w[key].items()}

    run_ga(
        clustering_name=args.clustering,
        pv_csv=pv, load_csv=load, weights=weights,
        output_dir=f"results_ga_{args.clustering.lower()}",
        pop_size=30, n_gen=25
    )


if __name__ == "__main__":
    main()
