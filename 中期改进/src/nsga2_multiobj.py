"""
NSGA-II 三维多目标优化: min {LCC, 年碳排放, LER}
基于 pymoo 库，内层复用 phase3 LP 调度

用法:
    python nsga2_multiobj.py                 # 正式运行 pop=50, gen=50
    python nsga2_multiobj.py --quick         # 快速测试 pop=10, gen=5
    python nsga2_multiobj.py --pop 30 --gen 30  # 自定义

输出: ../04_运行日志/nsga2_pareto_results.json
"""

import sys, os, time, json, warnings
warnings.filterwarnings("ignore")

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
MID_DIR = os.path.dirname(SRC_DIR)
PROJ_ROOT = os.path.dirname(MID_DIR)
sys.path.insert(0, os.path.join(PROJ_ROOT, "实验重新设计", "src"))
sys.path.insert(0, SRC_DIR)

import numpy as np
from pymoo.algorithms.moo.nsga2 import NSGA2
from pymoo.core.problem import Problem
from pymoo.operators.crossover.sbx import SBX
from pymoo.operators.mutation.pm import PM
from pymoo.operators.sampling.rnd import FloatRandomSampling
from pymoo.optimize import minimize
from pymoo.core.callback import Callback

from phase3_carbon_solver import (
    ESS_TYPES, PARAMS, BOUNDS, DT, N_T, T_PROJ, LER_THRESHOLD,
    TOU_PRICE, SELL_PRICE, CO2_FACTOR, CARBON_TAX,
    GRID_INV_COST, GRID_OM_COST_YEAR,
    build_and_solve_inner_lp, load_typical_days,
)

DATA_DIR = os.path.join(PROJ_ROOT, "实验结果_v3", "06_数据")
LOG_DIR = os.path.join(MID_DIR, "04_运行日志")
os.makedirs(LOG_DIR, exist_ok=True)
OUTPUT_PATH = os.path.join(LOG_DIR, "nsga2_pareto_results.json")
CKPT_PATH = os.path.join(LOG_DIR, "nsga2_checkpoint.json")

# ============================================================
# 数据收集回调
# ============================================================

class DataCollector(Callback):
    """每代结束后收集全部个体数据"""

    def __init__(self):
        super().__init__()
        self.per_generation = []
        self.start_time = None

    def notify(self, algorithm):
        if self.start_time is None:
            self.start_time = time.time()

        gen = algorithm.n_gen
        pop = algorithm.pop
        X = pop.get("X")
        F = pop.get("F")
        G_raw = pop.get("G")
        G = G_raw if G_raw is not None else np.zeros((len(X), 1))

        # 非支配排序 — 找到 Pareto front 个体
        from pymoo.util.nds.non_dominated_sorting import NonDominatedSorting
        nds = NonDominatedSorting()
        fronts = nds.do(F)
        pareto_idx = fronts[0].tolist() if fronts else list(range(len(X)))

        # 收集种群
        population = []
        for i in range(len(X)):
            population.append({
                "genes": X[i].tolist(),
                "objectives": {"lcc": float(F[i, 0]),
                               "annual_carbon": float(F[i, 1]),
                               "ler": float(F[i, 2])},
                "constraint_violation": float(G[i].sum()) if G.shape[1] > 0 else 0.0,
            })

        gen_data = {
            "gen": int(gen),
            "population": population,
            "pareto_indices": pareto_idx,
            "n_nondominated": len(pareto_idx),
            "elapsed_seconds": time.time() - self.start_time,
        }
        self.per_generation.append(gen_data)
        self._save_checkpoint()

        n_nd = len(pareto_idx)
        print(f"  NSGA-II Gen {gen:3d}: pop={len(X)}  non-dominated={n_nd}  "
              f"elapsed={gen_data['elapsed_seconds']:.0f}s")

    def _save_checkpoint(self):
        ckpt = {"per_generation": self.per_generation, "saved_at": time.time()}
        with open(CKPT_PATH, "w") as f:
            json.dump(ckpt, f, indent=2, ensure_ascii=False)


# ============================================================
# pymoo Problem
# ============================================================

class MicrogridMOProblem(Problem):
    """
    三目标问题:
      f1 = LCC (元)
      f2 = 年碳排放 (kgCO2/year)
      f3 = LER (% as fraction 0-1)
    约束: LER<=5% + C-rate修复后写回X
    """

    def __init__(self, pv_data, load_data, weights, n_td):
        self.pv_data = pv_data
        self.load_data = load_data
        self.weights = weights
        self.n_td = n_td

        xl, xu = [], []
        for ess in ESS_TYPES:
            xl.append(BOUNDS[ess]["E"][0]); xu.append(BOUNDS[ess]["E"][1])
        for ess in ESS_TYPES:
            xl.append(BOUNDS[ess]["P"][0]); xu.append(BOUNDS[ess]["P"][1])
        xl.append(BOUNDS["GRID"]["P"][0]); xu.append(BOUNDS["GRID"]["P"][1])

        # n_constr=2: [LER violation, total C-rate violation]
        super().__init__(n_var=11, n_obj=3, n_constr=2,
                         xl=np.array(xl), xu=np.array(xu))

    def _evaluate(self, X, out, *args, **kwargs):
        n_pop = len(X)
        F = np.zeros((n_pop, 3))
        G = np.zeros((n_pop, 2))

        for i in range(n_pop):
            genes = X[i].copy()
            # C-rate修复 + 写回X（关键：让pymoo拿到正确的基因）
            cr_violation = 0.0
            for j, ess in enumerate(ESS_TYPES):
                e_val = max(0, genes[j])
                p_val = max(0, genes[5 + j])
                max_cr = max(PARAMS[ess]["cr_max"], PARAMS[ess]["dr_max"])
                max_p_allowed = e_val * max_cr
                if p_val > max_p_allowed and e_val > 0.01:
                    cr_violation += (p_val - max_p_allowed) / max(1, max_p_allowed)
                    genes[5 + j] = max_p_allowed
                if e_val <= 0.01:
                    if p_val > 0.01:
                        cr_violation += p_val / 100.0  # 惩罚无容量但有功率
                    genes[5 + j] = 0.0
            X[i] = genes  # 写回！

            lcc, carbon, ler, feasible = self._eval_one(genes)
            F[i, 0] = lcc
            F[i, 1] = carbon
            F[i, 2] = ler
            G[i, 0] = max(0.0, ler - 0.05)
            G[i, 1] = cr_violation

        out["F"] = F
        out["G"] = G

    def _eval_one(self, genes):
        """对单个个体运行LP，返回 (lcc, annual_carbon, ler, feasible)"""
        e_cap = {ess: max(0, genes[i]) for i, ess in enumerate(ESS_TYPES)}
        p_cap = {ess: max(0, genes[5 + i]) for i, ess in enumerate(ESS_TYPES)}
        p_grid = max(0, genes[10])

        inner_results = {}
        for td in range(self.n_td):
            r = build_and_solve_inner_lp(
                e_cap, p_cap, p_grid,
                self.pv_data[td], self.load_data[td],
                carbon_budget=None,  # 无碳约束—碳排放是目标不是约束
            )
            if r is None:
                return 1e12, 1e9, 1.0, False
            inner_results[td] = r

        # 投资成本
        c_inv = sum(PARAMS[e]["inv_e"] * e_cap[e] + PARAMS[e]["inv_p"] * p_cap[e]
                    for e in ESS_TYPES) + GRID_INV_COST * p_grid
        c_om = sum(PARAMS[e]["om_daily"] * e_cap[e] * 365 * T_PROJ for e in ESS_TYPES)
        c_om += GRID_OM_COST_YEAR * T_PROJ
        c_rep = sum(
            PARAMS[e]["rep_ratio"]
            * (PARAMS[e]["inv_e"] * e_cap[e] + PARAMS[e]["inv_p"] * p_cap[e])
            * max(0, int(np.ceil(T_PROJ / PARAMS[e]["cal_life"])) - 1)
            for e in ESS_TYPES
        )
        c_res = sum(
            PARAMS[e]["res_ratio"]
            * (PARAMS[e]["inv_e"] * e_cap[e] + PARAMS[e]["inv_p"] * p_cap[e])
            for e in ESS_TYPES
        )

        c_run = 0.0
        ler_w = 0.0
        annual_carbon = 0.0
        annual_buy = 0.0
        annual_sell = 0.0

        for td in range(self.n_td):
            r = inner_results[td]
            c_run += self.weights[td] * r["daily_cost"] * 365 * T_PROJ
            ler_w += self.weights[td] * r["ler"]
            annual_carbon += self.weights[td] * r["daily_carbon"] * 365
            annual_buy += self.weights[td] * r["p_buy_total"] * 365
            annual_sell += self.weights[td] * r["p_sell_total"] * 365

        lcc = c_inv + c_om + c_rep - c_res + c_run

        return (float(lcc), float(annual_carbon), float(ler_w), True)


# ============================================================
# 最终Pareto前沿详细分解
# ============================================================

def _repair(genes):
    """C-rate修复（与Problem._evaluate中的逻辑一致）"""
    g = genes.copy()
    for j, ess in enumerate(ESS_TYPES):
        e_val = max(0, g[j]); p_val = max(0, g[5 + j])
        max_cr = max(PARAMS[ess]["cr_max"], PARAMS[ess]["dr_max"])
        if p_val > e_val * max_cr and e_val > 0.01:
            g[5 + j] = e_val * max_cr
        if e_val <= 0.01:
            g[5 + j] = 0.0
    return g

def compute_full_breakdown(genes, pv_data, load_data, weights, n_td):
    """对Pareto前沿上的每个解计算完整breakdown"""
    genes = _repair(genes)
    e_cap = {ess: max(0, genes[i]) for i, ess in enumerate(ESS_TYPES)}
    p_cap = {ess: max(0, genes[5 + i]) for i, ess in enumerate(ESS_TYPES)}
    p_grid = max(0, genes[10])

    inner_results = {}
    for td in range(n_td):
        r = build_and_solve_inner_lp(e_cap, p_cap, p_grid,
                                     pv_data[td], load_data[td],
                                     carbon_budget=None)
        if r is None:
            return None
        inner_results[td] = r

    c_inv = sum(PARAMS[e]["inv_e"] * e_cap[e] + PARAMS[e]["inv_p"] * p_cap[e]
                for e in ESS_TYPES) + GRID_INV_COST * p_grid
    c_om = sum(PARAMS[e]["om_daily"] * e_cap[e] * 365 * T_PROJ for e in ESS_TYPES)
    c_om += GRID_OM_COST_YEAR * T_PROJ
    c_rep = sum(
        PARAMS[e]["rep_ratio"]
        * (PARAMS[e]["inv_e"] * e_cap[e] + PARAMS[e]["inv_p"] * p_cap[e])
        * max(0, int(np.ceil(T_PROJ / PARAMS[e]["cal_life"])) - 1)
        for e in ESS_TYPES
    )
    c_res = sum(
        PARAMS[e]["res_ratio"]
        * (PARAMS[e]["inv_e"] * e_cap[e] + PARAMS[e]["inv_p"] * p_cap[e])
        for e in ESS_TYPES
    )

    c_run = 0.0; ler_w = 0.0
    annual_carbon = 0.0; annual_buy = 0.0; annual_sell = 0.0

    for td in range(n_td):
        r = inner_results[td]
        c_run += weights[td] * r["daily_cost"] * 365 * T_PROJ
        ler_w += weights[td] * r["ler"]
        annual_carbon += weights[td] * r["daily_carbon"] * 365
        annual_buy += weights[td] * r["p_buy_total"] * 365
        annual_sell += weights[td] * r["p_sell_total"] * 365

    lcc = c_inv + c_om + c_rep - c_res + c_run

    return {
        "genes": genes.tolist(),
        "e_cap": {e: float(e_cap[e]) for e in ESS_TYPES},
        "p_cap": {e: float(p_cap[e]) for e in ESS_TYPES},
        "p_grid": float(p_grid),
        "objectives": {
            "lcc": float(lcc),
            "annual_carbon": float(annual_carbon),
            "ler": float(ler_w),
        },
        "cost_breakdown": {
            "inv": float(c_inv), "om": float(c_om), "rep": float(c_rep),
            "res": float(c_res), "run": float(c_run),
        },
        "annual_buy": float(annual_buy),
        "annual_sell": float(annual_sell),
    }


# ============================================================
# 主入口
# ============================================================

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--pop", type=int, default=None)
    parser.add_argument("--gen", type=int, default=None)
    args = parser.parse_args()

    if args.quick:
        pop_size, n_gen = 10, 5
    else:
        pop_size = args.pop or 50
        n_gen = args.gen or 50

    print("=" * 60)
    print(f"NSGA-II Multi-Objective: pop={pop_size}, gen={n_gen}")
    print("=" * 60)

    # 加载数据
    print("\nLoading typical days...")
    pv_data, load_data, weights, n_td = load_typical_days(DATA_DIR)
    print(f"  Typical days: {n_td}, weights: {weights}")

    # 构建 Problem
    problem = MicrogridMOProblem(pv_data, load_data, weights, n_td)

    # NSGA-II 算法
    algorithm = NSGA2(
        pop_size=pop_size,
        sampling=FloatRandomSampling(),
        crossover=SBX(prob=0.9, eta=15),
        mutation=PM(prob=1.0 / 11, eta=20),
        eliminate_duplicates=True,
    )

    # 回调
    collector = DataCollector()

    print(f"\nStarting optimization ({pop_size} × {n_gen} = {pop_size * n_gen} evals)")
    print(f"Estimated LP calls: {pop_size * n_gen * n_td} (×3 typical days)")
    t_start = time.time()

    res = minimize(
        problem,
        algorithm,
        ("n_gen", n_gen),
        seed=int(time.time() % 10000),
        verbose=False,
        callback=collector,
    )

    total_time = (time.time() - t_start) / 60
    print(f"\nCompleted in {total_time:.1f} min")

    # ── 最终Pareto前沿详细分解 ──
    print("Computing full breakdown for Pareto front...")
    X_final = res.X
    F_final = res.F

    final_pareto = []
    for i in range(len(X_final)):
        bd = compute_full_breakdown(X_final[i], pv_data, load_data, weights, n_td)
        if bd:
            final_pareto.append(bd)

    # ── 构建完整输出 ──
    output = {
        "metadata": {
            "created": time.strftime("%Y-%m-%d %H:%M:%S"),
            "algorithm": "NSGA-II",
            "pop_size": pop_size,
            "generations": n_gen,
            "n_objectives": 3,
            "objectives": ["LCC (yuan)", "Annual Carbon (kgCO2)", "LER (fraction)"],
            "n_variables": 11,
            "variables": ["E_LFP","E_VRB","E_H2","E_SC","E_FW",
                          "P_LFP","P_VRB","P_H2","P_SC","P_FW","P_grid"],
            "n_typical_days": int(n_td),
            "total_time_minutes": total_time,
        },
        "per_generation": collector.per_generation,
        "final_pareto_front": final_pareto,
        "final_pareto_summary": {
            "n_solutions": len(final_pareto),
            "lcc_range": [min(s["objectives"]["lcc"] for s in final_pareto),
                          max(s["objectives"]["lcc"] for s in final_pareto)],
            "carbon_range": [min(s["objectives"]["annual_carbon"] for s in final_pareto),
                             max(s["objectives"]["annual_carbon"] for s in final_pareto)],
            "ler_range": [min(s["objectives"]["ler"] for s in final_pareto),
                          max(s["objectives"]["ler"] for s in final_pareto)],
        },
    }

    # 保存
    # 先将numpy类型转为原生Python类型
    def to_native(obj):
        if isinstance(obj, (np.integer,)): return int(obj)
        if isinstance(obj, (np.floating,)): return float(obj)
        if isinstance(obj, (np.bool_,)): return bool(obj)
        if isinstance(obj, np.ndarray): return obj.tolist()
        if isinstance(obj, dict): return {k: to_native(v) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)): return [to_native(v) for v in obj]
        return obj

    with open(OUTPUT_PATH, "w") as f:
        json.dump(to_native(output), f, indent=2, ensure_ascii=False)

    print(f"\nResults saved: {OUTPUT_PATH}")
    kb = os.path.getsize(OUTPUT_PATH) / 1024
    print(f"File size: {kb:.0f} KB")
    print(f"Pareto front: {len(final_pareto)} non-dominated solutions")
    print(f"Per-generation records: {len(collector.per_generation)}")

    # 清理检查点
    if os.path.exists(CKPT_PATH):
        os.remove(CKPT_PATH)

    # 快速摘要
    print(f"\n{'='*60}")
    print("Pareto Front Summary")
    print(f"{'='*60}")
    print(f"  LCC range:    {output['final_pareto_summary']['lcc_range'][0]/1e4:.1f}"
          f" ~ {output['final_pareto_summary']['lcc_range'][1]/1e4:.1f} 万")
    print(f"  Carbon range: {output['final_pareto_summary']['carbon_range'][0]/1000:.1f}"
          f" ~ {output['final_pareto_summary']['carbon_range'][1]/1000:.1f} t/y")
    print(f"  LER range:    {output['final_pareto_summary']['ler_range'][0]*100:.2f}"
          f" ~ {output['final_pareto_summary']['ler_range'][1]*100:.2f} %")

    # 检查多储能共存
    multi_storage_count = 0
    for s in final_pareto:
        active = sum(1 for e in ESS_TYPES if s["e_cap"][e] > 10)
        if active >= 2:
            multi_storage_count += 1
    print(f"  Multi-storage (>=2) solutions: {multi_storage_count}/{len(final_pareto)}")


if __name__ == "__main__":
    main()
