"""
PSO 和 DE 外层搜索算法 — 替代 GA，用于 3×3 交叉验证

PSO: w 0.9→0.4, c1=c2=2.0, pop=30, gen=25
DE:  F=0.8, CR=0.9, pop=30, gen=25

与 GA 共享相同的 evaluate + correct_genes 接口，可直接替换。
"""

import numpy as np
import json, os, time


def run_pso(evaluate_fn, correct_genes, bounds_list, n_dim,
            pop_size=30, generations=30, w_start=0.9, w_end=0.4,
            c1=2.0, c2=2.0, verbose=True):
    """
    粒子群优化。

    Args:
        evaluate_fn: callable(particle) -> (fitness,)
        correct_genes: callable(particle) -> corrected_particle
        bounds_list: list of (lo, hi) for each dimension
        n_dim: dimensionality
        pop_size: 粒子数
        generations: 迭代代数
        w_start, w_end: 惯性权重线性递减
        c1, c2: 认知/社会加速系数
        verbose: 打印每代信息

    Returns:
        dict: best_genes, best_fitness, convergence, ...
    """
    lo = np.array([b[0] for b in bounds_list])
    hi = np.array([b[1] for b in bounds_list])

    # 初始化
    pos = np.zeros((pop_size, n_dim))
    vel = np.zeros((pop_size, n_dim))
    for d in range(n_dim):
        pos[:, d] = np.random.uniform(lo[d], hi[d], pop_size)
        vel[:, d] = np.random.uniform(-(hi[d]-lo[d])*0.1, (hi[d]-lo[d])*0.1, pop_size)

    for i in range(pop_size):
        pos[i] = correct_genes(pos[i])

    # 评估初始种群
    fitness = np.full(pop_size, np.inf)
    for i in range(pop_size):
        fitness[i] = evaluate_fn(pos[i])[0]

    pbest_pos = pos.copy()
    pbest_fit = fitness.copy()
    gbest_idx = np.argmin(fitness)
    gbest_pos = pos[gbest_idx].copy()
    gbest_fit = fitness[gbest_idx]

    convergence = []

    for gen in range(generations):
        w = w_start + (w_end - w_start) * gen / max(1, generations - 1)

        for i in range(pop_size):
            r1, r2 = np.random.random(n_dim), np.random.random(n_dim)
            vel[i] = w * vel[i] + c1 * r1 * (pbest_pos[i] - pos[i]) + c2 * r2 * (gbest_pos - pos[i])
            pos[i] = pos[i] + vel[i]
            pos[i] = np.clip(pos[i], lo, hi)
            pos[i] = correct_genes(pos[i])

        # 评估
        for i in range(pop_size):
            fitness[i] = evaluate_fn(pos[i])[0]
            if fitness[i] < pbest_fit[i]:
                pbest_fit[i] = fitness[i]
                pbest_pos[i] = pos[i].copy()
            if fitness[i] < gbest_fit:
                gbest_fit = fitness[i]
                gbest_pos = pos[i].copy()

        convergence.append({
            'gen': gen,
            'best_fitness': float(gbest_fit),
            'avg_fitness': float(fitness.mean()),
            'best_genes': gbest_pos.tolist(),
        })

        if verbose:
            g = gbest_pos
            gene_str = (f"E_LFP={g[0]:.0f} E_VRB={g[1]:.0f} E_H2={g[2]:.0f} "
                        f"E_SC={g[3]:.0f} E_FW={g[4]:.0f} | "
                        f"P_LFP={g[5]:.0f} P_VRB={g[6]:.0f} P_H2={g[7]:.0f} "
                        f"P_SC={g[8]:.0f} P_FW={g[9]:.0f} | P_grid={g[10]:.0f}")
            print(f"  PSO Gen {gen:2d}: best={gbest_fit/1e4:.2f}万  avg={fitness.mean()/1e4:.2f}万")
            print(f"         genes: {gene_str}")

    return {
        'best_genes': gbest_pos,
        'best_fitness': float(gbest_fit),
        'convergence': convergence,
    }


def run_de(evaluate_fn, correct_genes, bounds_list, n_dim,
           pop_size=30, generations=30, F=0.8, CR=0.9, verbose=True):
    """
    差分进化算法 (DE/rand/1/bin)。

    Args:
        evaluate_fn: callable(individual) -> (fitness,)
        correct_genes: callable(individual) -> corrected_individual
        bounds_list: list of (lo, hi) for each dimension
        n_dim: dimensionality
        pop_size: 种群大小
        generations: 迭代代数
        F: 变异因子
        CR: 交叉概率
        verbose: 打印每代信息

    Returns:
        dict: best_genes, best_fitness, convergence, ...
    """
    lo = np.array([b[0] for b in bounds_list])
    hi = np.array([b[1] for b in bounds_list])

    # 初始化
    pop = np.zeros((pop_size, n_dim))
    for d in range(n_dim):
        pop[:, d] = np.random.uniform(lo[d], hi[d], pop_size)

    for i in range(pop_size):
        pop[i] = correct_genes(pop[i])

    fitness = np.full(pop_size, np.inf)
    for i in range(pop_size):
        fitness[i] = evaluate_fn(pop[i])[0]

    best_idx = np.argmin(fitness)
    best_genes = pop[best_idx].copy()
    best_fitness = fitness[best_idx]

    convergence = []

    for gen in range(generations):
        for i in range(pop_size):
            # 选三个不同的个体
            candidates = [j for j in range(pop_size) if j != i]
            a, b, c = pop[np.random.choice(candidates, 3, replace=False)]

            # 变异
            mutant = a + F * (b - c)
            mutant = np.clip(mutant, lo, hi)

            # 交叉 (binomial)
            trial = pop[i].copy()
            j_rand = np.random.randint(n_dim)
            for j in range(n_dim):
                if np.random.random() < CR or j == j_rand:
                    trial[j] = mutant[j]

            trial = correct_genes(trial)

            # 选择
            trial_fit = evaluate_fn(trial)[0]
            if trial_fit <= fitness[i]:
                pop[i] = trial
                fitness[i] = trial_fit
                if trial_fit < best_fitness:
                    best_fitness = trial_fit
                    best_genes = trial.copy()

        convergence.append({
            'gen': gen,
            'best_fitness': float(best_fitness),
            'avg_fitness': float(fitness.mean()),
            'best_genes': best_genes.tolist(),
        })

        if verbose:
            print(f"  DE  Gen {gen:2d}: best={best_fitness/1e4:.2f}万  avg={fitness.mean()/1e4:.2f}万")

    return {
        'best_genes': best_genes,
        'best_fitness': float(best_fitness),
        'convergence': convergence,
    }
