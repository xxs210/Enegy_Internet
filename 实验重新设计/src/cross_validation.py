"""
3×3 交叉验证运行脚本：3个阶段 × 3种算法(GA/PSO/DE)

对每个阶段-算法组合运行优化，保存结果用于后续对比分析。

用法：
    PYTHONUNBUFFERED=1 python -u cross_validation.py [phase] [algorithm]

    phase: 1, 2, 3, all (默认all)
    algorithm: ga, pso, de, all (默认all)
"""

import numpy as np
import sys, os, json, time, warnings
warnings.filterwarnings('ignore')

src_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(src_dir)

# ── 导入各阶段求解器 ──
from phase1_island_solver import (
    evaluate_individual as eval_p1_raw,
    correct_genes, BOUNDS as B_P1,
    ESS_TYPES, PARAMS as P1_PARAMS, DT, N_T, T_PROJ,
    LER_THRESHOLD, LER_PENALTY_BASE, LER_PENALTY_SLOPE,
    build_and_solve_inner_lp as lp_p1,
    load_typical_days as load_data,
)
from phase2_grid_solver import (
    evaluate_individual as eval_p2_raw,
    correct_genes_11, BOUNDS as B_P2,
)
from phase3_carbon_solver import (
    evaluate_individual as eval_p3_raw,
    correct_genes_11 as correct_genes_p3,
    BOUNDS as B_P3, CARBON_BUDGETS,
)

from solvers_pso_de import run_pso, run_de


# ============================================================
# 0. 通用 GA
# ============================================================

def run_ga(eval_fn, correct_fn, bounds_list, n_dim,
           pop_size=30, generations=30, verbose=True):
    lo = np.array([b[0] for b in bounds_list])
    hi = np.array([b[1] for b in bounds_list])

    pop = np.zeros((pop_size, n_dim))
    for d in range(n_dim):
        pop[:, d] = np.random.uniform(lo[d], hi[d], pop_size)
    for i in range(pop_size):
        pop[i] = correct_fn(pop[i])

    fitness = np.full(pop_size, np.inf)
    for i in range(pop_size):
        fitness[i] = eval_fn(pop[i])[0]

    best_idx = np.argmin(fitness)
    best_fit = fitness[best_idx]
    best_genes = pop[best_idx].copy()
    convergence = []

    for gen in range(generations):
        for i in range(pop_size):
            pop[i] = correct_fn(pop[i])
            fitness[i] = eval_fn(pop[i])[0]

        elite_idx = np.argsort(fitness)[:2]
        if fitness[elite_idx[0]] < best_fit:
            best_fit = fitness[elite_idx[0]]
            best_genes = pop[elite_idx[0]].copy()

        convergence.append({
            'gen': gen, 'best_fitness': float(best_fit),
            'avg_fitness': float(fitness.mean()),
        })
        if verbose:
            print(f"  GA  Gen {gen:2d}: best={best_fit/1e4:.2f}万  avg={fitness.mean()/1e4:.2f}万")

        # 选择
        n = pop_size; k = 3
        idx = np.random.randint(0, n, (n, k))
        best_in_group = np.argmin(fitness[idx], axis=1)
        selected = pop[idx[np.arange(n), best_in_group]]

        # 交叉 + 变异
        elites = pop[elite_idx].copy()
        next_pop = []
        for i in range(0, pop_size, 2):
            if np.random.random() < 0.7:
                p1, p2 = selected[i], selected[min(i+1, pop_size-1)]
                c1, c2 = np.zeros(n_dim), np.zeros(n_dim)
                for j in range(n_dim):
                    lj, hj = min(p1[j], p2[j]), max(p1[j], p2[j])
                    delta = (hj - lj) * 0.5
                    c1[j] = np.random.uniform(max(lo[j], lj-delta), min(hi[j], hj+delta))
                    c2[j] = np.random.uniform(max(lo[j], lj-delta), min(hi[j], hj+delta))
                next_pop.extend([c1, c2])
            else:
                next_pop.extend([selected[i].copy(), selected[min(i+1, pop_size-1)].copy()])
        for i in range(2, len(next_pop)):
            for j in range(n_dim):
                if np.random.random() < 0.3:
                    sigma = 0.1 * (hi[j] - lo[j])
                    next_pop[i][j] += np.random.normal(0, sigma)
                    next_pop[i][j] = np.clip(next_pop[i][j], lo[j], hi[j])
        for j in range(2):
            next_pop[j] = elites[j]
        pop = np.array(next_pop[:pop_size])

    return {
        'best_genes': best_genes,
        'best_fitness': float(best_fit),
        'convergence': convergence,
    }


# ============================================================
# 1. 工具函数
# ============================================================

def _bounds_list(bounds_dict, ess_types, include_grid=True):
    bl = []
    for ess in ess_types:
        bl.append(bounds_dict[ess]['E'])
    for ess in ess_types:
        bl.append(bounds_dict[ess]['P'])
    if include_grid and 'GRID' in bounds_dict:
        bl.append(bounds_dict['GRID']['P'])
    return bl


def run_combo(label, algo, eval_fn, correct_fn, bounds_list, n_dim,
              log_dir, pop_size=30, generations=30):
    print(f"\n{'='*60}")
    print(f"  {label} × {algo.upper()}  (n_dim={n_dim}, pop={pop_size}, gen={generations})")
    print(f"{'='*60}")

    t0 = time.time()
    if algo == 'ga':
        result = run_ga(eval_fn, correct_fn, bounds_list, n_dim,
                        pop_size=pop_size, generations=generations, verbose=True)
    elif algo == 'pso':
        result = run_pso(eval_fn, correct_fn, bounds_list, n_dim,
                         pop_size=pop_size, generations=generations, verbose=True)
    elif algo == 'de':
        result = run_de(eval_fn, correct_fn, bounds_list, n_dim,
                        pop_size=pop_size, generations=generations, verbose=True)
    else:
        raise ValueError(f"Unknown algo: {algo}")

    elapsed = time.time() - t0
    evals = pop_size * (generations + 1)

    # 转换 numpy 数组为可序列化的 Python 类型
    def np_to_serializable(obj):
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
    serializable = json.loads(json.dumps(result, default=np_to_serializable))

    os.makedirs(log_dir, exist_ok=True)
    fpath = os.path.join(log_dir, f'{algo}_result.json')
    with open(fpath, 'w') as f:
        json.dump(serializable, f, indent=2, ensure_ascii=False)

    print(f"  完成: best={result['best_fitness']/1e4:.2f}万"
          f"  耗时={elapsed/60:.1f}min  评估次数={evals}")
    return result, elapsed


# ============================================================
# 2. 主入口
# ============================================================

if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    data_dir = "../../实验结果_v3/06_数据"
    log_base = "../04_运行日志"

    target_phase = sys.argv[1] if len(sys.argv) > 1 else 'all'
    target_algo = sys.argv[2] if len(sys.argv) > 2 else 'all'
    phases = [1, 2, 3] if target_phase == 'all' else [int(target_phase)]
    algos = ['ga', 'pso', 'de'] if target_algo == 'all' else [target_algo]

    print("=" * 60)
    print("3×3 交叉验证")
    print(f"  阶段: {phases}  算法: {algos}")
    print("=" * 60)

    pv_data, load_data, weights, n_td = load_data(data_dir)
    print(f"\n数据: {n_td} 典型日, 权重: {weights}")

    # ── 阶段1：孤岛模式 (10维) ──
    if 1 in phases:
        print(f"\n{'#'*60}\n# 阶段1：孤岛模式 (10维)\n{'#'*60}")

        def eval_p1(genes):
            return eval_p1_raw(genes, pv_data, load_data, weights, n_td)

        bl1 = _bounds_list(B_P1, ESS_TYPES, include_grid=False)
        for algo in algos:
            run_combo("Phase1", algo, eval_p1, correct_genes, bl1, 10,
                      os.path.join(log_base, 'phase4_algorithms', 'phase1'))

    # ── 阶段2：电网交互 (11维) ──
    if 2 in phases:
        print(f"\n{'#'*60}\n# 阶段2：电网交互 (11维)\n{'#'*60}")

        def eval_p2(genes):
            return eval_p2_raw(genes, pv_data, load_data, weights, n_td)

        bl2 = _bounds_list(B_P2, ESS_TYPES, include_grid=True)
        for algo in algos:
            run_combo("Phase2", algo, eval_p2, correct_genes_11, bl2, 11,
                      os.path.join(log_base, 'phase4_algorithms', 'phase2'))

    # ── 阶段3：碳约束 (11维, 四种碳预算) ──
    if 3 in phases:
        print(f"\n{'#'*60}\n# 阶段3：碳约束 (11维)\n{'#'*60}")

        for cb in CARBON_BUDGETS:
            cb_label = f"cb_{cb}" if cb else "cb_none"

            def make_eval(_cb):
                def f(genes):
                    return eval_p3_raw(genes, pv_data, load_data, weights, n_td, _cb)
                return f

            eval_p3 = make_eval(cb)
            bl3 = _bounds_list(B_P3, ESS_TYPES, include_grid=True)
            cb_log = os.path.join(log_base, 'phase4_algorithms', 'phase3', cb_label)

            for algo in algos:
                run_combo(f"Phase3-{cb_label}", algo, eval_p3, correct_genes_p3, bl3, 11, cb_log)

    print(f"\n{'='*60}")
    print("交叉验证全部完成！")
    print(f"{'='*60}")
