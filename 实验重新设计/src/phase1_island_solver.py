"""
阶段1：孤岛模式双层优化求解器
外层：遗传算法 (GA) — 搜索 10 维容量配置空间
内层：线性规划 (LP) — 给定容量下的最优运行调度

无电网交互、无碳排放约束。
"""

import numpy as np
import pandas as pd
from scipy.optimize import linprog
import json, os, time, copy, warnings
warnings.filterwarnings('ignore')

# ============================================================
# 0. 参数定义（来源见 00_参数溯源手册.md）
# ============================================================

DT = 0.25          # 时间步长 (h)
N_T = 96            # 每日时间点数
T_PROJ = 20         # 项目周期 (年)
LER_THRESHOLD = 0.01  # 失电率阈值

# 储能类型
ESS_TYPES = ['LFP', 'VRB', 'H2', 'SC', 'FW']

# 技术经济参数
PARAMS = {
    'LFP': {'inv_e': 850, 'inv_p': 500,  'om_daily': 0.001, 'rep_ratio': 0.80, 'res_ratio': 0.10,
            'eta_c': 0.9, 'eta_d': 0.9, 'soc_min': 0.2, 'soc_max': 0.9,
            'cr_max': 0.5, 'dr_max': 0.5, 'cal_life': 10},
    'VRB': {'inv_e': 3800, 'inv_p': 1500, 'om_daily': 0.002, 'rep_ratio': 0.70, 'res_ratio': 0.15,
            'eta_c': 0.8, 'eta_d': 0.8, 'soc_min': 0.1, 'soc_max': 0.95,
            'cr_max': 0.2, 'dr_max': 0.2, 'cal_life': 15},
    'H2':  {'inv_e': 5000, 'inv_p': 3000, 'om_daily': 0.005, 'rep_ratio': 0.60, 'res_ratio': 0.05,
            'eta_c': 0.6, 'eta_d': 0.5, 'soc_min': 0.05, 'soc_max': 0.98,
            'cr_max': 0.1, 'dr_max': 0.1, 'cal_life': 20},
    'SC':  {'inv_e': 10000, 'inv_p': 2000, 'om_daily': 0.0005, 'rep_ratio': 0.90, 'res_ratio': 0.02,
            'eta_c': 0.95, 'eta_d': 0.95, 'soc_min': 0.01, 'soc_max': 0.99,
            'cr_max': 10, 'dr_max': 10, 'cal_life': 20},
    'FW':  {'inv_e': 8000, 'inv_p': 2500, 'om_daily': 0.001, 'rep_ratio': 0.75, 'res_ratio': 0.08,
            'eta_c': 0.9, 'eta_d': 0.9, 'soc_min': 0.1, 'soc_max': 0.9,
            'cr_max': 5, 'dr_max': 5, 'cal_life': 20},
}

# 搜索范围
BOUNDS = {
    'LFP': {'E': (0, 6000), 'P': (0, 800)},
    'VRB': {'E': (0, 2000), 'P': (0, 500)},
    'H2':  {'E': (0, 3000), 'P': (0, 800)},
    'SC':  {'E': (0, 500),  'P': (0, 200)},
    'FW':  {'E': (0, 1000), 'P': (0, 400)},
}

# ============================================================
# 1. 调试参数（从初始假设开始，逐步校正）
# ============================================================

# 内层 LP 惩罚系数（初始假设，将在调试中修正）
P_SHORTAGE = 10.0      # 失电惩罚 (元/kWh) — 初始假设
P_CURTAIL = 0.1        # 弃光惩罚 (元/kWh) — 初始假设
P_CYCLE = 0.01         # 循环老化惩罚 (元/kWh) — 初始假设

# 外层 LER 惩罚（初始假设，将在调试中修正）
LER_PENALTY_BASE = 1e6   # 【第1轮调试修正】1e5不够→1e6
# 推导：LFP_3000(LER=1.82%)LCC=682万，LFP_5000(LER=0%)LCC=778万
# 需PENALTY_BASE > 778-682-5e6×0.0082 = 82万，选100万即1e6
LER_PENALTY_SLOPE = 5e6  # 每超1%加50万，提供边际威慑

# ============================================================
# 2. 数据加载
# ============================================================

def load_typical_days(data_dir="实验结果_v3/06_数据"):
    """加载典型日 PV 和 Load 数据"""
    pv_path = os.path.join(data_dir, "typical_pv_kmeans.csv")
    load_path = os.path.join(data_dir, "typical_load_kmeans.csv")
    weights_path = os.path.join(data_dir, "clustering_weights.json")

    pv_df = pd.read_csv(pv_path)
    load_df = pd.read_csv(load_path)

    with open(weights_path, 'r') as f:
        weights_data = json.load(f)

    weights = weights_data['kmeans']
    # weights 是 {"0": 0.281, "1": 0.278, "2": 0.441}

    pv_data = {}
    load_data = {}
    w_list = []
    n_td = pv_df.shape[0]

    for td in range(n_td):
        td_str = str(td)
        pv_data[td] = pv_df.iloc[td].values.astype(float)
        load_data[td] = load_df.iloc[td].values.astype(float)
        w_list.append(weights[td_str])

    w_list = np.array(w_list)
    w_list = w_list / w_list.sum()  # 归一化

    return pv_data, load_data, w_list, n_td


# ============================================================
# 3. 内层 LP — 给定容量配置下的最优日运行调度
# ============================================================

def build_and_solve_inner_lp(e_cap, p_cap, pv_profile, load_profile, verbose=False):
    """
    对单个典型日求解最优运行调度。

    Args:
        e_cap: dict {ess: capacity_kWh}
        p_cap: dict {ess: power_kW}
        pv_profile: np.array (96,) PV出力
        load_profile: np.array (96,) 负载需求

    Returns:
        dict: {daily_cost, ler, p_short_sum, p_curt_sum,
               schedule: {P_charge, P_discharge, SOC, P_short, P_curt}}
        如果 LP 不可行，返回 None
    """
    n_ess = len(ESS_TYPES)
    n_t = N_T  # 96

    # 变量索引规划（scipy.linprog 需要1D数组）
    # 每储能3个变量 × 96时点 = n_ess * 3 * 96
    # P_short 96, P_curt 96
    # 总变量数: n_ess * 3 * 96 + 192
    vars_per_ess = 3 * n_t  # P_c, P_d, SOC
    off_ess = lambda i: i * vars_per_ess          # 第 i 个储能的起始索引
    off_short = n_ess * vars_per_ess              # P_short 起始
    off_curt = off_short + n_t                    # P_curt 起始
    n_vars = off_curt + n_t

    # 活跃储能（容量 > 0 的才纳入优化）
    active_ess = []
    for i, ess in enumerate(ESS_TYPES):
        if e_cap[ess] > 0.01 and p_cap[ess] > 0.001:
            active_ess.append((i, ess))

    # === 目标函数系数 c ===
    c = np.zeros(n_vars)
    for t in range(n_t):
        c[off_short + t] = P_SHORTAGE * DT     # 失电惩罚
        c[off_curt + t] = P_CURTAIL * DT       # 弃光惩罚

    # 循环老化惩罚（所有充放电）
    for i, ess in enumerate(ESS_TYPES):
        base = off_ess(i)
        for t in range(n_t):
            c[base + t] = P_CYCLE * DT           # P_charge
            c[base + n_t + t] = P_CYCLE * DT     # P_discharge

    # === 约束构建 ===
    # linprog 格式：A_ub @ x <= b_ub, A_eq @ x == b_eq
    A_ub_rows = []
    b_ub_vals = []
    A_eq_rows = []
    b_eq_vals = []

    # 辅助函数
    def add_ub(row, val):
        A_ub_rows.append(row)
        b_ub_vals.append(val)

    def add_eq(row, val):
        A_eq_rows.append(row)
        b_eq_vals.append(val)

    # C1-C4: 充放电功率上限 + C-rate 约束
    # C5-C7: SOC 更新 + SOC 边界
    for i, ess in enumerate(ESS_TYPES):
        base = off_ess(i)
        is_active = e_cap[ess] > 0.01 and p_cap[ess] > 0.001

        if is_active:
            # === 活跃储能：完整约束 ===
            # C1-C2: 功率上限
            for t in range(n_t):
                row = np.zeros(n_vars)
                row[base + t] = 1.0
                add_ub(row, p_cap[ess])
                row = np.zeros(n_vars)
                row[base + n_t + t] = 1.0
                add_ub(row, p_cap[ess])

            # C3-C4: C-rate 约束
            for t in range(n_t):
                row = np.zeros(n_vars)
                row[base + t] = 1.0
                add_ub(row, e_cap[ess] * PARAMS[ess]['cr_max'])
                row = np.zeros(n_vars)
                row[base + n_t + t] = 1.0
                add_ub(row, e_cap[ess] * PARAMS[ess]['dr_max'])

            # C6-C7: SOC 边界
            soc_min = e_cap[ess] * PARAMS[ess]['soc_min']
            soc_max = e_cap[ess] * PARAMS[ess]['soc_max']
            soc_init = e_cap[ess] * (PARAMS[ess]['soc_min'] + PARAMS[ess]['soc_max']) / 2
            eta_c, eta_d = PARAMS[ess]['eta_c'], PARAMS[ess]['eta_d']

            for t in range(n_t):
                # SOC >= soc_min → -SOC <= -soc_min
                row = np.zeros(n_vars)
                row[base + 2*n_t + t] = -1.0
                add_ub(row, -soc_min)
                # SOC <= soc_max
                row = np.zeros(n_vars)
                row[base + 2*n_t + t] = 1.0
                add_ub(row, soc_max)

            # C5: SOC 更新方程 (t >= 1)
            for t in range(1, n_t):
                row = np.zeros(n_vars)
                row[base + 2*n_t + t] = 1.0                              # SOC[t]
                row[base + 2*n_t + (t-1)] = -1.0                          # -SOC[t-1]
                row[base + t] = -eta_c * DT                              # -eta_c * P_c[t] * dt
                row[base + n_t + t] = (1.0 / eta_d) * DT                 # + P_d[t] / eta_d * dt
                add_eq(row, 0.0)

            # SOC 初始值 (t=0)
            row = np.zeros(n_vars)
            row[base + 2*n_t + 0] = 1.0
            add_eq(row, soc_init)

        else:
            # === 非活跃储能：所有变量固定为 0 ===
            for t in range(n_t):
                # P_charge[t] = 0
                row = np.zeros(n_vars)
                row[base + t] = 1.0
                add_ub(row, 0.0)
                # P_discharge[t] = 0
                row = np.zeros(n_vars)
                row[base + n_t + t] = 1.0
                add_ub(row, 0.0)
                # SOC[t] = 0
                row = np.zeros(n_vars)
                row[base + 2*n_t + t] = 1.0
                add_ub(row, 0.0)
                row = np.zeros(n_vars)
                row[base + 2*n_t + t] = -1.0
                add_ub(row, 0.0)

    # C10: P_pv[t] + sum(P_d - P_c) + P_short[t] = P_load[t] + P_curt[t]
    for t in range(n_t):
        row = np.zeros(n_vars)
        # sum(P_discharge - P_charge)
        for i, ess in enumerate(ESS_TYPES):
            base = off_ess(i)
            row[base + n_t + t] = 1.0   # P_discharge
            row[base + t] = -1.0         # -P_charge
        row[off_short + t] = 1.0         # +P_short
        row[off_curt + t] = -1.0         # -P_curt
        add_eq(row, load_profile[t] - pv_profile[t])

    # === 求解 LP ===
    A_ub = np.array(A_ub_rows) if A_ub_rows else np.zeros((0, n_vars))
    b_ub = np.array(b_ub_vals) if b_ub_vals else np.zeros(0)
    A_eq = np.array(A_eq_rows) if A_eq_rows else np.zeros((0, n_vars))
    b_eq = np.array(b_eq_vals) if b_eq_vals else np.zeros(0)

    bounds = [(0, None)] * n_vars  # 所有变量 >= 0

    try:
        result = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                         bounds=bounds, method='highs',
                         options={'time_limit': 5})
    except Exception as e:
        if verbose:
            print(f"  LP solver error: {e}")
        return None

    if not result.success:
        if verbose:
            print(f"  LP failed: {result.status} - {result.message[:100]}")
        return None

    # === 提取结果 ===
    x = result.x
    schedule = {}
    for i, ess in enumerate(ESS_TYPES):
        base = off_ess(i)
        schedule[ess] = {
            'P_charge': x[base:base+n_t],
            'P_discharge': x[base+n_t:base+2*n_t],
            'SOC': x[base+2*n_t:base+3*n_t],
        }
    P_short = x[off_short:off_short+n_t]
    P_curt = x[off_curt:off_curt+n_t]

    # 计算日运行成本和 LER
    total_load = load_profile.sum() * DT
    total_short = P_short.sum() * DT
    ler = total_short / total_load if total_load > 0 else 0.0
    daily_cost = result.fun  # 已经是目标函数值

    return {
        'daily_cost': daily_cost,
        'ler': ler,
        'p_short_total': total_short,
        'p_curt_total': P_curt.sum() * DT,
        'schedule': schedule,
        'P_short': P_short,
        'P_curt': P_curt,
        'solver_status': result.status,
    }


# ============================================================
# 4. 外层 LCC 计算
# ============================================================

def compute_lcc(e_cap, p_cap, inner_results_by_day, weights):
    """
    给定容量配置和内层结果，计算全寿命周期成本。
    """
    # 投资成本
    c_inv = 0.0
    for ess in ESS_TYPES:
        c_inv += PARAMS[ess]['inv_e'] * e_cap[ess] + PARAMS[ess]['inv_p'] * p_cap[ess]

    # 运维成本（20年）
    c_om = 0.0
    for ess in ESS_TYPES:
        c_om += PARAMS[ess]['om_daily'] * e_cap[ess] * 365 * T_PROJ

    # 更换成本
    c_rep = 0.0
    for ess in ESS_TYPES:
        n_repl = max(0, int(np.ceil(T_PROJ / PARAMS[ess]['cal_life'])) - 1)
        inv_ess = PARAMS[ess]['inv_e'] * e_cap[ess] + PARAMS[ess]['inv_p'] * p_cap[ess]
        c_rep += PARAMS[ess]['rep_ratio'] * inv_ess * n_repl

    # 残值回收
    c_res = 0.0
    for ess in ESS_TYPES:
        inv_ess = PARAMS[ess]['inv_e'] * e_cap[ess] + PARAMS[ess]['inv_p'] * p_cap[ess]
        c_res += PARAMS[ess]['res_ratio'] * inv_ess

    # 运行成本（20年，按典型日加权）
    c_run = 0.0
    ler_weighted = 0.0
    total_short = 0.0
    total_curt = 0.0
    for td, result in inner_results_by_day.items():
        if result is None:
            # LP 不可行 → 巨额惩罚
            return 1e12, 1.0, 0, 0, 0, 0, 0
        c_run += weights[td] * result['daily_cost'] * 365 * T_PROJ
        ler_weighted += weights[td] * result['ler']
        total_short += weights[td] * result['p_short_total']
        total_curt += weights[td] * result['p_curt_total']

    lcc = c_inv + c_om + c_rep - c_res + c_run

    return lcc, ler_weighted, c_inv, c_om, c_rep, c_res, c_run


def evaluate_individual(genes, pv_data, load_data, weights, n_td, verbose=False):
    """
    GA 评估函数：给定 10 维基因向量 → 返回 (LCC_penalized,)
    """
    e_cap = {}
    p_cap = {}
    for i, ess in enumerate(ESS_TYPES):
        e_cap[ess] = genes[i]
        p_cap[ess] = genes[5 + i]

    # 求解每个典型日的内层 LP
    inner_results = {}
    all_ok = True
    for td in range(n_td):
        result = build_and_solve_inner_lp(e_cap, p_cap, pv_data[td], load_data[td], verbose)
        if result is None:
            all_ok = False
            break
        inner_results[td] = result

    if not all_ok:
        return (1e12,)  # 不可行

    lcc, ler_w, c_inv, c_om, c_rep, c_res, c_run = compute_lcc(e_cap, p_cap, inner_results, weights)

    # LER 惩罚
    if ler_w > LER_THRESHOLD:
        lcc_penalized = lcc + LER_PENALTY_BASE + LER_PENALTY_SLOPE * (ler_w - LER_THRESHOLD)
    else:
        lcc_penalized = lcc

    return (lcc_penalized,)


# ============================================================
# 5. 遗传算法
# ============================================================

def initialize_population(pop_size):
    """初始化种群 — 对P使用偏向低C-rate的初始化"""
    pop = np.zeros((pop_size, 10))
    for i in range(10):
        ess_idx = i % 5
        ess = ESS_TYPES[ess_idx]
        key = 'E' if i < 5 else 'P'
        lo, hi = BOUNDS[ess][key]
        if key == 'E':
            # E: 偏向中低值 (指数分布，大多数个体在低价区)
            pop[:, i] = np.random.uniform(lo, hi, pop_size)
        else:
            # P: 偏向 E*0.1 左右 (C-rate ~0.1，合理范围)
            e_vals = pop[:, ess_idx]  # 对应的E值
            nominal_p = e_vals * 0.1  # 名义P = E × 0.1
            # 在对数空间采样，覆盖从E*0.01到E*的最大C-rate
            p_lo = np.maximum(lo, e_vals * 0.02)
            p_hi = np.minimum(hi, e_vals * PARAMS[ess]['cr_max'])
            p_hi = np.maximum(p_lo + 1, p_hi)  # 确保hi>lo
            pop[:, i] = np.random.uniform(p_lo, p_hi, pop_size)
    return pop


def tournament_select(population, fitness, k=3):
    """锦标赛选择"""
    n = len(population)
    idx = np.random.randint(0, n, (n, k))
    # 找到每组中 fitness 最小的个体
    best_in_group = np.argmin(fitness[idx], axis=1)
    selected_idx = idx[np.arange(n), best_in_group]
    return population[selected_idx]


def blend_crossover(parent1, parent2, alpha=0.5):
    """Blend crossover — 对每个基因，子代在扩展区间内采样"""
    child1 = np.zeros_like(parent1)
    child2 = np.zeros_like(parent1)
    for i in range(len(parent1)):
        lo = min(parent1[i], parent2[i])
        hi = max(parent1[i], parent2[i])
        delta = (hi - lo) * alpha
        child1[i] = np.random.uniform(max(0, lo - delta), hi + delta)
        child2[i] = np.random.uniform(max(0, lo - delta), hi + delta)
    return child1, child2


def gaussian_mutation(individual, mutation_prob=0.3, sigma_rel=0.1):
    """高斯变异 — 每维以 mutation_prob 概率变异，sigma=sigma_rel*(hi-lo)
    对P还额外施加收缩压力（50%概率缩小P而不是随机变异）"""
    mutant = individual.copy()
    for i in range(10):
        if np.random.random() < mutation_prob:
            ess_idx = i % 5
            ess = ESS_TYPES[ess_idx]
            key = 'E' if i < 5 else 'P'
            lo, hi = BOUNDS[ess][key]
            sigma = sigma_rel * (hi - lo)

            if key == 'P' and np.random.random() < 0.5:
                # 50%概率：向 E*0.08 收缩
                e_val = mutant[ess_idx]
                target_p = e_val * 0.08
                mutant[i] = mutant[i] + 0.5 * (target_p - mutant[i])
                mutant[i] = np.clip(mutant[i], max(0, lo), hi)
            else:
                mutant[i] += np.random.normal(0, sigma)
                mutant[i] = np.clip(mutant[i], max(0, lo), hi)
    return mutant


def clamp_to_bounds(individual):
    """将所有基因裁剪到搜索范围边界"""
    for i in range(10):
        ess_idx = i % 5
        ess = ESS_TYPES[ess_idx]
        key = 'E' if i < 5 else 'P'
        lo, hi = BOUNDS[ess][key]
        individual[i] = np.clip(individual[i], lo, hi)
    return individual


def correct_genes(individual):
    """修正不合理的基因（P 不能超过 E × C-rate_max），并裁剪到边界"""
    individual = clamp_to_bounds(individual)
    for i, ess in enumerate(ESS_TYPES):
        e_val = individual[i]
        p_val = individual[5 + i]
        max_cr = max(PARAMS[ess]['cr_max'], PARAMS[ess]['dr_max'])
        if p_val > e_val * max_cr and e_val > 0:
            individual[5 + i] = e_val * max_cr
        # 如果 E=0，P 也应为 0（充其量的储能没有功率能力）
        if e_val <= 0.01:
            individual[5 + i] = 0.0
    return individual


def run_ga(pv_data, load_data, weights, n_td,
           pop_size=30, generations=25,
           crossover_prob=0.7, mutation_prob=0.3,
           elite_count=2,
           log_dir=None, verbose=True):
    """
    运行遗传算法。

    Returns:
        best_genes, best_fitness, convergence_log
    """
    # 初始化
    pop = initialize_population(pop_size)
    fitness = np.zeros(pop_size)
    convergence = []

    best_ever_genes = None
    best_ever_fitness = float('inf')

    for gen in range(generations):
        # 评估
        for i in range(pop_size):
            pop[i] = correct_genes(pop[i])
            fitness[i] = evaluate_individual(pop[i], pv_data, load_data, weights, n_td)[0]

        # 精英保留
        elite_indices = np.argsort(fitness)[:elite_count]
        elites = pop[elite_indices].copy()

        # 记录
        gen_best = fitness[elite_indices[0]]
        gen_avg = fitness.mean()
        convergence.append({'gen': gen, 'best_fitness': float(gen_best), 'avg_fitness': float(gen_avg)})

        if gen_best < best_ever_fitness:
            best_ever_fitness = gen_best
            best_ever_genes = pop[elite_indices[0]].copy()

        if verbose:
            print(f"  Gen {gen:3d}: best={gen_best:>14.2f}  avg={gen_avg:>14.2f}")

        # 选择
        selected = tournament_select(pop, fitness, k=3)

        # 交叉
        next_pop = []
        for i in range(0, pop_size, 2):
            if np.random.random() < crossover_prob:
                c1, c2 = blend_crossover(selected[i], selected[min(i+1, pop_size-1)])
                next_pop.append(c1)
                next_pop.append(c2)
            else:
                next_pop.append(selected[i].copy())
                next_pop.append(selected[min(i+1, pop_size-1)].copy())

        # 变异
        for i in range(elite_count, len(next_pop)):
            next_pop[i] = gaussian_mutation(next_pop[i], mutation_prob)

        # 精英替换
        for j in range(elite_count):
            next_pop[j] = elites[j]

        pop = np.array(next_pop[:pop_size])

    # 最终评估最优个体
    best_genes = correct_genes(best_ever_genes)
    best_fitness = best_ever_fitness

    # 提取详细结果
    e_cap = {}
    p_cap = {}
    for i, ess in enumerate(ESS_TYPES):
        e_cap[ess] = float(best_genes[i])
        p_cap[ess] = float(best_genes[5 + i])

    inner_results = {}
    for td in range(n_td):
        result = build_and_solve_inner_lp(e_cap, p_cap, pv_data[td], load_data[td], verbose=False)
        inner_results[td] = result

    lcc, ler_w, c_inv, c_om, c_rep, c_res, c_run = compute_lcc(e_cap, p_cap, inner_results, weights)

    result = {
        'e_cap': e_cap,
        'p_cap': p_cap,
        'lcc': float(lcc),
        'ler_weighted': float(ler_w),
        'cost_breakdown': {
            'INV': float(c_inv),
            'OM': float(c_om),
            'REP': float(c_rep),
            'RES': float(c_res),
            'RUN': float(c_run),
            'LCC_total': float(lcc),
        },
        'ler_per_day': {str(td): float(inner_results[td]['ler']) for td in range(n_td)},
        'daily_costs': {str(td): float(inner_results[td]['daily_cost']) for td in range(n_td)},
        'convergence': convergence,
        'schedule': {
            str(td): {
                ess: {
                    'P_charge': inner_results[td]['schedule'][ess]['P_charge'].tolist(),
                    'P_discharge': inner_results[td]['schedule'][ess]['P_discharge'].tolist(),
                    'SOC': inner_results[td]['schedule'][ess]['SOC'].tolist(),
                }
                for ess in ESS_TYPES
            }
            for td in range(n_td)
        },
        'P_short': {str(td): inner_results[td]['P_short'].tolist() for td in range(n_td)},
        'P_curt': {str(td): inner_results[td]['P_curt'].tolist() for td in range(n_td)},
        'params_used': {
            'P_SHORTAGE': P_SHORTAGE,
            'P_CURTAIL': P_CURTAIL,
            'P_CYCLE': P_CYCLE,
            'LER_PENALTY_BASE': LER_PENALTY_BASE,
            'LER_PENALTY_SLOPE': LER_PENALTY_SLOPE,
            'pop_size': pop_size,
            'generations': generations,
        }
    }

    if log_dir:
        os.makedirs(log_dir, exist_ok=True)
        with open(os.path.join(log_dir, 'result.json'), 'w') as f:
            json.dump(result, f, indent=2, ensure_ascii=False, default=str)

    return result


# ============================================================
# 6. 调试工具：单点测试内层 LP
# ============================================================

def test_single_point(e_cap, p_cap, pv_data, load_data, weights, n_td):
    """测试单个配置点的内层 LP 行为"""
    print(f"\n{'='*60}")
    print("单点测试")
    print(f"{'='*60}")

    for td in range(n_td):
        print(f"\n--- 典型日 {td} (权重={weights[td]:.3f}) ---")
        result = build_and_solve_inner_lp(e_cap, p_cap, pv_data[td], load_data[td], verbose=True)
        if result:
            print(f"  日运行成本: {result['daily_cost']:.2f} 元")
            print(f"  LER: {result['ler']*100:.4f}%")
            print(f"  总失电: {result['p_short_total']:.2f} kWh")
            print(f"  总弃光: {result['p_curt_total']:.2f} kWh")
            # 检查是否有同时充放电
            for ess in ESS_TYPES:
                pc = result['schedule'][ess]['P_charge']
                pd = result['schedule'][ess]['P_discharge']
                both_mask = (pc > 0.001) & (pd > 0.001)
                if both_mask.any():
                    print(f"  ⚠ {ess}: {both_mask.sum()} 个时点同时充放电！")
        else:
            print("  LP 不可行！")

    # 加权汇总
    inner_results = {}
    for td in range(n_td):
        inner_results[td] = build_and_solve_inner_lp(e_cap, p_cap, pv_data[td], load_data[td])
    lcc, ler_w, c_inv, c_om, c_rep, c_res, c_run = compute_lcc(e_cap, p_cap, inner_results, weights)
    print(f"\n 加权LER: {ler_w*100:.4f}%")
    print(f" LCC (无惩罚): {lcc:.2f} 元 ({lcc/1e4:.2f} 万元)")
    print(f" 投资: {c_inv:.0f} | 运维: {c_om:.0f} | 更换: {c_rep:.0f} | 残值: {c_res:.0f} | 运行: {c_run:.0f}")
    if ler_w > LER_THRESHOLD:
        lcc_p = lcc + LER_PENALTY_BASE + LER_PENALTY_SLOPE * (ler_w - LER_THRESHOLD)
        print(f" LCC (含惩罚): {lcc_p:.2f} 元 ({lcc_p/1e4:.2f} 万元)")


# ============================================================
# 7. 主入口
# ============================================================

if __name__ == '__main__':
    import os
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    data_dir = "../../实验结果_v3/06_数据"
    log_dir = "../04_运行日志/phase1_island"

    print("=" * 60)
    print("阶段1：孤岛模式双层优化")
    print("=" * 60)
    print(f"\n调试参数:")
    print(f"  P_SHORTAGE = {P_SHORTAGE} 元/kWh")
    print(f"  P_CURTAIL = {P_CURTAIL} 元/kWh")
    print(f"  P_CYCLE = {P_CYCLE} 元/kWh")
    print(f"  LER_PENALTY_BASE = {LER_PENALTY_BASE}")
    print(f"  LER_PENALTY_SLOPE = {LER_PENALTY_SLOPE}")

    # 加载数据
    print("\n加载典型日数据...")
    pv_data, load_data, weights, n_td = load_typical_days(data_dir)
    print(f"  典型日数: {n_td}")
    print(f"  权重: {weights}")

    # 先做单点测试，检查内层 LP 行为
    print("\n" + "=" * 60)
    print("步骤1：单点测试 — 零储能配置")
    print("=" * 60)
    e_test = {ess: 0.0 for ess in ESS_TYPES}
    p_test = {ess: 0.0 for ess in ESS_TYPES}
    test_single_point(e_test, p_test, pv_data, load_data, weights, n_td)

    # 中等配置测试
    print("\n" + "=" * 60)
    print("步骤2：单点测试 — 中等LFP配置（2000kWh / 200kW）")
    print("=" * 60)
    e_test2 = {'LFP': 2000.0, 'VRB': 0.0, 'H2': 0.0, 'SC': 0.0, 'FW': 0.0}
    p_test2 = {'LFP': 200.0, 'VRB': 0.0, 'H2': 0.0, 'SC': 0.0, 'FW': 0.0}
    test_single_point(e_test2, p_test2, pv_data, load_data, weights, n_td)

    # 运行 GA
    print("\n" + "=" * 60)
    print("步骤3：运行 GA 优化")
    print("=" * 60)
    result = run_ga(pv_data, load_data, weights, n_td,
                    pop_size=30, generations=25,
                    log_dir=log_dir, verbose=True)

    print(f"\n{'='*60}")
    print("最优结果")
    print(f"{'='*60}")
    print(f"  配置:")
    for ess in ESS_TYPES:
        print(f"    {ess}: E={result['e_cap'][ess]:.2f} kWh, P={result['p_cap'][ess]:.2f} kW")
    print(f"  加权LER: {result['ler_weighted']*100:.4f}%")
    print(f"  LCC: {result['lcc']/1e4:.2f} 万元")
    print(f"  成本分解:")
    for k, v in result['cost_breakdown'].items():
        print(f"    {k}: {v/1e4:.2f} 万元")
