import numpy as np
import random
import time
import json
import os
import sys
import warnings
warnings.filterwarnings('ignore')

os.environ["OMP_NUM_THREADS"] = "1"

from bilevel_solver_v3_aging import (
    ESS_TYPES, SYSTEM_PARAMS, ESS_TYPE_LIST, NUM_ESS_TYPES,
    ESS_SEARCH_RANGES, GRID_SEARCH_RANGE,
    GRID_INV_COST_PER_KW, GRID_OM_COST_PER_YEAR,
    MICROGRID_LIFE_SPAN_YEARS, TIME_STEP_HOURS,
    COST_PER_SHORTAGE, COST_PER_CURTAILMENT,
    PRICE_BUY_96, PRICE_SELL_96,
    GRID_SELL_PRICE, CARBON_EMISSION_FACTOR, CARBON_TAX_RATE,
    solve_inner_model, compute_dynamic_lifespan, compute_num_replacements,
)
import pandas as pd


def evaluate_solution(e_cap_values, p_cap_values, p_grid_max,
                      P_PV_typical, P_LOAD_typical, weights, num_typical_days,
                      carbon_budget_daily=None, use_dynamic_lifespan=True,
                      ler_threshold=0.01, ler_penalty_base=1e8, ler_penalty_factor=5e7):
    for ess_type in ESS_TYPE_LIST:
        max_rate = max(SYSTEM_PARAMS[ess_type]["CHARGE_RATE_MAX"],
                       SYSTEM_PARAMS[ess_type]["DISCHARGE_RATE_MAX"])
        if e_cap_values[ess_type] > 0 and p_cap_values[ess_type] > e_cap_values[ess_type] * max_rate:
            p_cap_values[ess_type] = e_cap_values[ess_type] * max_rate

    total_inv_cost = 0.0
    total_om_cost = 0.0
    total_rep_cost = 0.0
    total_res_value = 0.0
    total_running_cost = 0.0
    total_weighted_ler = 0.0

    for ess in ESS_TYPE_LIST:
        ess_inv = SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap_values[ess] + \
                  SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap_values[ess]
        total_inv_cost += ess_inv
        total_om_cost += SYSTEM_PARAMS[ess]["OM_COST_PER_KWH_DAILY"] * e_cap_values[ess] * 365 * MICROGRID_LIFE_SPAN_YEARS
        total_rep_cost += SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * ess_inv
        total_res_value += SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"] * ess_inv

    grid_inv = GRID_INV_COST_PER_KW * p_grid_max
    grid_om = GRID_OM_COST_PER_YEAR * MICROGRID_LIFE_SPAN_YEARS
    total_inv_cost += grid_inv
    total_om_cost += grid_om

    weighted_daily_discharge = {ess: 0.0 for ess in ESS_TYPE_LIST}

    if sum(e_cap_values.values()) > 0 or sum(p_cap_values.values()) > 0 or p_grid_max > 0:
        for td_index in range(num_typical_days):
            inner_cost, ler, _, _, discharge_dict, _ = solve_inner_model(
                td_index, e_cap_values, p_cap_values, p_grid_max,
                P_PV_typical, P_LOAD_typical,
                carbon_budget_daily=carbon_budget_daily
            )
            w = weights.get(td_index, 0)
            total_running_cost += w * inner_cost
            total_weighted_ler += w * ler
            for ess in ESS_TYPE_LIST:
                weighted_daily_discharge[ess] += w * discharge_dict.get(ess, 0.0)
    else:
        return 1e10

    if use_dynamic_lifespan:
        total_rep_cost = 0.0
        total_res_value = 0.0
        for ess in ESS_TYPE_LIST:
            ess_inv = SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap_values[ess] + \
                      SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap_values[ess]
            dyn_life = compute_dynamic_lifespan(ess, e_cap_values[ess], weighted_daily_discharge[ess])
            n_repl = compute_num_replacements(dyn_life)
            total_rep_cost += n_repl * SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * ess_inv
            remaining_life = MICROGRID_LIFE_SPAN_YEARS - n_repl * dyn_life
            if remaining_life > 0 and dyn_life > 0:
                res_ratio = (remaining_life / dyn_life) * SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"]
            else:
                res_ratio = 0.0
            total_res_value += res_ratio * ess_inv

    total_running_cost_lifetime = total_running_cost * 365 * MICROGRID_LIFE_SPAN_YEARS
    total_lcc = (total_inv_cost + total_om_cost + total_rep_cost
                 - total_res_value + total_running_cost_lifetime)

    if total_weighted_ler > ler_threshold:
        total_lcc += ler_penalty_base + ler_penalty_factor * (total_weighted_ler - ler_threshold)

    return total_lcc


def decode_position(position):
    e_cap_values = {}
    p_cap_values = {}
    for i, ess_type in enumerate(ESS_TYPE_LIST):
        e_cap_values[ess_type] = max(0.0, position[i])
        p_cap_values[ess_type] = max(0.0, position[i + NUM_ESS_TYPES])
    p_grid_max = max(0.0, position[2 * NUM_ESS_TYPES])
    return e_cap_values, p_cap_values, p_grid_max


def clip_position(position):
    for i, ess_type in enumerate(ESS_TYPE_LIST):
        position[i] = max(0.0, min(position[i], ESS_SEARCH_RANGES[ess_type]["E_MAX"]))
        position[i + NUM_ESS_TYPES] = max(0.0, min(position[i + NUM_ESS_TYPES], ESS_SEARCH_RANGES[ess_type]["P_MAX"]))
    position[2 * NUM_ESS_TYPES] = max(0.0, min(position[2 * NUM_ESS_TYPES], GRID_SEARCH_RANGE["P_GRID_MAX"]))
    return position


def run_pso(method_name, pv_csv, load_csv, weights, output_dir,
            population_size=40, generations=30,
            w_start=0.9, w_end=0.4, c1=2.0, c2=2.0,
            carbon_budget_daily=None, use_dynamic_lifespan=True,
            ler_threshold=0.01, ler_penalty_base=1e8, ler_penalty_factor=5e7):
    P_PV_typical = pd.read_csv(pv_csv).values
    P_LOAD_typical = pd.read_csv(load_csv).values
    num_typical_days = P_PV_typical.shape[0]

    dim = 2 * NUM_ESS_TYPES + 1

    print(f"\n{'='*70}")
    print(f"  PSO: {method_name}")
    print(f"{'='*70}")
    print(f"Pop={population_size}, Gen={generations}, w=[{w_start},{w_end}], c1={c1}, c2={c2}")

    lb = []
    ub = []
    for ess_type in ESS_TYPE_LIST:
        lb.append(0.0)
        ub.append(ESS_SEARCH_RANGES[ess_type]["E_MAX"])
    for ess_type in ESS_TYPE_LIST:
        lb.append(0.0)
        ub.append(ESS_SEARCH_RANGES[ess_type]["P_MAX"])
    lb.append(0.0)
    ub.append(GRID_SEARCH_RANGE["P_GRID_MAX"])

    lb = np.array(lb)
    ub = np.array(ub)

    positions = np.random.uniform(lb, ub, (population_size, dim))
    velocities = np.random.uniform(-(ub - lb) * 0.1, (ub - lb) * 0.1, (population_size, dim))

    fitness = np.full(population_size, 1e10)
    pbest_positions = positions.copy()
    pbest_fitness = np.full(population_size, 1e10)

    total_start_time = time.time()
    log_lines = []

    for i in range(population_size):
        e_cap, p_cap, pg = decode_position(positions[i])
        fitness[i] = evaluate_solution(
            e_cap, p_cap, pg, P_PV_typical, P_LOAD_typical, weights, num_typical_days,
            carbon_budget_daily, use_dynamic_lifespan, ler_threshold, ler_penalty_base, ler_penalty_factor
        )
        pbest_positions[i] = positions[i].copy()
        pbest_fitness[i] = fitness[i]

    gbest_idx = np.argmin(pbest_fitness)
    gbest_position = pbest_positions[gbest_idx].copy()
    gbest_fitness = pbest_fitness[gbest_idx]

    log_line = f"Gen   0 | Best LCC: {gbest_fitness:,.2f} | Avg: {np.mean(fitness):,.2f} | Time: 0.0s"
    print(log_line)
    log_lines.append(log_line)

    for gen in range(1, generations):
        gen_start = time.time()
        w = w_start - (w_start - w_end) * gen / generations

        for i in range(population_size):
            r1 = np.random.random(dim)
            r2 = np.random.random(dim)
            velocities[i] = (w * velocities[i]
                             + c1 * r1 * (pbest_positions[i] - positions[i])
                             + c2 * r2 * (gbest_position - positions[i]))

            max_vel = (ub - lb) * 0.2
            velocities[i] = np.clip(velocities[i], -max_vel, max_vel)

            positions[i] = positions[i] + velocities[i]
            positions[i] = clip_position(positions[i])

            e_cap, p_cap, pg = decode_position(positions[i])
            fit = evaluate_solution(
                e_cap, p_cap, pg, P_PV_typical, P_LOAD_typical, weights, num_typical_days,
                carbon_budget_daily, use_dynamic_lifespan, ler_threshold, ler_penalty_base, ler_penalty_factor
            )
            fitness[i] = fit

            if fit < pbest_fitness[i]:
                pbest_fitness[i] = fit
                pbest_positions[i] = positions[i].copy()

            if fit < gbest_fitness:
                gbest_fitness = fit
                gbest_position = positions[i].copy()

        gen_time = time.time() - gen_start
        log_line = f"Gen {gen:3d} | Best LCC: {gbest_fitness:,.2f} | Avg: {np.mean(fitness):,.2f} | Time: {gen_time:.1f}s"
        print(log_line)
        log_lines.append(log_line)

    total_time = time.time() - total_start_time
    print(f"\nPSO done! Total time: {total_time:.1f}s ({total_time / 60:.1f}min)")

    best_e_cap, best_p_cap, best_p_grid_max = decode_position(gbest_position)
    best_lcc = gbest_fitness

    final_weighted_ler = 0.0
    per_day_ler = {}
    per_day_grid_buy = {}
    per_day_grid_sell = {}
    per_day_carbon = {}
    weighted_daily_discharge = {ess: 0.0 for ess in ESS_TYPE_LIST}

    for td_index in range(num_typical_days):
        _, ler, gb, gs, dd, co2 = solve_inner_model(
            td_index, best_e_cap, best_p_cap, best_p_grid_max,
            P_PV_typical, P_LOAD_typical, carbon_budget_daily
        )
        w = weights.get(td_index, 0)
        final_weighted_ler += w * ler
        per_day_ler[td_index] = ler
        per_day_grid_buy[td_index] = gb
        per_day_grid_sell[td_index] = gs
        per_day_carbon[td_index] = co2
        for ess in ESS_TYPE_LIST:
            weighted_daily_discharge[ess] += w * dd.get(ess, 0.0)

    ess_lifespan_info = {}
    for ess in ESS_TYPE_LIST:
        dyn_life = compute_dynamic_lifespan(ess, best_e_cap[ess], weighted_daily_discharge[ess])
        n_repl = compute_num_replacements(dyn_life)
        annual_cycles = (weighted_daily_discharge[ess] * 365 /
                        (best_e_cap[ess] * (SYSTEM_PARAMS[ess]["SOC_MAX"] - SYSTEM_PARAMS[ess]["SOC_MIN"]))
                        if best_e_cap[ess] > 0 else 0)
        ess_lifespan_info[ess] = {
            "dynamic_lifespan_years": dyn_life,
            "annual_cycles": annual_cycles,
            "num_replacements": n_repl,
            "daily_discharge_kwh": weighted_daily_discharge[ess],
        }

    result = {
        "algorithm": "PSO",
        "method": method_name,
        "lcc": best_lcc,
        "weighted_ler": final_weighted_ler,
        "e_cap": best_e_cap,
        "p_cap": best_p_cap,
        "p_grid_max": best_p_grid_max,
        "ess_lifespan_info": ess_lifespan_info,
        "per_day_ler": per_day_ler,
        "per_day_grid_buy": per_day_grid_buy,
        "per_day_grid_sell": per_day_grid_sell,
        "per_day_carbon": per_day_carbon,
        "total_time": total_time,
        "log": log_lines,
    }

    print(f"\n--- PSO {method_name} Results ---")
    print(f"LCC: {best_lcc:,.2f}, LER: {final_weighted_ler*100:.4f}%, Grid: {best_p_grid_max:.1f}kW")

    method_dir = os.path.join(output_dir, method_name)
    os.makedirs(method_dir, exist_ok=True)
    with open(os.path.join(method_dir, "pso_results.txt"), "w", encoding="utf-8") as f:
        f.write(f"Algorithm: PSO\nMethod: {method_name}\n")
        f.write(f"LCC: {best_lcc:,.2f}\nLER: {final_weighted_ler*100:.4f}%\nGrid: {best_p_grid_max:.1f}kW\n")
        for ess in ESS_TYPE_LIST:
            info = ess_lifespan_info[ess]
            if best_e_cap[ess] > 0:
                f.write(f"  {ESS_TYPES[ess]}: E={best_e_cap[ess]:.1f}kWh, P={best_p_cap[ess]:.1f}kW, "
                        f"Life={info['dynamic_lifespan_years']:.1f}yr, Repl={info['num_replacements']}\n")
        f.write(f"\nTotal time: {total_time:.1f}s\n")
    with open(os.path.join(method_dir, "pso_log.txt"), "w", encoding="utf-8") as f:
        for line in log_lines:
            f.write(line + "\n")

    return result


def run_de(method_name, pv_csv, load_csv, weights, output_dir,
           population_size=40, generations=30,
           F=0.8, CR=0.9,
           carbon_budget_daily=None, use_dynamic_lifespan=True,
           ler_threshold=0.01, ler_penalty_base=1e8, ler_penalty_factor=5e7):
    P_PV_typical = pd.read_csv(pv_csv).values
    P_LOAD_typical = pd.read_csv(load_csv).values
    num_typical_days = P_PV_typical.shape[0]

    dim = 2 * NUM_ESS_TYPES + 1

    print(f"\n{'='*70}")
    print(f"  DE: {method_name}")
    print(f"{'='*70}")
    print(f"Pop={population_size}, Gen={generations}, F={F}, CR={CR}")

    lb = []
    ub = []
    for ess_type in ESS_TYPE_LIST:
        lb.append(0.0)
        ub.append(ESS_SEARCH_RANGES[ess_type]["E_MAX"])
    for ess_type in ESS_TYPE_LIST:
        lb.append(0.0)
        ub.append(ESS_SEARCH_RANGES[ess_type]["P_MAX"])
    lb.append(0.0)
    ub.append(GRID_SEARCH_RANGE["P_GRID_MAX"])

    lb = np.array(lb)
    ub = np.array(ub)

    population = np.random.uniform(lb, ub, (population_size, dim))

    fitness = np.full(population_size, 1e10)
    for i in range(population_size):
        e_cap, p_cap, pg = decode_position(population[i])
        fitness[i] = evaluate_solution(
            e_cap, p_cap, pg, P_PV_typical, P_LOAD_typical, weights, num_typical_days,
            carbon_budget_daily, use_dynamic_lifespan, ler_threshold, ler_penalty_base, ler_penalty_factor
        )

    total_start_time = time.time()
    log_lines = []

    best_idx = np.argmin(fitness)
    best_fitness = fitness[best_idx]

    log_line = f"Gen   0 | Best LCC: {best_fitness:,.2f} | Avg: {np.mean(fitness):,.2f} | Time: 0.0s"
    print(log_line)
    log_lines.append(log_line)

    for gen in range(1, generations):
        gen_start = time.time()

        for i in range(population_size):
            candidates = list(range(population_size))
            candidates.remove(i)
            r1, r2, r3 = random.sample(candidates, 3)

            j_rand = random.randint(0, dim - 1)
            trial = np.copy(population[i])

            for j in range(dim):
                if random.random() < CR or j == j_rand:
                    trial[j] = population[r1][j] + F * (population[r2][j] - population[r3][j])

            trial = np.clip(trial, lb, ub)
            trial = clip_position(trial)

            e_cap, p_cap, pg = decode_position(trial)
            trial_fit = evaluate_solution(
                e_cap, p_cap, pg, P_PV_typical, P_LOAD_typical, weights, num_typical_days,
                carbon_budget_daily, use_dynamic_lifespan, ler_threshold, ler_penalty_base, ler_penalty_factor
            )

            if trial_fit <= fitness[i]:
                population[i] = trial
                fitness[i] = trial_fit

        best_idx = np.argmin(fitness)
        best_fitness = fitness[best_idx]
        gen_time = time.time() - gen_start

        log_line = f"Gen {gen:3d} | Best LCC: {best_fitness:,.2f} | Avg: {np.mean(fitness):,.2f} | Time: {gen_time:.1f}s"
        print(log_line)
        log_lines.append(log_line)

    total_time = time.time() - total_start_time
    print(f"\nDE done! Total time: {total_time:.1f}s ({total_time / 60:.1f}min)")

    best_e_cap, best_p_cap, best_p_grid_max = decode_position(population[best_idx])
    best_lcc = best_fitness

    final_weighted_ler = 0.0
    per_day_ler = {}
    per_day_grid_buy = {}
    per_day_grid_sell = {}
    per_day_carbon = {}
    weighted_daily_discharge = {ess: 0.0 for ess in ESS_TYPE_LIST}

    for td_index in range(num_typical_days):
        _, ler, gb, gs, dd, co2 = solve_inner_model(
            td_index, best_e_cap, best_p_cap, best_p_grid_max,
            P_PV_typical, P_LOAD_typical, carbon_budget_daily
        )
        w = weights.get(td_index, 0)
        final_weighted_ler += w * ler
        per_day_ler[td_index] = ler
        per_day_grid_buy[td_index] = gb
        per_day_grid_sell[td_index] = gs
        per_day_carbon[td_index] = co2
        for ess in ESS_TYPE_LIST:
            weighted_daily_discharge[ess] += w * dd.get(ess, 0.0)

    ess_lifespan_info = {}
    for ess in ESS_TYPE_LIST:
        dyn_life = compute_dynamic_lifespan(ess, best_e_cap[ess], weighted_daily_discharge[ess])
        n_repl = compute_num_replacements(dyn_life)
        annual_cycles = (weighted_daily_discharge[ess] * 365 /
                        (best_e_cap[ess] * (SYSTEM_PARAMS[ess]["SOC_MAX"] - SYSTEM_PARAMS[ess]["SOC_MIN"]))
                        if best_e_cap[ess] > 0 else 0)
        ess_lifespan_info[ess] = {
            "dynamic_lifespan_years": dyn_life,
            "annual_cycles": annual_cycles,
            "num_replacements": n_repl,
            "daily_discharge_kwh": weighted_daily_discharge[ess],
        }

    result = {
        "algorithm": "DE",
        "method": method_name,
        "lcc": best_lcc,
        "weighted_ler": final_weighted_ler,
        "e_cap": best_e_cap,
        "p_cap": best_p_cap,
        "p_grid_max": best_p_grid_max,
        "ess_lifespan_info": ess_lifespan_info,
        "per_day_ler": per_day_ler,
        "per_day_grid_buy": per_day_grid_buy,
        "per_day_grid_sell": per_day_grid_sell,
        "per_day_carbon": per_day_carbon,
        "total_time": total_time,
        "log": log_lines,
    }

    print(f"\n--- DE {method_name} Results ---")
    print(f"LCC: {best_lcc:,.2f}, LER: {final_weighted_ler*100:.4f}%, Grid: {best_p_grid_max:.1f}kW")

    method_dir = os.path.join(output_dir, method_name)
    os.makedirs(method_dir, exist_ok=True)
    with open(os.path.join(method_dir, "de_results.txt"), "w", encoding="utf-8") as f:
        f.write(f"Algorithm: DE\nMethod: {method_name}\n")
        f.write(f"LCC: {best_lcc:,.2f}\nLER: {final_weighted_ler*100:.4f}%\nGrid: {best_p_grid_max:.1f}kW\n")
        for ess in ESS_TYPE_LIST:
            info = ess_lifespan_info[ess]
            if best_e_cap[ess] > 0:
                f.write(f"  {ESS_TYPES[ess]}: E={best_e_cap[ess]:.1f}kWh, P={best_p_cap[ess]:.1f}kW, "
                        f"Life={info['dynamic_lifespan_years']:.1f}yr, Repl={info['num_replacements']}\n")
        f.write(f"\nTotal time: {total_time:.1f}s\n")
    with open(os.path.join(method_dir, "de_log.txt"), "w", encoding="utf-8") as f:
        for line in log_lines:
            f.write(line + "\n")

    return result


if __name__ == "__main__":
    OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = OUTPUT_DIR

    with open(os.path.join(DATA_DIR, "clustering_weights.json"), "r") as f:
        weights_data = json.load(f)

    all_results = []

    for method_info in [
        {"name": "K-means", "key": "kmeans"},
        {"name": "Hierarchical", "key": "hierarchical"},
        {"name": "DBSCAN", "key": "dbscan"},
    ]:
        pv_csv = os.path.join(DATA_DIR, f"typical_pv_{method_info['key']}.csv")
        load_csv = os.path.join(DATA_DIR, f"typical_load_{method_info['key']}.csv")
        weights = {int(k): v for k, v in weights_data[method_info["key"]].items()}

        if not os.path.exists(pv_csv):
            continue

        pso_result = run_pso(
            method_name=method_info["name"],
            pv_csv=pv_csv, load_csv=load_csv, weights=weights,
            output_dir=OUTPUT_DIR,
            population_size=40, generations=30,
            carbon_budget_daily=500, use_dynamic_lifespan=True,
        )
        all_results.append(pso_result)

        de_result = run_de(
            method_name=method_info["name"],
            pv_csv=pv_csv, load_csv=load_csv, weights=weights,
            output_dir=OUTPUT_DIR,
            population_size=40, generations=30,
            carbon_budget_daily=500, use_dynamic_lifespan=True,
        )
        all_results.append(de_result)

    print("\n" + "=" * 80)
    print("  Phase4 - Algorithm Comparison: PSO vs DE")
    print("=" * 80)

    print(f"\n{'Algorithm':<10} {'Method':<14} {'LCC':>14} {'LER':>10} {'GridMax':>10} {'Time(min)':>10}")
    print("-" * 72)
    for r in all_results:
        print(f"{r['algorithm']:<10} {r['method']:<14} {r['lcc']:>14,.2f} "
              f"{r['weighted_ler']*100:>9.4f}% {r['p_grid_max']:>10.1f} "
              f"{r['total_time']/60:>10.1f}")

    comparison = {"phase": "4_algorithm_comparison", "results": []}
    for r in all_results:
        comparison["results"].append({
            "algorithm": r["algorithm"],
            "method": r["method"],
            "lcc": r["lcc"],
            "weighted_ler": r["weighted_ler"],
            "e_cap": r["e_cap"],
            "p_cap": r["p_cap"],
            "p_grid_max": r["p_grid_max"],
            "ess_lifespan_info": r["ess_lifespan_info"],
            "total_time": r["total_time"],
        })

    with open(os.path.join(OUTPUT_DIR, "phase4_comparison.json"), "w", encoding="utf-8") as f:
        json.dump(comparison, f, indent=2, ensure_ascii=False, default=str)
    print(f"\nResults saved: phase4_comparison.json")
