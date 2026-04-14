try:
    import pyomo.environ as pyo
except ModuleNotFoundError:
    print("Pyomo not found. pip install pyomo")
    exit()
import pandas as pd
import numpy as np
import random
from deap import base, creator, tools
import os
import sys
import time
import json
import warnings
warnings.filterwarnings('ignore')

os.environ["OMP_NUM_THREADS"] = "1"

ESS_TYPES = {
    "LFP_Battery": "LFP",
    "VRB_Battery": "VRB",
    "H2_FuelCell": "H2-FC",
    "Supercapacitor": "SC",
    "Flywheel": "FW"
}

SYSTEM_PARAMS = {
    "LFP_Battery": {
        "INV_COST_PER_KWH": 850, "INV_COST_PER_KW": 500,
        "OM_COST_PER_KWH_DAILY": 0.001, "REP_COST_RATIO": 0.8, "RES_VALUE_RATIO": 0.1,
        "LIFE_SPAN_YEARS": 10, "EFFICIENCY_CHARGE": 0.9, "EFFICIENCY_DISCHARGE": 0.9,
        "SOC_MIN": 0.2, "SOC_MAX": 0.9, "CHARGE_RATE_MAX": 0.5, "DISCHARGE_RATE_MAX": 0.5,
    },
    "VRB_Battery": {
        "INV_COST_PER_KWH": 3800, "INV_COST_PER_KW": 1500,
        "OM_COST_PER_KWH_DAILY": 0.002, "REP_COST_RATIO": 0.7, "RES_VALUE_RATIO": 0.15,
        "LIFE_SPAN_YEARS": 15, "EFFICIENCY_CHARGE": 0.8, "EFFICIENCY_DISCHARGE": 0.8,
        "SOC_MIN": 0.1, "SOC_MAX": 0.95, "CHARGE_RATE_MAX": 0.2, "DISCHARGE_RATE_MAX": 0.2,
    },
    "H2_FuelCell": {
        "INV_COST_PER_KWH": 5000, "INV_COST_PER_KW": 3000,
        "OM_COST_PER_KWH_DAILY": 0.005, "REP_COST_RATIO": 0.6, "RES_VALUE_RATIO": 0.05,
        "LIFE_SPAN_YEARS": 20, "EFFICIENCY_CHARGE": 0.6, "EFFICIENCY_DISCHARGE": 0.5,
        "SOC_MIN": 0.05, "SOC_MAX": 0.98, "CHARGE_RATE_MAX": 0.1, "DISCHARGE_RATE_MAX": 0.1,
    },
    "Supercapacitor": {
        "INV_COST_PER_KWH": 10000, "INV_COST_PER_KW": 2000,
        "OM_COST_PER_KWH_DAILY": 0.0005, "REP_COST_RATIO": 0.9, "RES_VALUE_RATIO": 0.02,
        "LIFE_SPAN_YEARS": 20, "EFFICIENCY_CHARGE": 0.95, "EFFICIENCY_DISCHARGE": 0.95,
        "SOC_MIN": 0.01, "SOC_MAX": 0.99, "CHARGE_RATE_MAX": 10, "DISCHARGE_RATE_MAX": 10,
    },
    "Flywheel": {
        "INV_COST_PER_KWH": 8000, "INV_COST_PER_KW": 2500,
        "OM_COST_PER_KWH_DAILY": 0.001, "REP_COST_RATIO": 0.75, "RES_VALUE_RATIO": 0.08,
        "LIFE_SPAN_YEARS": 20, "EFFICIENCY_CHARGE": 0.9, "EFFICIENCY_DISCHARGE": 0.9,
        "SOC_MIN": 0.1, "SOC_MAX": 0.9, "CHARGE_RATE_MAX": 5, "DISCHARGE_RATE_MAX": 5,
    }
}

MICROGRID_LIFE_SPAN_YEARS = 20
TIME_STEP_HOURS = 0.25
COST_PER_SHORTAGE = 1000
COST_PER_CURTAILMENT = 0.1

ESS_TYPE_LIST = list(ESS_TYPES.keys())
NUM_ESS_TYPES = len(ESS_TYPE_LIST)

ESS_SEARCH_RANGES = {
    "LFP_Battery":     {"E_MAX": 6000, "P_MAX": 800},
    "VRB_Battery":     {"E_MAX": 2000, "P_MAX": 500},
    "H2_FuelCell":     {"E_MAX": 3000, "P_MAX": 800},
    "Supercapacitor":  {"E_MAX": 500,  "P_MAX": 200},
    "Flywheel":        {"E_MAX": 1000, "P_MAX": 400},
}

GRID_SEARCH_RANGE = {"P_GRID_MAX": 500}

GRID_INV_COST_PER_KW = 800
GRID_OM_COST_PER_YEAR = 10000

GRID_SELL_PRICE = 0.30

TOU_PRICES = {}
for h in range(24):
    if 23 <= h or h < 7:
        TOU_PRICES[h] = 0.35
    elif 7 <= h < 10:
        TOU_PRICES[h] = 0.70
    elif 10 <= h < 15:
        TOU_PRICES[h] = 1.20
    elif 15 <= h < 18:
        TOU_PRICES[h] = 0.70
    elif 18 <= h < 21:
        TOU_PRICES[h] = 1.50
    else:
        TOU_PRICES[h] = 0.35

PRICE_BUY_96 = []
PRICE_SELL_96 = []
for h in range(24):
    for q in range(4):
        PRICE_BUY_96.append(TOU_PRICES[h])
        PRICE_SELL_96.append(GRID_SELL_PRICE)


def solve_inner_model(td_index, e_cap_values, p_cap_values, p_grid_max,
                      P_PV_typical, P_LOAD_typical):
    m = pyo.ConcreteModel()
    m.ESS_TYPES = pyo.Set(initialize=ESS_TYPE_LIST)
    m.TIME_POINTS = pyo.RangeSet(0, 95)

    m.P_ES_charge = pyo.Var(m.ESS_TYPES, m.TIME_POINTS, within=pyo.NonNegativeReals)
    m.P_ES_discharge = pyo.Var(m.ESS_TYPES, m.TIME_POINTS, within=pyo.NonNegativeReals)
    m.SOC = pyo.Var(m.ESS_TYPES, m.TIME_POINTS, within=pyo.NonNegativeReals)
    m.P_curtailment = pyo.Var(m.TIME_POINTS, within=pyo.NonNegativeReals)
    m.P_shortage = pyo.Var(m.TIME_POINTS, within=pyo.NonNegativeReals)

    m.P_grid_buy = pyo.Var(m.TIME_POINTS, within=pyo.NonNegativeReals)
    m.P_grid_sell = pyo.Var(m.TIME_POINTS, within=pyo.NonNegativeReals)

    m.E_CAP_PARAM = pyo.Param(m.ESS_TYPES, initialize=e_cap_values, mutable=True)
    m.P_CAP_PARAM = pyo.Param(m.ESS_TYPES, initialize=p_cap_values, mutable=True)
    m.P_GRID_MAX_PARAM = pyo.Param(initialize=p_grid_max, mutable=True)

    def inner_obj_rule(model):
        shortage_cost = sum(
            model.P_shortage[tp] * COST_PER_SHORTAGE * TIME_STEP_HOURS
            for tp in model.TIME_POINTS
        )
        curtailment_cost = sum(
            model.P_curtailment[tp] * COST_PER_CURTAILMENT * TIME_STEP_HOURS
            for tp in model.TIME_POINTS
        )
        grid_buy_cost = sum(
            model.P_grid_buy[tp] * PRICE_BUY_96[tp] * TIME_STEP_HOURS
            for tp in model.TIME_POINTS
        )
        grid_sell_revenue = sum(
            model.P_grid_sell[tp] * PRICE_SELL_96[tp] * TIME_STEP_HOURS
            for tp in model.TIME_POINTS
        )
        cycling_penalty = sum(
            (model.P_ES_charge[ess, tp] + model.P_ES_discharge[ess, tp]) * 0.01 * TIME_STEP_HOURS
            for ess in model.ESS_TYPES
            for tp in model.TIME_POINTS
        )
        return shortage_cost + curtailment_cost + grid_buy_cost - grid_sell_revenue + cycling_penalty
    m.objective = pyo.Objective(rule=inner_obj_rule, sense=pyo.minimize)

    def charge_power_limit_inner(model, ess, tp):
        return model.P_ES_charge[ess, tp] <= model.P_CAP_PARAM[ess]
    m.charge_power_limit = pyo.Constraint(m.ESS_TYPES, m.TIME_POINTS, rule=charge_power_limit_inner)

    def discharge_power_limit_inner(model, ess, tp):
        return model.P_ES_discharge[ess, tp] <= model.P_CAP_PARAM[ess]
    m.discharge_power_limit = pyo.Constraint(m.ESS_TYPES, m.TIME_POINTS, rule=discharge_power_limit_inner)

    def charge_rate_limit_inner(model, ess, tp):
        return model.P_ES_charge[ess, tp] <= model.E_CAP_PARAM[ess] * SYSTEM_PARAMS[ess]["CHARGE_RATE_MAX"]
    m.charge_rate_limit = pyo.Constraint(m.ESS_TYPES, m.TIME_POINTS, rule=charge_rate_limit_inner)

    def discharge_rate_limit_inner(model, ess, tp):
        return model.P_ES_discharge[ess, tp] <= model.E_CAP_PARAM[ess] * SYSTEM_PARAMS[ess]["DISCHARGE_RATE_MAX"]
    m.discharge_rate_limit = pyo.Constraint(m.ESS_TYPES, m.TIME_POINTS, rule=discharge_rate_limit_inner)

    def soc_update_inner(model, ess, tp):
        if tp == 0:
            return model.SOC[ess, tp] == model.E_CAP_PARAM[ess] * (SYSTEM_PARAMS[ess]["SOC_MIN"] + SYSTEM_PARAMS[ess]["SOC_MAX"]) / 2
        else:
            return model.SOC[ess, tp] == (
                model.SOC[ess, tp - 1]
                + model.P_ES_charge[ess, tp] * SYSTEM_PARAMS[ess]["EFFICIENCY_CHARGE"] * TIME_STEP_HOURS
                - model.P_ES_discharge[ess, tp] / SYSTEM_PARAMS[ess]["EFFICIENCY_DISCHARGE"] * TIME_STEP_HOURS
            )
    m.soc_update = pyo.Constraint(m.ESS_TYPES, m.TIME_POINTS, rule=soc_update_inner)

    def soc_min_inner(model, ess, tp):
        return model.SOC[ess, tp] >= model.E_CAP_PARAM[ess] * SYSTEM_PARAMS[ess]["SOC_MIN"]
    m.soc_min = pyo.Constraint(m.ESS_TYPES, m.TIME_POINTS, rule=soc_min_inner)

    def soc_max_inner(model, ess, tp):
        return model.SOC[ess, tp] <= model.E_CAP_PARAM[ess] * SYSTEM_PARAMS[ess]["SOC_MAX"]
    m.soc_max = pyo.Constraint(m.ESS_TYPES, m.TIME_POINTS, rule=soc_max_inner)

    def grid_buy_limit(model, tp):
        return model.P_grid_buy[tp] <= model.P_GRID_MAX_PARAM
    m.grid_buy_limit = pyo.Constraint(m.TIME_POINTS, rule=grid_buy_limit)

    def grid_sell_limit(model, tp):
        return model.P_grid_sell[tp] <= model.P_GRID_MAX_PARAM
    m.grid_sell_limit = pyo.Constraint(m.TIME_POINTS, rule=grid_sell_limit)

    def power_balance_inner(model, tp):
        total_ess_net_power = sum(
            model.P_ES_discharge[ess, tp] - model.P_ES_charge[ess, tp]
            for ess in model.ESS_TYPES
        )
        P_pv_current = max(0.0, P_PV_typical[td_index, tp])
        return (P_pv_current + total_ess_net_power
                + model.P_grid_buy[tp] - model.P_grid_sell[tp]
                + model.P_shortage[tp]
                == P_LOAD_typical[td_index, tp] + model.P_curtailment[tp])
    m.power_balance = pyo.Constraint(m.TIME_POINTS, rule=power_balance_inner)

    solver = pyo.SolverFactory("glpk")
    solver.options['tmlim'] = 10
    solver.options['mipgap'] = 0.05

    try:
        results = solver.solve(m, tee=False)
    except Exception:
        return 1e10, 1.0, 0.0, 0.0, 0.0

    if (results.solver.status == pyo.SolverStatus.ok) and (
        results.solver.termination_condition == pyo.TerminationCondition.optimal or
        results.solver.termination_condition == pyo.TerminationCondition.feasible
    ):
        inner_cost = pyo.value(m.objective)
        total_shortage_energy = sum(
            max(0.0, pyo.value(m.P_shortage[tp])) * TIME_STEP_HOURS
            for tp in m.TIME_POINTS
        )
        total_load_energy = sum(
            P_LOAD_typical[td_index, tp] * TIME_STEP_HOURS
            for tp in m.TIME_POINTS
        )
        ler = max(0.0, total_shortage_energy / total_load_energy) if total_load_energy > 0 else 0.0

        total_grid_buy_energy = sum(
            max(0.0, pyo.value(m.P_grid_buy[tp])) * TIME_STEP_HOURS
            for tp in m.TIME_POINTS
        )
        total_grid_sell_energy = sum(
            max(0.0, pyo.value(m.P_grid_sell[tp])) * TIME_STEP_HOURS
            for tp in m.TIME_POINTS
        )

        total_discharge_energy = 0.0
        for ess in ESS_TYPE_LIST:
            for tp in m.TIME_POINTS:
                total_discharge_energy += max(0.0, pyo.value(m.P_ES_discharge[ess, tp])) * TIME_STEP_HOURS
    else:
        inner_cost = 1e10
        ler = 1.0
        total_grid_buy_energy = 0.0
        total_grid_sell_energy = 0.0
        total_discharge_energy = 0.0

    return inner_cost, ler, total_grid_buy_energy, total_grid_sell_energy, total_discharge_energy


def run_optimization(method_name, pv_csv, load_csv, weights, output_dir,
                     population_size=40, generations=30, cxpb=0.7, mutpb=0.3,
                     ler_threshold=0.01, ler_penalty_base=1e8, ler_penalty_factor=5e7,
                     num_elite=2):
    print("\n" + "=" * 70)
    print(f"  Phase1 - Grid Interaction Optimization: {method_name}")
    print("=" * 70)

    P_PV_typical = pd.read_csv(pv_csv).values
    P_LOAD_typical = pd.read_csv(load_csv).values
    num_typical_days = P_PV_typical.shape[0]

    print(f"Typical days: {num_typical_days}")
    print(f"Weights: {weights}")
    for td in range(num_typical_days):
        total_pv = sum(max(0, P_PV_typical[td, tp]) * TIME_STEP_HOURS for tp in range(96))
        total_load = sum(P_LOAD_typical[td, tp] * TIME_STEP_HOURS for tp in range(96))
        print(f"  TD{td}: PV={total_pv:.1f}kWh, Load={total_load:.1f}kWh, "
              f"Gap={total_load - total_pv:.1f}kWh, W={weights.get(td, 0):.3f}")

    print(f"\nGrid TOU prices (buy/sell):")
    for period, price in [("Valley 23-07", 0.35), ("Flat 07-10", 0.70),
                          ("Peak 10-15", 1.20), ("Flat 15-18", 0.70),
                          ("Spike 18-21", 1.50), ("Valley 21-23", 0.35)]:
        print(f"  {period}: Buy={price:.2f}, Sell={GRID_SELL_PRICE:.2f}")

    try:
        if hasattr(creator, 'FitnessMin'):
            del creator.FitnessMin
        if hasattr(creator, 'Individual'):
            del creator.Individual
    except AttributeError:
        pass

    creator.create("FitnessMin", base.Fitness, weights=(-1.0,))
    creator.create("Individual", list, fitness=creator.FitnessMin)

    toolbox = base.Toolbox()

    for i, ess_type in enumerate(ESS_TYPE_LIST):
        toolbox.register(f"attr_e_cap_{i}", random.uniform, 0, ESS_SEARCH_RANGES[ess_type]["E_MAX"])
    for i, ess_type in enumerate(ESS_TYPE_LIST):
        toolbox.register(f"attr_p_cap_{i}", random.uniform, 0, ESS_SEARCH_RANGES[ess_type]["P_MAX"])
    toolbox.register("attr_p_grid_max", random.uniform, 0, GRID_SEARCH_RANGE["P_GRID_MAX"])

    gene_generators = (
        list(getattr(toolbox, f"attr_e_cap_{i}") for i in range(NUM_ESS_TYPES)) +
        list(getattr(toolbox, f"attr_p_cap_{i}") for i in range(NUM_ESS_TYPES)) +
        [toolbox.attr_p_grid_max]
    )
    toolbox.register("individual", tools.initCycle, creator.Individual, gene_generators, n=1)
    toolbox.register("population", tools.initRepeat, list, toolbox.individual)

    def evaluate_individual(individual):
        e_cap_values = {ess_type: max(0.0, individual[i]) for i, ess_type in enumerate(ESS_TYPE_LIST)}
        p_cap_values = {ess_type: max(0.0, individual[i + NUM_ESS_TYPES]) for i, ess_type in enumerate(ESS_TYPE_LIST)}
        p_grid_max = max(0.0, individual[2 * NUM_ESS_TYPES])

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

        if sum(e_cap_values.values()) > 0 or sum(p_cap_values.values()) > 0 or p_grid_max > 0:
            for td_index in range(num_typical_days):
                inner_cost, ler, _, _, _ = solve_inner_model(
                    td_index, e_cap_values, p_cap_values, p_grid_max,
                    P_PV_typical, P_LOAD_typical
                )
                w = weights.get(td_index, 0)
                total_running_cost += w * inner_cost
                total_weighted_ler += w * ler
        else:
            return (1e10,)

        total_running_cost_lifetime = total_running_cost * 365 * MICROGRID_LIFE_SPAN_YEARS

        total_lcc = (total_inv_cost + total_om_cost + total_rep_cost
                     - total_res_value + total_running_cost_lifetime)

        if total_weighted_ler > ler_threshold:
            total_lcc += ler_penalty_base + ler_penalty_factor * (total_weighted_ler - ler_threshold)

        return (total_lcc,)

    toolbox.register("evaluate", evaluate_individual)

    def custom_mutate(individual, indpb=0.2):
        for i, ess_type in enumerate(ESS_TYPE_LIST):
            if random.random() < indpb:
                sigma_e = ESS_SEARCH_RANGES[ess_type]["E_MAX"] * 0.1
                individual[i] += random.gauss(0, sigma_e)
                individual[i] = max(0.0, min(individual[i], ESS_SEARCH_RANGES[ess_type]["E_MAX"]))
            if random.random() < indpb:
                sigma_p = ESS_SEARCH_RANGES[ess_type]["P_MAX"] * 0.1
                individual[i + NUM_ESS_TYPES] += random.gauss(0, sigma_p)
                individual[i + NUM_ESS_TYPES] = max(0.0, min(individual[i + NUM_ESS_TYPES], ESS_SEARCH_RANGES[ess_type]["P_MAX"]))
        if random.random() < indpb:
            sigma_g = GRID_SEARCH_RANGE["P_GRID_MAX"] * 0.1
            individual[2 * NUM_ESS_TYPES] += random.gauss(0, sigma_g)
            individual[2 * NUM_ESS_TYPES] = max(0.0, min(individual[2 * NUM_ESS_TYPES], GRID_SEARCH_RANGE["P_GRID_MAX"]))
        return (individual,)

    toolbox.register("mate", tools.cxBlend, alpha=0.5)
    toolbox.register("mutate", custom_mutate, indpb=0.2)
    toolbox.register("select", tools.selTournament, tournsize=3)

    pop = toolbox.population(n=population_size)
    stats = tools.Statistics(lambda ind: ind.fitness.values)
    stats.register("avg", np.mean)
    stats.register("min", np.min)
    hall_of_fame = tools.HallOfFame(num_elite)

    total_start_time = time.time()
    log_lines = []

    print(f"Pop={population_size}, Gen={generations}, Cx={cxpb}, Mut={mutpb}")
    print("Starting GA optimization with grid interaction...")

    for gen in range(generations):
        gen_start_time = time.time()

        invalid_ind = [ind for ind in pop if not ind.fitness.valid]
        if invalid_ind:
            fitnesses = list(map(toolbox.evaluate, invalid_ind))
            for ind, fit in zip(invalid_ind, fitnesses):
                ind.fitness.values = fit

        hall_of_fame.update(pop)
        record = stats.compile(pop)
        gen_time = time.time() - gen_start_time

        best_in_gen = tools.selBest(pop, 1)[0]
        feasible = best_in_gen.fitness.values[0] < ler_penalty_base
        p_grid_best = best_in_gen[2 * NUM_ESS_TYPES]
        log_line = (f"Gen {gen:3d} | Best LCC: {best_in_gen.fitness.values[0]:,.2f} | "
                    f"Avg: {record['avg']:,.2f} | GridMax: {p_grid_best:.1f}kW | "
                    f"{'OK' if feasible else 'INFEASIBLE'} | Time: {gen_time:.1f}s")
        print(log_line)
        log_lines.append(log_line)

        offspring = toolbox.select(pop, len(pop))
        offspring = list(map(toolbox.clone, offspring))

        for child1, child2 in zip(offspring[::2], offspring[1::2]):
            if random.random() < cxpb:
                toolbox.mate(child1, child2)
                del child1.fitness.values
                del child2.fitness.values

        for mutant in offspring:
            if random.random() < mutpb:
                toolbox.mutate(mutant)
                del mutant.fitness.values

        for elite in hall_of_fame:
            replaced = False
            for i, ind in enumerate(offspring):
                if not ind.fitness.valid:
                    offspring[i] = toolbox.clone(elite)
                    replaced = True
                    break
            if not replaced:
                worst_idx = max(range(len(offspring)),
                                key=lambda i: offspring[i].fitness.values[0] if offspring[i].fitness.valid else float('inf'))
                offspring[worst_idx] = toolbox.clone(elite)

        pop[:] = offspring

    total_time = time.time() - total_start_time
    print(f"\nOptimization done! Total time: {total_time:.1f}s ({total_time / 60:.1f}min)")

    best_individual = tools.selBest(pop, 1)[0]
    best_e_cap = {ess_type: max(0.0, best_individual[i]) for i, ess_type in enumerate(ESS_TYPE_LIST)}
    best_p_cap = {ess_type: max(0.0, best_individual[i + NUM_ESS_TYPES]) for i, ess_type in enumerate(ESS_TYPE_LIST)}
    best_p_grid_max = max(0.0, best_individual[2 * NUM_ESS_TYPES])

    for ess_type in ESS_TYPE_LIST:
        max_rate = max(SYSTEM_PARAMS[ess_type]["CHARGE_RATE_MAX"],
                       SYSTEM_PARAMS[ess_type]["DISCHARGE_RATE_MAX"])
        if best_e_cap[ess_type] > 0 and best_p_cap[ess_type] > best_e_cap[ess_type] * max_rate:
            best_p_cap[ess_type] = best_e_cap[ess_type] * max_rate

    best_lcc = evaluate_individual(best_individual)[0]

    final_weighted_ler = 0.0
    per_day_ler = {}
    per_day_grid_buy = {}
    per_day_grid_sell = {}
    for td_index in range(num_typical_days):
        _, ler, grid_buy, grid_sell, _ = solve_inner_model(
            td_index, best_e_cap, best_p_cap, best_p_grid_max,
            P_PV_typical, P_LOAD_typical
        )
        final_weighted_ler += weights.get(td_index, 0) * ler
        per_day_ler[td_index] = ler
        per_day_grid_buy[td_index] = grid_buy
        per_day_grid_sell[td_index] = grid_sell

    total_inv = sum(SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * best_e_cap[ess] +
                    SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * best_p_cap[ess] for ess in ESS_TYPE_LIST)
    total_inv += GRID_INV_COST_PER_KW * best_p_grid_max
    total_om = sum(SYSTEM_PARAMS[ess]["OM_COST_PER_KWH_DAILY"] * best_e_cap[ess]
                   for ess in ESS_TYPE_LIST) * 365 * MICROGRID_LIFE_SPAN_YEARS
    total_om += GRID_OM_COST_PER_YEAR * MICROGRID_LIFE_SPAN_YEARS
    total_rep = sum(SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * (
        SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * best_e_cap[ess] +
        SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * best_p_cap[ess]) for ess in ESS_TYPE_LIST)
    total_res = sum(SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"] * (
        SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * best_e_cap[ess] +
        SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * best_p_cap[ess]) for ess in ESS_TYPE_LIST)

    total_running_daily = 0.0
    total_annual_buy_kwh = 0.0
    total_annual_sell_kwh = 0.0
    for td_index in range(num_typical_days):
        inner_cost, _, gb, gs, _ = solve_inner_model(
            td_index, best_e_cap, best_p_cap, best_p_grid_max,
            P_PV_typical, P_LOAD_typical
        )
        w = weights.get(td_index, 0)
        total_running_daily += w * inner_cost
        total_annual_buy_kwh += w * gb
        total_annual_sell_kwh += w * gs

    total_running_lifetime = total_running_daily * 365 * MICROGRID_LIFE_SPAN_YEARS
    annual_buy_kwh = total_annual_buy_kwh * 365
    annual_sell_kwh = total_annual_sell_kwh * 365

    result = {
        "method": method_name,
        "num_typical_days": num_typical_days,
        "weights": weights,
        "lcc": best_lcc,
        "weighted_ler": final_weighted_ler,
        "per_day_ler": per_day_ler,
        "per_day_grid_buy": per_day_grid_buy,
        "per_day_grid_sell": per_day_grid_sell,
        "e_cap": best_e_cap,
        "p_cap": best_p_cap,
        "p_grid_max": best_p_grid_max,
        "cost_breakdown": {
            "investment": total_inv,
            "om": total_om,
            "replacement": total_rep,
            "residual": total_res,
            "running_daily": total_running_daily,
            "running_lifetime": total_running_lifetime,
            "grid_annual_buy_kwh": annual_buy_kwh,
            "grid_annual_sell_kwh": annual_sell_kwh,
        },
        "total_time": total_time,
        "log": log_lines,
    }

    print(f"\n--- {method_name} Results ---")
    print(f"LCC: {best_lcc:,.2f}")
    print(f"Weighted LER: {final_weighted_ler * 100:.4f}%")
    print(f"Grid Max: {best_p_grid_max:.1f} kW")
    for td, ler in per_day_ler.items():
        gb = per_day_grid_buy[td]
        gs = per_day_grid_sell[td]
        print(f"  TD{td}: LER={ler * 100:.4f}%, Buy={gb:.1f}kWh, Sell={gs:.1f}kWh, W={weights.get(td, 0):.3f}")
    print(f"Cost: Inv={total_inv:,.0f}, OM={total_om:,.0f}, Rep={total_rep:,.0f}, "
          f"Res={total_res:,.0f}, Run(daily)={total_running_daily:,.2f}, Run(lifetime)={total_running_lifetime:,.0f}")
    print(f"Grid: AnnualBuy={annual_buy_kwh:,.1f}kWh, AnnualSell={annual_sell_kwh:,.1f}kWh")
    print(f"{'ESS':<16} {'E(kWh)':>12} {'P(kW)':>12} {'C-rate':>8}")
    print("-" * 52)
    for ess_type in ESS_TYPE_LIST:
        e = best_e_cap[ess_type]
        p = best_p_cap[ess_type]
        crate = p / e if e > 0 else 0
        print(f"{ESS_TYPES[ess_type]:<14} {e:>12.2f} {p:>12.2f} {crate:>8.3f}")
    print(f"{'Grid':<14} {'':>12} {best_p_grid_max:>12.2f}")

    method_dir = os.path.join(output_dir, method_name)
    os.makedirs(method_dir, exist_ok=True)

    with open(os.path.join(method_dir, "optimization_results.txt"), "w", encoding="utf-8") as f:
        f.write(f"Method: {method_name}\n")
        f.write(f"Typical days: {num_typical_days}\n")
        f.write(f"Weights: {weights}\n\n")
        f.write(f"Best LCC: {best_lcc:,.2f}\n")
        f.write(f"Weighted LER: {final_weighted_ler * 100:.4f}%\n")
        f.write(f"Grid Max: {best_p_grid_max:.1f} kW\n\n")
        for td, ler in per_day_ler.items():
            f.write(f"  TD{td}: LER={ler * 100:.4f}%, Buy={per_day_grid_buy[td]:.1f}kWh, "
                    f"Sell={per_day_grid_sell[td]:.1f}kWh, W={weights.get(td, 0):.3f}\n")
        f.write(f"\nCost breakdown:\n")
        f.write(f"  Investment: {total_inv:,.0f}\n")
        f.write(f"  O&M: {total_om:,.0f}\n")
        f.write(f"  Replacement: {total_rep:,.0f}\n")
        f.write(f"  Residual: {total_res:,.0f}\n")
        f.write(f"  Running(daily): {total_running_daily:,.2f}\n")
        f.write(f"  Running(lifetime): {total_running_lifetime:,.0f}\n")
        f.write(f"  Grid Annual Buy: {annual_buy_kwh:,.1f} kWh\n")
        f.write(f"  Grid Annual Sell: {annual_sell_kwh:,.1f} kWh\n\n")
        f.write(f"{'ESS':<16} {'E(kWh)':>12} {'P(kW)':>12} {'C-rate':>8}\n")
        f.write("-" * 52 + "\n")
        for ess_type in ESS_TYPE_LIST:
            e = best_e_cap[ess_type]
            p = best_p_cap[ess_type]
            crate = p / e if e > 0 else 0
            f.write(f"{ESS_TYPES[ess_type]:<14} {e:>12.2f} {p:>12.2f} {crate:>8.3f}\n")
        f.write(f"{'Grid':<14} {'':>12} {best_p_grid_max:>12.2f}\n")
        f.write(f"\nGA params: Pop={population_size}, Gen={generations}\n")
        f.write(f"Total time: {total_time:.1f}s ({total_time / 60:.1f}min)\n")

    with open(os.path.join(method_dir, "run_log.txt"), "w", encoding="utf-8") as f:
        for line in log_lines:
            f.write(line + "\n")

    for i in range(NUM_ESS_TYPES):
        try:
            delattr(toolbox, f"attr_e_cap_{i}")
            delattr(toolbox, f"attr_p_cap_{i}")
        except AttributeError:
            pass

    return result


if __name__ == "__main__":
    OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = OUTPUT_DIR

    with open(os.path.join(DATA_DIR, "clustering_weights.json"), "r") as f:
        weights_data = json.load(f)

    methods = [
        {
            "name": "K-means",
            "pv_csv": os.path.join(DATA_DIR, "typical_pv_kmeans.csv"),
            "load_csv": os.path.join(DATA_DIR, "typical_load_kmeans.csv"),
            "weights": {int(k): v for k, v in weights_data["kmeans"].items()},
        },
        {
            "name": "Hierarchical",
            "pv_csv": os.path.join(DATA_DIR, "typical_pv_hierarchical.csv"),
            "load_csv": os.path.join(DATA_DIR, "typical_load_hierarchical.csv"),
            "weights": {int(k): v for k, v in weights_data["hierarchical"].items()},
        },
        {
            "name": "DBSCAN",
            "pv_csv": os.path.join(DATA_DIR, "typical_pv_dbscan.csv"),
            "load_csv": os.path.join(DATA_DIR, "typical_load_dbscan.csv"),
            "weights": {int(k): v for k, v in weights_data["dbscan"].items()},
        },
    ]

    all_results = []
    for method in methods:
        if not os.path.exists(method["pv_csv"]):
            print(f"Skip {method['name']}: data file not found")
            continue

        result = run_optimization(
            method_name=method["name"],
            pv_csv=method["pv_csv"],
            load_csv=method["load_csv"],
            weights=method["weights"],
            output_dir=OUTPUT_DIR,
            population_size=40,
            generations=30,
        )
        all_results.append(result)

    print("\n" + "=" * 70)
    print("  Phase1 - Grid Interaction: Cross-method Comparison")
    print("=" * 70)

    print(f"\n{'Method':<16} {'LCC':>14} {'LER':>10} {'GridMax':>10} {'AnnBuy':>10} {'AnnSell':>10}")
    print("-" * 74)
    for r in all_results:
        cb = r['cost_breakdown']
        print(f"{r['method']:<16} {r['lcc']:>14,.2f} {r['weighted_ler'] * 100:>9.4f}% "
              f"{r['p_grid_max']:>10.1f} "
              f"{cb['grid_annual_buy_kwh']:>10.1f} "
              f"{cb['grid_annual_sell_kwh']:>10.1f}")

    print(f"\n{'Method':<16} {'LFP':>10} {'VRB':>10} {'H2':>10} {'SC':>10} {'FW':>10} {'Grid':>10}")
    print("-" * 78)
    for r in all_results:
        vals = [r["e_cap"].get(ess, 0) for ess in ESS_TYPE_LIST]
        print(f"{r['method']:<16} " + " ".join(f"{v:>10.1f}" for v in vals) +
              f" {r['p_grid_max']:>10.1f}")

    print(f"\n{'Method':<16} {'Inv':>12} {'OM':>12} {'Rep':>12} {'Res':>12} {'RunLT':>12}")
    print("-" * 78)
    for r in all_results:
        cb = r["cost_breakdown"]
        print(f"{r['method']:<16} {cb['investment']:>12,.0f} {cb['om']:>12,.0f} "
              f"{cb['replacement']:>12,.0f} {cb['residual']:>12,.0f} {cb['running_lifetime']:>12,.0f}")

    comparison = {"phase": "1_grid_interaction", "methods": []}
    for r in all_results:
        comparison["methods"].append({
            "name": r["method"],
            "lcc": r["lcc"],
            "weighted_ler": r["weighted_ler"],
            "per_day_ler": r["per_day_ler"],
            "e_cap": r["e_cap"],
            "p_cap": r["p_cap"],
            "p_grid_max": r["p_grid_max"],
            "cost_breakdown": r["cost_breakdown"],
            "total_time": r["total_time"],
        })

    with open(os.path.join(OUTPUT_DIR, "phase1_comparison.json"), "w", encoding="utf-8") as f:
        json.dump(comparison, f, indent=2, ensure_ascii=False, default=str)
    print(f"\nResults saved: phase1_comparison.json")
