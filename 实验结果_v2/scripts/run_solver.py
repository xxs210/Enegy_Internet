import sys, os, time
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import optimization_model
from bilevel_solver import (
    toolbox, evaluate_individual, ESS_SEARCH_RANGES, ESS_TYPE_LIST,
    POPULATION_SIZE, GENERATIONS, CXPB, MUTPB, LER_THRESHOLD,
    LER_PENALTY_BASE, LER_PENALTY_FACTOR, NUM_ELITE, CHECKPOINT_FILE
)
from deap import tools
import numpy as np
import random
import pickle

log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "run_output.log")

class Tee:
    def __init__(self, *files):
        self.files = files
    def write(self, data):
        for f in self.files:
            try:
                f.write(data)
                f.flush()
            except:
                pass
    def flush(self):
        for f in self.files:
            try:
                f.flush()
            except:
                pass

log_file = open(log_path, "w", encoding="utf-8")
sys.stdout = Tee(sys.__stdout__, log_file)
sys.stderr = Tee(sys.__stderr__, log_file)

print("=" * 60)
print("  交直流混合微电网系统容量优化配置 - 双层优化求解器")
print("=" * 60)
print(f"搜索范围: {ESS_SEARCH_RANGES}")
print(f"种群={POPULATION_SIZE}, 代数={GENERATIONS}")
print()

start_gen = 0
if os.path.exists(CHECKPOINT_FILE):
    with open(CHECKPOINT_FILE, "rb") as cp_file:
        cp = pickle.load(cp_file)
        pop = cp["population"]
        start_gen = cp["generation"]
        random.setstate(cp["rndstate"])
    print(f"从第 {start_gen} 代恢复...")
else:
    pop = toolbox.population(n=POPULATION_SIZE)
    print("创建新种群...")

stats = tools.Statistics(lambda ind: ind.fitness.values)
stats.register("min", np.min)
stats.register("avg", np.mean)

hof = tools.HallOfFame(NUM_ELITE)
total_start = time.time()

for gen in range(start_gen, GENERATIONS):
    gen_start = time.time()
    invalid = [ind for ind in pop if not ind.fitness.valid]
    if invalid:
        fits = list(map(toolbox.evaluate, invalid))
        for ind, fit in zip(invalid, fits):
            ind.fitness.values = fit

    hof.update(pop)
    record = stats.compile(pop)
    gen_time = time.time() - gen_start
    best = tools.selBest(pop, 1)[0]
    feasible = best.fitness.values[0] < LER_PENALTY_BASE
    print(f"Gen {gen:3d} | Best LCC: {best.fitness.values[0]:,.2f} | Avg: {record['avg']:,.2f} | {'OK' if feasible else 'INFEASIBLE'} | Time: {gen_time:.1f}s")

    offspring = toolbox.select(pop, len(pop))
    offspring = list(map(toolbox.clone, offspring))

    for c1, c2 in zip(offspring[::2], offspring[1::2]):
        if random.random() < CXPB:
            toolbox.mate(c1, c2)
            del c1.fitness.values
            del c2.fitness.values

    for m in offspring:
        if random.random() < MUTPB:
            toolbox.mutate(m)
            del m.fitness.values

    for elite in hof:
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

total_time = time.time() - total_start
print(f"\n总耗时: {total_time:.1f}s ({total_time/60:.1f}min)")

best_ind = tools.selBest(pop, 1)[0]
best_e = {t: max(0.0, best_ind[i]) for i, t in enumerate(ESS_TYPE_LIST)}
best_p = {t: max(0.0, best_ind[i + 5]) for i, t in enumerate(ESS_TYPE_LIST)}

for t in ESS_TYPE_LIST:
    mr = max(optimization_model.SYSTEM_PARAMS[t]["CHARGE_RATE_MAX"], optimization_model.SYSTEM_PARAMS[t]["DISCHARGE_RATE_MAX"])
    if best_e[t] > 0 and best_p[t] > best_e[t] * mr:
        best_p[t] = best_e[t] * mr

best_lcc = evaluate_individual(best_ind)[0]

final_ler = 0.0
for td in optimization_model.model.TYPICAL_DAYS:
    _, ler = optimization_model.solve_inner_model(optimization_model.model, td, best_e, best_p)
    final_ler += optimization_model.TYPICAL_DAY_WEIGHTS[td] * ler

print(f"\n最优 LCC: {best_lcc:,.2f}")
print(f"加权 LER: {final_ler*100:.4f}%")
for t in ESS_TYPE_LIST:
    e = best_e[t]
    p = best_p[t]
    crate = p / e if e > 0 else 0
    print(f"  {optimization_model.ESS_TYPES[t]}: E={e:.2f} kWh, P={p:.2f} kW, C-rate={crate:.3f}")

with open("optimization_results.txt", "w", encoding="utf-8") as f:
    f.write("=" * 60 + "\n")
    f.write("  交直流混合微电网系统容量优化配置 - 最优结果\n")
    f.write("=" * 60 + "\n\n")
    f.write(f"最优总 LCC: {best_lcc:,.2f} 元\n")
    f.write(f"加权平均 LER: {final_ler*100:.4f}%\n\n")
    f.write(f"{'储能类型':<16} {'容量(kWh)':>12} {'功率(kW)':>12} {'C-rate':>8}\n")
    f.write("-" * 52 + "\n")
    for t in ESS_TYPE_LIST:
        e = best_e[t]
        p = best_p[t]
        crate = p / e if e > 0 else 0
        f.write(f"{optimization_model.ESS_TYPES[t]:<14} {e:>12.2f} {p:>12.2f} {crate:>8.3f}\n")
    f.write(f"\n优化参数: 种群={POPULATION_SIZE}, 代数={GENERATIONS}, "
            f"交叉={CXPB}, 变异={MUTPB}, 精英={NUM_ELITE}\n")
    f.write(f"总耗时: {total_time:.1f}s ({total_time/60:.1f}min)\n")

print("\n优化结果已保存到 optimization_results.txt")

if os.path.exists(CHECKPOINT_FILE):
    os.remove(CHECKPOINT_FILE)
    print(f"已删除检查点文件: {CHECKPOINT_FILE}")

log_file.close()
