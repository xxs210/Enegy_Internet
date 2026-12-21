#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多目标优化 - NSGA-II
同时优化 LCC 和 LER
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
    CARBON_TAX_RATE, CARBON_EMISSION_FACTOR, TIME_STEP_HOURS
)

NUM_ESS = len(ESS_TYPE_LIST)

P = lambda *a, **k: print(*a, **{**k, 'flush': True})


def run_mo_nsga2(clustering_name, pv_csv, load_csv, weights,
                 output_dir, pop_size=20, n_gen=15):
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    log_path = f"{output_dir}/mo_log.txt"
    log_f = open(log_path, "w", encoding="utf-8")

    def log(msg):
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        P(line)
        log_f.write(line + "\n")
        log_f.flush()

    P(f"{'='*70}")
    log(f"NSGA-II Multi-Objective: {clustering_name}")
    log(f"Objectives: LCC (min), LER (min)")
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
        total_carbon = 0.0

        if sum(e_cap.values()) > 0 or sum(p_cap.values()) > 0 or p_grid > 0:
            for td_idx in range(num_td):
                cost, ler, buy, sell, disc, carbon = solve_inner_model(
                    td_idx, e_cap, p_cap, p_grid, P_PV, P_LOAD, carbon_budget_daily=500
                )
                w = weights.get(td_idx, 0)
                total_run += w * cost
                total_ler += w * ler
                total_carbon += w * carbon
                for ess in ESS_TYPE_LIST:
                    daily_disc[ess] += w * disc.get(ess, 0.0)
        else:
            return (1e10, 1.0)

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

        # 归一化目标值
        lcc_norm = lcc / 1e7  # LCC 归一化到 ~10
        ler_norm = total_ler * 100  # LER 放大到 ~0-100

        return (lcc_norm, ler_norm)

    try:
        del creator.FitnessMulti; del creator.Individual
    except: pass

    creator.create("FitnessMulti", base.Fitness, weights=(-1.0, -1.0))
    creator.create("Individual", list, fitness=creator.FitnessMulti)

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
    tb.register("select", tools.selNSGA2)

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

    log(f"Evaluating initial population ({pop_size} individuals)...")
    t0 = time.time()
    for i, ind in enumerate(pop):
        fit = tb.evaluate(ind)
        ind.fitness.values = fit
        if (i + 1) % 5 == 0 or i == 0:
            log(f"  {i+1}/{pop_size}: LCC_norm={fit[0]:.2f}, LER_norm={fit[1]:.4f}")

    # NSGA-II 主循环
    for gen in range(1, n_gen + 1):
        offspring = algorithms.varAnd(pop, tb, cxpb=0.7, mutpb=0.3)

        invalid = [ind for ind in offspring if not ind.fitness.valid]
        for i, ind in enumerate(invalid):
            fit = tb.evaluate(ind)
            ind.fitness.values = fit

        pop = tb.select(pop + offspring, k=pop_size)

        # 获取帕累托前沿
        pareto = tools.sortNondominated(pop, k=len(pop), first_front_only=True)[0]

        if gen % 3 == 0 or gen == 1:
            elapsed = time.time() - t0
            log(f"Gen {gen:3d}: Pareto size={len(pareto)}, Elapsed={elapsed:.0f}s ({elapsed/60:.1f}min)")

    total_time = time.time() - t0
    log(f"\nOptimization done! Total: {total_time:.1f}s ({total_time/60:.1f}min)")

    # 最终帕累托前沿
    final_pareto = tools.sortNondominated(pop, k=len(pop), first_front_only=True)[0]
    log(f"Final Pareto front size: {len(final_pareto)}")

    # 保存帕累托解
    pareto_solutions = []
    log(f"\n{'='*70}")
    log("Pareto Front Solutions:")
    log(f"{'='*70}")
    log(f"{'#':<4} {'LCC(万元)':<15} {'LER':<15} {'Config':<30}")
    log("-" * 70)

    for i, ind in enumerate(final_pareto):
        lcc_norm, ler_norm = ind.fitness.values
        lcc = lcc_norm * 1e7
        ler = ler_norm / 100

        e_cap = {ess: max(0.0, ind[j]) for j, ess in enumerate(ESS_TYPE_LIST)}
        p_cap = {ess: max(0.0, ind[j + NUM_ESS]) for j, ess in enumerate(ESS_TYPE_LIST)}
        p_grid = max(0.0, ind[2 * NUM_ESS])

        config_str = f"LFP={e_cap['LFP_Battery']:.0f}/{p_cap['LFP_Battery']:.0f}, Grid={p_grid:.0f}"
        log(f"{i+1:<4} {lcc/1e4:<15.2f} {ler:<15.6f} {config_str:<30}")

        pareto_solutions.append({
            "lcc": lcc,
            "ler": ler,
            "ess_config": {
                ess: {"energy_capacity_kwh": e_cap[ess], "power_capacity_kw": p_cap[ess]}
                for ess in ESS_TYPE_LIST
            },
            "grid_capacity_kw": p_grid,
            "objectives": [lcc_norm, ler_norm]
        })

    result = {
        "clustering": clustering_name,
        "mode": "multi_objective_nsga2",
        "objectives": ["LCC", "LER"],
        "pareto_front_size": len(final_pareto),
        "pareto_solutions": pareto_solutions,
        "population_size": pop_size,
        "generations": n_gen,
        "runtime": total_time,
        "timestamp": datetime.now().isoformat()
    }

    with open(f"{output_dir}/mo_result.json", "w") as f:
        json.dump(result, f, indent=2)

    log(f"\nResult saved: {output_dir}/mo_result.json")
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

    run_mo_nsga2(
        clustering_name=args.clustering,
        pv_csv=pv, load_csv=load, weights=weights,
        output_dir=f"results_mo_{args.clustering.lower()}",
        pop_size=20, n_gen=15
    )


if __name__ == "__main__":
    main()
