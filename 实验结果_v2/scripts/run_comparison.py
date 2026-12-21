try:
    import pyomo.environ as pyo
except ModuleNotFoundError:
    print("错误：未找到 Pyomo 模块。请确保已安装 Pyomo: pip install pyomo")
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
    "LFP_Battery": "磷酸铁锂电池",
    "VRB_Battery": "全钒液流电池",
    "H2_FuelCell": "氢燃料电池",
    "Supercapacitor": "超级电容",
    "Flywheel": "飞轮储能"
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


def solve_inner_model(td_index, e_cap_values, p_cap_values, P_PV_typical, P_LOAD_typical):
    inner_model = pyo.ConcreteModel()
    inner_model.ESS_TYPES = pyo.Set(initialize=ESS_TYPE_LIST)
    inner_model.TIME_POINTS = pyo.RangeSet(0, 95)

    inner_model.P_ES_charge = pyo.Var(inner_model.ESS_TYPES, inner_model.TIME_POINTS, within=pyo.NonNegativeReals)
    inner_model.P_ES_discharge = pyo.Var(inner_model.ESS_TYPES, inner_model.TIME_POINTS, within=pyo.NonNegativeReals)
    inner_model.SOC = pyo.Var(inner_model.ESS_TYPES, inner_model.TIME_POINTS, within=pyo.NonNegativeReals)
    inner_model.U_charge = pyo.Var(inner_model.ESS_TYPES, inner_model.TIME_POINTS, within=pyo.UnitInterval)
    inner_model.U_discharge = pyo.Var(inner_model.ESS_TYPES, inner_model.TIME_POINTS, within=pyo.UnitInterval)
    inner_model.P_curtailment = pyo.Var(inner_model.TIME_POINTS, within=pyo.NonNegativeReals)
    inner_model.P_shortage = pyo.Var(inner_model.TIME_POINTS, within=pyo.NonNegativeReals)

    inner_model.E_CAP_PARAM = pyo.Param(inner_model.ESS_TYPES, initialize=e_cap_values, mutable=True)
    inner_model.P_CAP_PARAM = pyo.Param(inner_model.ESS_TYPES, initialize=p_cap_values, mutable=True)

    def inner_obj_rule(m):
        return sum(
            m.P_shortage[tp] * COST_PER_SHORTAGE * TIME_STEP_HOURS +
            m.P_curtailment[tp] * COST_PER_CURTAILMENT * TIME_STEP_HOURS
            for tp in m.TIME_POINTS
        )
    inner_model.objective = pyo.Objective(rule=inner_obj_rule, sense=pyo.minimize)

    def charge_power_limit_inner(m, ess, tp):
        return m.P_ES_charge[ess, tp] <= m.P_CAP_PARAM[ess] * m.U_charge[ess, tp]
    inner_model.charge_power_limit = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=charge_power_limit_inner)

    def discharge_power_limit_inner(m, ess, tp):
        return m.P_ES_discharge[ess, tp] <= m.P_CAP_PARAM[ess] * m.U_discharge[ess, tp]
    inner_model.discharge_power_limit = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=discharge_power_limit_inner)

    def charge_rate_limit_inner(m, ess, tp):
        return m.P_ES_charge[ess, tp] <= m.E_CAP_PARAM[ess] * SYSTEM_PARAMS[ess]["CHARGE_RATE_MAX"] * m.U_charge[ess, tp]
    inner_model.charge_rate_limit = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=charge_rate_limit_inner)

    def discharge_rate_limit_inner(m, ess, tp):
        return m.P_ES_discharge[ess, tp] <= m.E_CAP_PARAM[ess] * SYSTEM_PARAMS[ess]["DISCHARGE_RATE_MAX"] * m.U_discharge[ess, tp]
    inner_model.discharge_rate_limit = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=discharge_rate_limit_inner)

    def no_simultaneous_charge_discharge_inner(m, ess, tp):
        return m.U_charge[ess, tp] + m.U_discharge[ess, tp] <= 1
    inner_model.no_simultaneous_charge_discharge = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=no_simultaneous_charge_discharge_inner)

    def soc_update_inner(m, ess, tp):
        if tp == 0:
            return m.SOC[ess, tp] == m.E_CAP_PARAM[ess] * (SYSTEM_PARAMS[ess]["SOC_MIN"] + SYSTEM_PARAMS[ess]["SOC_MAX"]) / 2
        else:
            return m.SOC[ess, tp] == (
                m.SOC[ess, tp-1]
                + m.P_ES_charge[ess, tp] * SYSTEM_PARAMS[ess]["EFFICIENCY_CHARGE"] * TIME_STEP_HOURS
                - m.P_ES_discharge[ess, tp] / SYSTEM_PARAMS[ess]["EFFICIENCY_DISCHARGE"] * TIME_STEP_HOURS
            )
    inner_model.soc_update = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=soc_update_inner)

    def soc_min_inner(m, ess, tp):
        return m.SOC[ess, tp] >= m.E_CAP_PARAM[ess] * SYSTEM_PARAMS[ess]["SOC_MIN"]
    inner_model.soc_min = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=soc_min_inner)

    def soc_max_inner(m, ess, tp):
        return m.SOC[ess, tp] <= m.E_CAP_PARAM[ess] * SYSTEM_PARAMS[ess]["SOC_MAX"]
    inner_model.soc_max = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=soc_max_inner)

    def power_balance_inner(m, tp):
        total_ess_net_power = sum(
            m.P_ES_discharge[ess, tp] - m.P_ES_charge[ess, tp]
            for ess in m.ESS_TYPES
        )
        P_pv_current = max(0.0, P_PV_typical[td_index, tp])
        return P_pv_current + total_ess_net_power + m.P_shortage[tp] == P_LOAD_typical[td_index, tp] + m.P_curtailment[tp]
    inner_model.power_balance = pyo.Constraint(inner_model.TIME_POINTS, rule=power_balance_inner)

    solver = pyo.SolverFactory("glpk")
    solver.options['tmlim'] = 30
    solver.options['mipgap'] = 0.02

    try:
        results = solver.solve(inner_model, tee=False)
    except Exception:
        return 1e10, 1.0

    if (results.solver.status == pyo.SolverStatus.ok) and (
        results.solver.termination_condition == pyo.TerminationCondition.optimal or
        results.solver.termination_condition == pyo.TerminationCondition.feasible
    ):
        inner_cost = max(0.0, pyo.value(inner_model.objective))
        total_shortage_energy = sum(
            max(0.0, pyo.value(inner_model.P_shortage[tp])) * TIME_STEP_HOURS
            for tp in inner_model.TIME_POINTS
        )
        total_load_energy = sum(
            P_LOAD_typical[td_index, tp] * TIME_STEP_HOURS
            for tp in inner_model.TIME_POINTS
        )
        ler = max(0.0, total_shortage_energy / total_load_energy) if total_load_energy > 0 else 0.0
    else:
        inner_cost = 1e10
        ler = 1.0

    return inner_cost, ler


def run_optimization(method_name, pv_csv, load_csv, weights, output_dir,
                     population_size=40, generations=30, cxpb=0.7, mutpb=0.3,
                     ler_threshold=0.01, ler_penalty_base=1e8, ler_penalty_factor=5e7,
                     num_elite=2):
    print("\n" + "=" * 70)
    print(f"  开始优化: {method_name}")
    print("=" * 70)

    P_PV_typical = pd.read_csv(pv_csv).values
    P_LOAD_typical = pd.read_csv(load_csv).values
    num_typical_days = P_PV_typical.shape[0]

    print(f"典型日数量: {num_typical_days}")
    print(f"权重: {weights}")
    for td in range(num_typical_days):
        total_pv = sum(max(0, P_PV_typical[td, tp]) * TIME_STEP_HOURS for tp in range(96))
        total_load = sum(P_LOAD_typical[td, tp] * TIME_STEP_HOURS for tp in range(96))
        print(f"  典型日{td}: 光伏={total_pv:.1f}kWh, 负载={total_load:.1f}kWh, 缺口={total_load-total_pv:.1f}kWh, 权重={weights.get(td, 0):.3f}")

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

    toolbox.register("individual", tools.initCycle, creator.Individual,
                     list(getattr(toolbox, f"attr_e_cap_{i}") for i in range(NUM_ESS_TYPES)) +
                     list(getattr(toolbox, f"attr_p_cap_{i}") for i in range(NUM_ESS_TYPES)),
                     n=1)
    toolbox.register("population", tools.initRepeat, list, toolbox.individual)

    def evaluate_individual(individual):
        e_cap_values = {ess_type: max(0.0, individual[i]) for i, ess_type in enumerate(ESS_TYPE_LIST)}
        p_cap_values = {ess_type: max(0.0, individual[i + NUM_ESS_TYPES]) for i, ess_type in enumerate(ESS_TYPE_LIST)}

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
            total_inv_cost += SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap_values[ess] + \
                              SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap_values[ess]
            total_om_cost += SYSTEM_PARAMS[ess]["OM_COST_PER_KWH_DAILY"] * e_cap_values[ess] * 365 * MICROGRID_LIFE_SPAN_YEARS
            total_rep_cost += SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * (
                SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap_values[ess] +
                SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap_values[ess]
            )
            total_res_value += SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"] * (
                SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap_values[ess] +
                SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap_values[ess]
            )

        if sum(e_cap_values.values()) > 0 or sum(p_cap_values.values()) > 0:
            for td_index in range(num_typical_days):
                inner_cost, ler = solve_inner_model(
                    td_index, e_cap_values, p_cap_values, P_PV_typical, P_LOAD_typical
                )
                total_running_cost += weights.get(td_index, 0) * inner_cost
                total_weighted_ler += weights.get(td_index, 0) * ler
        else:
            return (1e10,)

        total_lcc = total_inv_cost + total_om_cost + total_rep_cost - total_res_value + total_running_cost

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

    print(f"种群={population_size}, 代数={generations}, 交叉={cxpb}, 变异={mutpb}")
    print("开始遗传算法优化...")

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
        log_line = (f"Gen {gen:3d} | Best LCC: {best_in_gen.fitness.values[0]:,.2f} | "
                    f"Avg: {record['avg']:,.2f} | {'OK' if feasible else 'INFEASIBLE'} | "
                    f"Time: {gen_time:.1f}s")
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
    print(f"\n优化完成! 总耗时: {total_time:.1f}s ({total_time/60:.1f}min)")

    best_individual = tools.selBest(pop, 1)[0]
    best_e_cap = {ess_type: max(0.0, best_individual[i]) for i, ess_type in enumerate(ESS_TYPE_LIST)}
    best_p_cap = {ess_type: max(0.0, best_individual[i + NUM_ESS_TYPES]) for i, ess_type in enumerate(ESS_TYPE_LIST)}

    for ess_type in ESS_TYPE_LIST:
        max_rate = max(SYSTEM_PARAMS[ess_type]["CHARGE_RATE_MAX"],
                       SYSTEM_PARAMS[ess_type]["DISCHARGE_RATE_MAX"])
        if best_e_cap[ess_type] > 0 and best_p_cap[ess_type] > best_e_cap[ess_type] * max_rate:
            best_p_cap[ess_type] = best_e_cap[ess_type] * max_rate

    best_lcc = evaluate_individual(best_individual)[0]

    final_weighted_ler = 0.0
    per_day_ler = {}
    for td_index in range(num_typical_days):
        _, ler = solve_inner_model(td_index, best_e_cap, best_p_cap, P_PV_typical, P_LOAD_typical)
        final_weighted_ler += weights.get(td_index, 0) * ler
        per_day_ler[td_index] = ler

    # 计算成本分解
    total_inv = sum(SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * best_e_cap[ess] +
                    SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * best_p_cap[ess] for ess in ESS_TYPE_LIST)
    total_om = sum(SYSTEM_PARAMS[ess]["OM_COST_PER_KWH_DAILY"] * best_e_cap[ess]
                   for ess in ESS_TYPE_LIST) * 365 * MICROGRID_LIFE_SPAN_YEARS
    total_rep = sum(SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * (
        SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * best_e_cap[ess] +
        SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * best_p_cap[ess]) for ess in ESS_TYPE_LIST)
    total_res = sum(SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"] * (
        SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * best_e_cap[ess] +
        SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * best_p_cap[ess]) for ess in ESS_TYPE_LIST)

    total_running = 0.0
    for td_index in range(num_typical_days):
        inner_cost, _ = solve_inner_model(td_index, best_e_cap, best_p_cap, P_PV_typical, P_LOAD_typical)
        total_running += weights.get(td_index, 0) * inner_cost

    result = {
        "method": method_name,
        "num_typical_days": num_typical_days,
        "weights": weights,
        "lcc": best_lcc,
        "weighted_ler": final_weighted_ler,
        "per_day_ler": per_day_ler,
        "e_cap": best_e_cap,
        "p_cap": best_p_cap,
        "cost_breakdown": {
            "investment": total_inv,
            "om": total_om,
            "replacement": total_rep,
            "residual": total_res,
            "running": total_running,
        },
        "total_time": total_time,
        "log": log_lines,
    }

    print(f"\n--- {method_name} 结果 ---")
    print(f"LCC: {best_lcc:,.2f} 元")
    print(f"加权LER: {final_weighted_ler*100:.4f}%")
    for td, ler in per_day_ler.items():
        print(f"  典型日{td} LER: {ler*100:.4f}% (权重={weights.get(td, 0):.3f})")
    print(f"成本分解: 投资={total_inv:,.0f}, 运维={total_om:,.0f}, 更换={total_rep:,.0f}, "
          f"残值={total_res:,.0f}, 运行={total_running:,.0f}")
    print(f"{'储能类型':<16} {'容量(kWh)':>12} {'功率(kW)':>12} {'C-rate':>8}")
    print("-" * 52)
    for ess_type in ESS_TYPE_LIST:
        e = best_e_cap[ess_type]
        p = best_p_cap[ess_type]
        crate = p / e if e > 0 else 0
        print(f"{ESS_TYPES[ess_type]:<14} {e:>12.2f} {p:>12.2f} {crate:>8.3f}")

    # 保存结果
    method_dir = os.path.join(output_dir, method_name)
    os.makedirs(method_dir, exist_ok=True)

    with open(os.path.join(method_dir, "optimization_results.txt"), "w", encoding="utf-8") as f:
        f.write(f"聚类方法: {method_name}\n")
        f.write(f"典型日数量: {num_typical_days}\n")
        f.write(f"权重: {weights}\n\n")
        f.write(f"最优总 LCC: {best_lcc:,.2f} 元\n")
        f.write(f"加权平均 LER: {final_weighted_ler*100:.4f}%\n\n")
        for td, ler in per_day_ler.items():
            f.write(f"  典型日{td} LER: {ler*100:.4f}% (权重={weights.get(td, 0):.3f})\n")
        f.write(f"\n成本分解:\n")
        f.write(f"  投资: {total_inv:,.0f}\n")
        f.write(f"  运维: {total_om:,.0f}\n")
        f.write(f"  更换: {total_rep:,.0f}\n")
        f.write(f"  残值: {total_res:,.0f}\n")
        f.write(f"  运行: {total_running:,.0f}\n\n")
        f.write(f"{'储能类型':<16} {'容量(kWh)':>12} {'功率(kW)':>12} {'C-rate':>8}\n")
        f.write("-" * 52 + "\n")
        for ess_type in ESS_TYPE_LIST:
            e = best_e_cap[ess_type]
            p = best_p_cap[ess_type]
            crate = p / e if e > 0 else 0
            f.write(f"{ESS_TYPES[ess_type]:<14} {e:>12.2f} {p:>12.2f} {crate:>8.3f}\n")
        f.write(f"\n优化参数: 种群={population_size}, 代数={generations}\n")
        f.write(f"总耗时: {total_time:.1f}s ({total_time/60:.1f}min)\n")

    with open(os.path.join(method_dir, "run_log.txt"), "w", encoding="utf-8") as f:
        for line in log_lines:
            f.write(line + "\n")

    # 清理DEAP注册，避免下次运行冲突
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
            print(f"跳过 {method['name']}: 数据文件不存在")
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

    # 综合对比
    print("\n" + "=" * 70)
    print("  三种聚类方法优化结果综合对比")
    print("=" * 70)

    print(f"\n{'方法':<16} {'LCC(元)':>14} {'加权LER':>10} {'典型日数':>8} {'最低日LER':>10}")
    print("-" * 62)
    for r in all_results:
        min_ler = min(r["per_day_ler"].values())
        max_ler = max(r["per_day_ler"].values())
        print(f"{r['method']:<16} {r['lcc']:>14,.2f} {r['weighted_ler']*100:>9.4f}% "
              f"{r['num_typical_days']:>8d} {max_ler*100:>9.4f}%")

    print(f"\n{'方法':<16} {'LFP(kWh)':>12} {'VRB(kWh)':>12} {'H2(kWh)':>12} {'SC(kWh)':>12} {'FW(kWh)':>12}")
    print("-" * 78)
    for r in all_results:
        vals = [r["e_cap"].get(ess, 0) for ess in ESS_TYPE_LIST]
        print(f"{r['method']:<16} " + " ".join(f"{v:>12.1f}" for v in vals))

    print(f"\n{'方法':<16} {'投资':>12} {'运维':>12} {'更换':>12} {'残值':>12} {'运行':>12}")
    print("-" * 78)
    for r in all_results:
        cb = r["cost_breakdown"]
        print(f"{r['method']:<16} {cb['investment']:>12,.0f} {cb['om']:>12,.0f} "
              f"{cb['replacement']:>12,.0f} {cb['residual']:>12,.0f} {cb['running']:>12,.0f}")

    # 保存对比结果
    comparison = {
        "methods": [],
    }
    for r in all_results:
        comparison["methods"].append({
            "name": r["method"],
            "lcc": r["lcc"],
            "weighted_ler": r["weighted_ler"],
            "per_day_ler": r["per_day_ler"],
            "e_cap": r["e_cap"],
            "p_cap": r["p_cap"],
            "cost_breakdown": r["cost_breakdown"],
            "num_typical_days": r["num_typical_days"],
            "total_time": r["total_time"],
        })

    with open(os.path.join(OUTPUT_DIR, "comparison_results.json"), "w", encoding="utf-8") as f:
        json.dump(comparison, f, indent=2, ensure_ascii=False, default=str)
    print(f"\n对比结果已保存: comparison_results.json")
