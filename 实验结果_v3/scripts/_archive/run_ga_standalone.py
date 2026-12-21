#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
独立GA优化脚本 - 不依赖 run_optimization 函数
所有输出写入日志文件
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

NUM_ESS_TYPES = len(ESS_TYPE_LIST)
LER_THRESHOLD = 0.01
LER_PENALTY_BASE = 1e8
LER_PENALTY_FACTOR = 5e7


class Logger:
    def __init__(self, log_path):
        self.log_file = open(log_path, "w", encoding="utf-8")
        self.terminal = sys.stdout

    def write(self, message):
        self.terminal.write(message)
        self.log_file.write(message)
        self.log_file.flush()

    def flush(self):
        self.terminal.flush()
        self.log_file.flush()

    def close(self):
        self.log_file.close()


def run_ga_optimization(clustering_name, pv_csv, load_csv, weights,
                        output_dir, population_size=30, generations=25):
    log_path = f"{output_dir}/optimization_log.txt"
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    logger = Logger(log_path)
    sys.stdout = logger

    print(f"{'='*70}")
    print(f"GA Optimization: {clustering_name}")
    print(f"Start: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Pop={population_size}, Gen={generations}")
    print(f"{'='*70}")

    P_PV = pd.read_csv(pv_csv).values
    P_LOAD = pd.read_csv(load_csv).values
    num_td = P_PV.shape[0]
    print(f"Data: PV={P_PV.shape}, Load={P_LOAD.shape}")

    for td in range(num_td):
        total_pv = sum(max(0, P_PV[td, tp]) * TIME_STEP_HOURS for tp in range(96))
        total_load = sum(P_LOAD[td, tp] * TIME_STEP_HOURS for tp in range(96))
        print(f"  TD{td}: PV={total_pv:.1f}kWh, Load={total_load:.1f}kWh, W={weights.get(td, 0):.3f}")

    def evaluate(individual):
        e_cap = {ess: max(0.0, individual[i]) for i, ess in enumerate(ESS_TYPE_LIST)}
        p_cap = {ess: max(0.0, individual[i + NUM_ESS_TYPES]) for i, ess in enumerate(ESS_TYPE_LIST)}
        p_grid = max(0.0, individual[2 * NUM_ESS_TYPES])

        for ess in ESS_TYPE_LIST:
            max_rate = max(SYSTEM_PARAMS[ess]["CHARGE_RATE_MAX"],
                           SYSTEM_PARAMS[ess]["DISCHARGE_RATE_MAX"])
            if e_cap[ess] > 0 and p_cap[ess] > e_cap[ess] * max_rate:
                p_cap[ess] = e_cap[ess] * max_rate

        total_inv = 0.0
        total_om = 0.0
        total_rep = 0.0
        total_res = 0.0
        total_run = 0.0
        total_ler = 0.0

        for ess in ESS_TYPE_LIST:
            inv = SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap[ess] + \
                  SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap[ess]
            total_inv += inv
            total_om += SYSTEM_PARAMS[ess]["OM_COST_PER_KWH_DAILY"] * e_cap[ess] * 365 * MICROGRID_LIFE_SPAN_YEARS
            total_rep += SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * inv
            total_res += SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"] * inv

        total_inv += GRID_INV_COST_PER_KW * p_grid
        total_om += GRID_OM_COST_PER_YEAR * MICROGRID_LIFE_SPAN_YEARS

        daily_discharge = {ess: 0.0 for ess in ESS_TYPE_LIST}

        if sum(e_cap.values()) > 0 or sum(p_cap.values()) > 0 or p_grid > 0:
            for td_idx in range(num_td):
                cost, ler, _, _, disc, _ = solve_inner_model(
                    td_idx, e_cap, p_cap, p_grid, P_PV, P_LOAD,
                    carbon_budget_daily=500
                )
                w = weights.get(td_idx, 0)
                total_run += w * cost
                total_ler += w * ler
                for ess in ESS_TYPE_LIST:
                    daily_discharge[ess] += w * disc.get(ess, 0.0)
        else:
            return (1e10,)

        total_rep = 0.0
        total_res = 0.0
        for ess in ESS_TYPE_LIST:
            inv = SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap[ess] + \
                  SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap[ess]
            dyn = compute_dynamic_lifespan(ess, e_cap[ess], daily_discharge[ess])
            n_r = compute_num_replacements(dyn)
            total_rep += n_r * SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * inv
            rem = MICROGRID_LIFE_SPAN_YEARS - n_r * dyn
            if rem > 0 and dyn > 0:
                total_res += (rem / dyn) * SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"] * inv

        total_run_life = total_run * 365 * MICROGRID_LIFE_SPAN_YEARS
        lcc = total_inv + total_om + total_rep - total_res + total_run_life

        if total_ler > LER_THRESHOLD:
            lcc += LER_PENALTY_BASE + LER_PENALTY_FACTOR * (total_ler - LER_THRESHOLD)

        return (lcc,)

    try:
        if hasattr(creator, 'FitnessMin'):
            del creator.FitnessMin
        if hasattr(creator, 'Individual'):
            del creator.Individual
    except:
        pass

    creator.create("FitnessMin", base.Fitness, weights=(-1.0,))
    creator.create("Individual", list, fitness=creator.FitnessMin)

    toolbox = base.Toolbox()
    for i, ess in enumerate(ESS_TYPE_LIST):
        toolbox.register(f"e_{i}", random.uniform, 0, ESS_SEARCH_RANGES[ess]["E_MAX"])
    for i, ess in enumerate(ESS_TYPE_LIST):
        toolbox.register(f"p_{i}", random.uniform, 0, ESS_SEARCH_RANGES[ess]["P_MAX"])
    toolbox.register("g", random.uniform, 0, GRID_SEARCH_RANGE["P_GRID_MAX"])

    genes = (
        [getattr(toolbox, f"e_{i}") for i in range(NUM_ESS_TYPES)] +
        [getattr(toolbox, f"p_{i}") for i in range(NUM_ESS_TYPES)] +
        [toolbox.g]
    )
    toolbox.register("individual", tools.initCycle, creator.Individual, genes, n=1)
    toolbox.register("population", tools.initRepeat, list, toolbox.individual)
    toolbox.register("evaluate", evaluate)
    toolbox.register("mate", tools.cxBlend, alpha=0.5)
    toolbox.register("select", tools.selTournament, tournsize=3)

    def mutate(ind, indpb=0.2):
        for i, ess in enumerate(ESS_TYPE_LIST):
            if random.random() < indpb:
                ind[i] += random.gauss(0, ESS_SEARCH_RANGES[ess]["E_MAX"] * 0.1)
                ind[i] = max(0.0, min(ind[i], ESS_SEARCH_RANGES[ess]["E_MAX"]))
            if random.random() < indpb:
                ind[i + NUM_ESS_TYPES] += random.gauss(0, ESS_SEARCH_RANGES[ess]["P_MAX"] * 0.1)
                ind[i + NUM_ESS_TYPES] = max(0.0, min(ind[i + NUM_ESS_TYPES], ESS_SEARCH_RANGES[ess]["P_MAX"]))
        if random.random() < indpb:
            ind[2 * NUM_ESS_TYPES] += random.gauss(0, GRID_SEARCH_RANGE["P_GRID_MAX"] * 0.1)
            ind[2 * NUM_ESS_TYPES] = max(0.0, min(ind[2 * NUM_ESS_TYPES], GRID_SEARCH_RANGE["P_GRID_MAX"]))
        return (ind,)

    toolbox.register("mutate", mutate)

    print("\nCreating population...")
    pop = toolbox.population(n=population_size)
    hof = tools.HallOfFame(3)

    print("Evaluating initial population...")
    t_start = time.time()
    for i, ind in enumerate(pop):
        fit = toolbox.evaluate(ind)
        ind.fitness.values = fit
        if (i + 1) % 5 == 0 or i == 0:
            print(f"  {i+1}/{population_size}: LCC={fit[0]:,.0f}")

    hof.update(pop)
    best = tools.selBest(pop, 1)[0]
    print(f"Gen 0: Best LCC={best.fitness.values[0]:,.0f}")

    for gen in range(1, generations + 1):
        offspring = toolbox.select(pop, len(pop))
        offspring = list(map(toolbox.clone, offspring))

        for c1, c2 in zip(offspring[::2], offspring[1::2]):
            if random.random() < 0.7:
                toolbox.mate(c1, c2)
                del c1.fitness.values
                del c2.fitness.values

        for m in offspring:
            if random.random() < 0.3:
                toolbox.mutate(m)
                del m.fitness.values

        invalid = [ind for ind in offspring if not ind.fitness.valid]
        for i, ind in enumerate(invalid):
            fit = toolbox.evaluate(ind)
            ind.fitness.values = fit

        pop[:] = offspring
        hof.update(pop)
        best = tools.selBest(pop, 1)[0]
        elapsed = time.time() - t_start

        if gen % 5 == 0 or gen == 1:
            print(f"Gen {gen:3d}: Best LCC={best.fitness.values[0]:,.0f}, "
                  f"Elapsed={elapsed:.0f}s ({elapsed/60:.1f}min)")

    total_time = time.time() - t_start
    print(f"\nOptimization done! Total: {total_time:.1f}s ({total_time/60:.1f}min)")

    best = tools.selBest(pop, 1)[0]
    best_e = {ess: max(0.0, best[i]) for i, ess in enumerate(ESS_TYPE_LIST)}
    best_p = {ess: max(0.0, best[i + NUM_ESS_TYPES]) for i, ess in enumerate(ESS_TYPE_LIST)}
    best_g = max(0.0, best[2 * NUM_ESS_TYPES])

    print(f"\nBest LCC: {best.fitness.values[0]:,.2f}")
    print("Configuration:")
    for ess in ESS_TYPE_LIST:
        print(f"  {ess}: E={best_e[ess]:.1f}kWh, P={best_p[ess]:.1f}kW")
    print(f"  Grid: {best_g:.1f}kW")

    daily_discharge = {ess: 0.0 for ess in ESS_TYPE_LIST}
    total_ler = 0.0
    for td_idx in range(num_td):
        _, ler, _, _, disc, _ = solve_inner_model(
            td_idx, best_e, best_p, best_g, P_PV, P_LOAD, carbon_budget_daily=500
        )
        w = weights.get(td_idx, 0)
        total_ler += w * ler
        for ess in ESS_TYPE_LIST:
            daily_discharge[ess] += w * disc.get(ess, 0.0)

    print(f"LER: {total_ler:.6f}")

    result = {
        "clustering": clustering_name,
        "lcc": best.fitness.values[0],
        "ler": total_ler,
        "ess_config": {
            ess: {
                "energy_capacity_kwh": best_e[ess],
                "power_capacity_kw": best_p[ess]
            } for ess in ESS_TYPE_LIST
        },
        "grid_capacity_kw": best_g,
        "runtime": total_time,
        "population_size": population_size,
        "generations": generations,
        "timestamp": datetime.now().isoformat()
    }

    with open(f"{output_dir}/result.json", "w") as f:
        json.dump(result, f, indent=2)

    print(f"\nResult saved: {output_dir}/result.json")
    print(f"End: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    sys.stdout = logger.terminal
    logger.close()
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

    run_ga_optimization(
        clustering_name=args.clustering,
        pv_csv=pv,
        load_csv=load,
        weights=weights,
        output_dir=f"results_ga_{args.clustering.lower()}",
        population_size=30,
        generations=25
    )


if __name__ == "__main__":
    main()
