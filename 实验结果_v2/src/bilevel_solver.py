try:
    import pyomo.environ as pyo
except ModuleNotFoundError:
    print("错误：未找到 Pyomo 模块。请确保已安装 Pyomo: pip install pyomo")
    exit()
import pandas as pd
import numpy as np
import random
from deap import base, creator, tools, algorithms
import os
import sys
import time
import pickle

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import optimization_model

# --- 1. 遗传算法参数配置 ---

CHECKPOINT_FILE = "checkpoint.pkl"

NUM_ESS_TYPES = len(optimization_model.ESS_TYPES)
ESS_TYPE_LIST = list(optimization_model.ESS_TYPES.keys())

ESS_SEARCH_RANGES = {
    "LFP_Battery":     {"E_MAX": 6000, "P_MAX": 800},
    "VRB_Battery":     {"E_MAX": 2000, "P_MAX": 500},
    "H2_FuelCell":     {"E_MAX": 3000, "P_MAX": 800},
    "Supercapacitor":  {"E_MAX": 500,  "P_MAX": 200},
    "Flywheel":        {"E_MAX": 1000, "P_MAX": 400},
}

POPULATION_SIZE = 60
GENERATIONS = 60
CXPB = 0.7
MUTPB = 0.3
LER_THRESHOLD = 0.01
LER_PENALTY_BASE = 1e8
LER_PENALTY_FACTOR = 5e7
NUM_ELITE = 2

# --- 2. DEAP 库设置 ---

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

# --- 3. 评估函数 (外层目标函数) ---
def evaluate_individual(individual):
    e_cap_values = {ess_type: max(0.0, individual[i]) for i, ess_type in enumerate(ESS_TYPE_LIST)}
    p_cap_values = {ess_type: max(0.0, individual[i + NUM_ESS_TYPES]) for i, ess_type in enumerate(ESS_TYPE_LIST)}

    for ess_type in ESS_TYPE_LIST:
        max_rate = max(optimization_model.SYSTEM_PARAMS[ess_type]["CHARGE_RATE_MAX"],
                       optimization_model.SYSTEM_PARAMS[ess_type]["DISCHARGE_RATE_MAX"])
        if e_cap_values[ess_type] > 0 and p_cap_values[ess_type] > e_cap_values[ess_type] * max_rate:
            p_cap_values[ess_type] = e_cap_values[ess_type] * max_rate

    total_inv_cost = 0.0
    total_om_cost = 0.0
    total_rep_cost = 0.0
    total_res_value = 0.0
    total_running_cost = 0.0
    total_weighted_ler = 0.0

    for ess in ESS_TYPE_LIST:
        total_inv_cost += optimization_model.SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap_values[ess] + \
                          optimization_model.SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap_values[ess]
        total_om_cost += optimization_model.SYSTEM_PARAMS[ess]["OM_COST_PER_KWH_DAILY"] * e_cap_values[ess] * 365 * optimization_model.MICROGRID_LIFE_SPAN_YEARS
        total_rep_cost += optimization_model.SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * (
            optimization_model.SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap_values[ess] +
            optimization_model.SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap_values[ess]
        )
        total_res_value += optimization_model.SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"] * (
            optimization_model.SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap_values[ess] +
            optimization_model.SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap_values[ess]
        )

    if sum(e_cap_values.values()) > 0 or sum(p_cap_values.values()) > 0:
        for td_index in optimization_model.model.TYPICAL_DAYS:
            inner_cost, ler = optimization_model.solve_inner_model(
                optimization_model.model, td_index, e_cap_values, p_cap_values
            )
            total_running_cost += optimization_model.TYPICAL_DAY_WEIGHTS[td_index] * inner_cost
            total_weighted_ler += optimization_model.TYPICAL_DAY_WEIGHTS[td_index] * ler
    else:
        return (1e10,)

    total_lcc = total_inv_cost + total_om_cost + total_rep_cost - total_res_value + total_running_cost

    if total_weighted_ler > LER_THRESHOLD:
        total_lcc += LER_PENALTY_BASE + LER_PENALTY_FACTOR * (total_weighted_ler - LER_THRESHOLD)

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

# --- 4. 主程序 ---
if __name__ == "__main__":
    print("=" * 60)
    print("  交直流混合微电网系统容量优化配置 - 双层优化求解器")
    print("=" * 60)
    print(f"储能类型: {ESS_TYPE_LIST}")
    print(f"搜索范围:")
    for ess_type in ESS_TYPE_LIST:
        print(f"  {optimization_model.ESS_TYPES[ess_type]}: "
              f"E=[0, {ESS_SEARCH_RANGES[ess_type]['E_MAX']}] kWh, "
              f"P=[0, {ESS_SEARCH_RANGES[ess_type]['P_MAX']}] kW")
    print(f"种群大小: {POPULATION_SIZE}, 代数: {GENERATIONS}")
    print(f"交叉概率: {CXPB}, 变异概率: {MUTPB}")
    print(f"LER阈值: {LER_THRESHOLD*100}%, 惩罚基数: {LER_PENALTY_BASE:.0e}, 惩罚系数: {LER_PENALTY_FACTOR:.0e}")
    print(f"精英保留数: {NUM_ELITE}")
    print()

    start_gen = 0
    if os.path.exists(CHECKPOINT_FILE):
        with open(CHECKPOINT_FILE, "rb") as cp_file:
            cp = pickle.load(cp_file)
            pop = cp["population"]
            start_gen = cp["generation"]
            random.setstate(cp["rndstate"])
        print(f"从检查点文件 {CHECKPOINT_FILE} 的第 {start_gen} 代恢复运行...")
    else:
        pop = toolbox.population(n=POPULATION_SIZE)
        print("创建新的初始种群...")

    stats = tools.Statistics(lambda ind: ind.fitness.values)
    stats.register("avg", np.mean)
    stats.register("std", np.std)
    stats.register("min", np.min)
    stats.register("max", np.max)

    hall_of_fame = tools.HallOfFame(NUM_ELITE)

    total_start_time = time.time()

    print("开始遗传算法优化...")
    for gen in range(start_gen, GENERATIONS):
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
        feasible = best_in_gen.fitness.values[0] < LER_PENALTY_BASE
        print(f"Gen {gen:3d} | "
              f"Best LCC: {best_in_gen.fitness.values[0]:,.2f} | "
              f"Avg: {record['avg']:,.2f} | "
              f"{'OK' if feasible else 'INFEASIBLE'} | "
              f"Time: {gen_time:.1f}s")

        offspring = toolbox.select(pop, len(pop))
        offspring = list(map(toolbox.clone, offspring))

        for child1, child2 in zip(offspring[::2], offspring[1::2]):
            if random.random() < CXPB:
                toolbox.mate(child1, child2)
                del child1.fitness.values
                del child2.fitness.values

        for mutant in offspring:
            if random.random() < MUTPB:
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
                worst_idx = max(range(len(offspring)), key=lambda i: offspring[i].fitness.values[0] if offspring[i].fitness.valid else float('inf'))
                offspring[worst_idx] = toolbox.clone(elite)

        pop[:] = offspring

        cp = dict(population=pop, generation=gen + 1, rndstate=random.getstate())
        with open(CHECKPOINT_FILE, "wb") as cp_file:
            pickle.dump(cp, cp_file)

    total_time = time.time() - total_start_time
    print(f"\n遗传算法运行结束，总耗时: {total_time:.1f}s ({total_time/60:.1f}min)")

    best_individual = tools.selBest(pop, 1)[0]
    best_e_cap = {ess_type: max(0.0, best_individual[i]) for i, ess_type in enumerate(ESS_TYPE_LIST)}
    best_p_cap = {ess_type: max(0.0, best_individual[i + NUM_ESS_TYPES]) for i, ess_type in enumerate(ESS_TYPE_LIST)}

    for ess_type in ESS_TYPE_LIST:
        max_rate = max(optimization_model.SYSTEM_PARAMS[ess_type]["CHARGE_RATE_MAX"],
                       optimization_model.SYSTEM_PARAMS[ess_type]["DISCHARGE_RATE_MAX"])
        if best_e_cap[ess_type] > 0 and best_p_cap[ess_type] > best_e_cap[ess_type] * max_rate:
            best_p_cap[ess_type] = best_e_cap[ess_type] * max_rate

    best_lcc = evaluate_individual(best_individual)[0]

    final_weighted_ler = 0.0
    for td_index in optimization_model.model.TYPICAL_DAYS:
        _, ler = optimization_model.solve_inner_model(
            optimization_model.model, td_index, best_e_cap, best_p_cap
        )
        final_weighted_ler += optimization_model.TYPICAL_DAY_WEIGHTS[td_index] * ler

    print("\n" + "=" * 60)
    print("  最优配置结果")
    print("=" * 60)
    print(f"最优总 LCC: {best_lcc:,.2f} 元")
    print(f"加权平均 LER: {final_weighted_ler*100:.4f}%")
    print()
    print(f"{'储能类型':<16} {'容量(kWh)':>12} {'功率(kW)':>12} {'C-rate':>8}")
    print("-" * 52)
    for ess_type in ESS_TYPE_LIST:
        e = best_e_cap[ess_type]
        p = best_p_cap[ess_type]
        crate = p / e if e > 0 else 0
        print(f"{optimization_model.ESS_TYPES[ess_type]:<14} {e:>12.2f} {p:>12.2f} {crate:>8.3f}")

    with open("optimization_results.txt", "w", encoding="utf-8") as f:
        f.write("=" * 60 + "\n")
        f.write("  交直流混合微电网系统容量优化配置 - 最优结果\n")
        f.write("=" * 60 + "\n\n")
        f.write(f"最优总 LCC: {best_lcc:,.2f} 元\n")
        f.write(f"加权平均 LER: {final_weighted_ler*100:.4f}%\n\n")
        f.write(f"{'储能类型':<16} {'容量(kWh)':>12} {'功率(kW)':>12} {'C-rate':>8}\n")
        f.write("-" * 52 + "\n")
        for ess_type in ESS_TYPE_LIST:
            e = best_e_cap[ess_type]
            p = best_p_cap[ess_type]
            crate = p / e if e > 0 else 0
            f.write(f"{optimization_model.ESS_TYPES[ess_type]:<14} {e:>12.2f} {p:>12.2f} {crate:>8.3f}\n")
        f.write(f"\n优化参数: 种群={POPULATION_SIZE}, 代数={GENERATIONS}, "
                f"交叉={CXPB}, 变异={MUTPB}, 精英={NUM_ELITE}\n")
        f.write(f"总耗时: {total_time:.1f}s ({total_time/60:.1f}min)\n")
    print("\n优化结果已保存到 optimization_results.txt")

    if os.path.exists(CHECKPOINT_FILE):
        os.remove(CHECKPOINT_FILE)
        print(f"已删除检查点文件: {CHECKPOINT_FILE}")
