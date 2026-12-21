"""
加权和 + PSO 并行扫权重 → 高质量 Pareto 前沿
min  w1*f1_norm + w2*f2_norm + w3*f3_norm

用法:
    python weighted_pareto.py              # 正式: 21权重 × pop=20 gen=20, 6并行
    python weighted_pareto.py --quick      # 快速: 3权重 × pop=5 gen=3, 串行测试
    python weighted_pareto.py --workers 8  # 自定义并行数

输出: ../04_运行日志/weighted_pareto_results.json
"""

import sys, os, time, json, warnings, itertools
from concurrent.futures import ProcessPoolExecutor, as_completed

warnings.filterwarnings("ignore")

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
MID_DIR = os.path.dirname(SRC_DIR)
PROJ_ROOT = os.path.dirname(MID_DIR)
sys.path.insert(0, os.path.join(PROJ_ROOT, "实验重新设计", "src"))
sys.path.insert(0, SRC_DIR)

import numpy as np
from solvers_pso_de import run_pso
from phase3_carbon_solver import (
    evaluate_individual, correct_genes_11, ESS_TYPES, PARAMS, BOUNDS,
    DT, N_T, T_PROJ, LER_THRESHOLD, TOU_PRICE, SELL_PRICE,
    CO2_FACTOR, CARBON_TAX, GRID_INV_COST, GRID_OM_COST_YEAR,
    build_and_solve_inner_lp, load_typical_days,
)

LOG_DIR = os.path.join(MID_DIR, "04_运行日志")
os.makedirs(LOG_DIR, exist_ok=True)
OUTPUT_PATH = os.path.join(LOG_DIR, "weighted_pareto_results.json")
CKPT_PATH = os.path.join(LOG_DIR, "weighted_pareto_checkpoint.json")
DATA_DIR = os.path.join(PROJ_ROOT, "实验结果_v3", "06_数据")

# 归一化基准 (来自CB扫描经验值)
NORM = {"lcc_min": 260e4, "lcc_max": 600e4,
        "carbon_min": 0.0, "carbon_max": 140e3,
        "ler_min": 0.0, "ler_max": 0.05}

# ============================================================
# 评估函数: 加权和
# ============================================================

def make_weighted_eval(pv_data, load_data, weights_td, n_td, w_lcc, w_co2, w_ler):
    """
    返回 eval_fn(genes) → (weighted_fitness,)
    在主进程构建后通过 pickle 传给 worker
    """
    # 闭包捕获归一化参数
    lcc_min = NORM["lcc_min"]; lcc_range = max(1, NORM["lcc_max"] - NORM["lcc_min"])
    c_min  = NORM["carbon_min"]; c_range  = max(1, NORM["carbon_max"] - NORM["carbon_min"])
    ler_range = max(1e-6, NORM["ler_max"] - NORM["ler_min"])

    def eval_fn(genes):
        e_cap = {ess: max(0, genes[i]) for i, ess in enumerate(ESS_TYPES)}
        p_cap = {ess: max(0, genes[5 + i]) for i, ess in enumerate(ESS_TYPES)}
        p_grid = max(0, genes[10])

        inner = {}
        for td in range(n_td):
            r = build_and_solve_inner_lp(e_cap, p_cap, p_grid,
                                         pv_data[td], load_data[td],
                                         carbon_budget=None)
            if r is None:
                return (1e12,)
            inner[td] = r

        # LCC
        c_inv = sum(PARAMS[e]["inv_e"]*e_cap[e] + PARAMS[e]["inv_p"]*p_cap[e]
                    for e in ESS_TYPES) + GRID_INV_COST * p_grid
        c_om = sum(PARAMS[e]["om_daily"]*e_cap[e]*365*T_PROJ for e in ESS_TYPES)
        c_om += GRID_OM_COST_YEAR * T_PROJ
        c_rep = sum(PARAMS[e]["rep_ratio"]*(PARAMS[e]["inv_e"]*e_cap[e]+PARAMS[e]["inv_p"]*p_cap[e])*
                    max(0, int(np.ceil(T_PROJ/PARAMS[e]["cal_life"]))-1) for e in ESS_TYPES)
        c_res = sum(PARAMS[e]["res_ratio"]*(PARAMS[e]["inv_e"]*e_cap[e]+PARAMS[e]["inv_p"]*p_cap[e])
                    for e in ESS_TYPES)

        c_run = 0.0; ler_w = 0.0; annual_carbon = 0.0
        for td in range(n_td):
            r = inner[td]
            c_run += weights_td[td] * r["daily_cost"] * 365 * T_PROJ
            ler_w += weights_td[td] * r["ler"]
            annual_carbon += weights_td[td] * r["daily_carbon"] * 365

        lcc = c_inv + c_om + c_rep - c_res + c_run
        if ler_w > LER_THRESHOLD:
            lcc += 1e6 + 5e6 * (ler_w - 0.01)

        # 归一化 + 加权
        lcc_n = (lcc - lcc_min) / lcc_range
        c_n   = (annual_carbon - c_min) / c_range
        ler_n = (ler_w - NORM["ler_min"]) / ler_range

        fitness = w_lcc * lcc_n + w_co2 * c_n + w_ler * ler_n
        return (float(fitness),)

    return eval_fn


# ============================================================
# 单个权重的完整 PSO 运行
# ============================================================

def run_one_weight(args):
    """一个独立的 PSO 任务，在 worker 进程中执行"""
    w_lcc, w_co2, w_ler, pv_data, load_data, weights_td, n_td, pop, gen = args

    wlabel = f"wLCC={w_lcc:.1f}_wCO2={w_co2:.1f}_wLER={w_ler:.1f}"
    t0 = time.time()

    eval_fn = make_weighted_eval(pv_data, load_data, weights_td, n_td,
                                 w_lcc, w_co2, w_ler)

    # 构建 11 维边界
    lo, hi = [], []
    for ess in ESS_TYPES:
        lo.append(BOUNDS[ess]["E"][0]); hi.append(BOUNDS[ess]["E"][1])
    for ess in ESS_TYPES:
        lo.append(BOUNDS[ess]["P"][0]); hi.append(BOUNDS[ess]["P"][1])
    lo.append(BOUNDS["GRID"]["P"][0]); hi.append(BOUNDS["GRID"]["P"][1])
    bounds_list = list(zip(lo, hi))

    result = run_pso(eval_fn, correct_genes_11, bounds_list, 11,
                     pop_size=pop, generations=gen, verbose=False)
    best_genes = result["best_genes"]

    # 完整 breakdown（使用原始值，非归一化）
    bd = _compute_breakdown(best_genes, pv_data, load_data, weights_td, n_td)

    elapsed = (time.time() - t0) / 60
    print(f"  [{wlabel}] LCC={bd['lcc']/1e4:.1f}万 CO2={bd['annual_carbon']/1000:.0f}t "
          f"LER={bd['ler']*100:.2f}% {elapsed:.1f}min")

    return {
        "weights": {"w_lcc": w_lcc, "w_co2": w_co2, "w_ler": w_ler},
        "best_genes": best_genes.tolist(),
        "best_fitness": float(result["best_fitness"]),
        "convergence": result["convergence"],
        "objectives": {
            "lcc": float(bd["lcc"]),
            "annual_carbon": float(bd["annual_carbon"]),
            "ler": float(bd["ler"]),
        },
        "e_cap": bd["e_cap"], "p_cap": bd["p_cap"], "p_grid": float(bd["p_grid"]),
        "cost_breakdown": {
            "inv": float(bd["inv"]), "om": float(bd["om"]),
            "rep": float(bd["rep"]), "res": float(bd["res"]),
            "run": float(bd["run"]),
        },
        "annual_buy": float(bd["annual_buy"]),
        "annual_sell": float(bd["annual_sell"]),
        "elapsed_minutes": elapsed,
    }


# ============================================================
# Breakdown 计算
# ============================================================

def _compute_breakdown(genes, pv_data, load_data, weights_td, n_td):
    e_cap = {ess: max(0, genes[i]) for i, ess in enumerate(ESS_TYPES)}
    p_cap = {ess: max(0, genes[5 + i]) for i, ess in enumerate(ESS_TYPES)}
    p_grid = max(0, genes[10])

    inner = {}
    for td in range(n_td):
        r = build_and_solve_inner_lp(e_cap, p_cap, p_grid,
                                     pv_data[td], load_data[td], carbon_budget=None)
        if r is None:
            return {"feasible": False, "lcc": 1e12}
        inner[td] = r

    c_inv = sum(PARAMS[e]["inv_e"]*e_cap[e]+PARAMS[e]["inv_p"]*p_cap[e] for e in ESS_TYPES)
    c_inv += GRID_INV_COST * p_grid
    c_om = sum(PARAMS[e]["om_daily"]*e_cap[e]*365*T_PROJ for e in ESS_TYPES)
    c_om += GRID_OM_COST_YEAR * T_PROJ
    c_rep = sum(PARAMS[e]["rep_ratio"]*(PARAMS[e]["inv_e"]*e_cap[e]+PARAMS[e]["inv_p"]*p_cap[e])*
                max(0, int(np.ceil(T_PROJ/PARAMS[e]["cal_life"]))-1) for e in ESS_TYPES)
    c_res = sum(PARAMS[e]["res_ratio"]*(PARAMS[e]["inv_e"]*e_cap[e]+PARAMS[e]["inv_p"]*p_cap[e])
                for e in ESS_TYPES)
    c_run = 0.0; ler_w = 0.0; annual_carbon = 0.0; annual_buy = 0.0; annual_sell = 0.0
    for td in range(n_td):
        r = inner[td]
        c_run += weights_td[td] * r["daily_cost"] * 365 * T_PROJ
        ler_w += weights_td[td] * r["ler"]
        annual_carbon += weights_td[td] * r["daily_carbon"] * 365
        annual_buy += weights_td[td] * r["p_buy_total"] * 365
        annual_sell += weights_td[td] * r["p_sell_total"] * 365

    lcc = c_inv + c_om + c_rep - c_res + c_run
    if ler_w > LER_THRESHOLD:
        lcc += 1e6 + 5e6 * (ler_w - 0.01)

    return {
        "feasible": True, "lcc": float(lcc), "ler": float(ler_w),
        "annual_carbon": float(annual_carbon),
        "annual_buy": float(annual_buy), "annual_sell": float(annual_sell),
        "inv": float(c_inv), "om": float(c_om), "rep": float(c_rep),
        "res": float(c_res), "run": float(c_run),
        "e_cap": {e: float(e_cap[e]) for e in ESS_TYPES},
        "p_cap": {e: float(p_cap[e]) for e in ESS_TYPES},
        "p_grid": float(p_grid),
    }


# ============================================================
# 权重生成
# ============================================================

def generate_weights(step=0.2):
    """在 w1+w2+w3=1 三角形上均匀采样"""
    combos = []
    for w1 in np.arange(0.0, 1.001, step):
        for w2 in np.arange(0.0, 1.001 - w1, step):
            w3 = 1.0 - w1 - w2
            if w3 >= -0.001:
                combos.append((round(w1, 2), round(w2, 2), round(w3, 2)))
    return combos


# ============================================================
# 非支配排序
# ============================================================

def find_nondominated(solutions):
    """找出非支配解集（简单的 O(n²) 实现）"""
    n = len(solutions)
    dominated = [False] * n
    for i in range(n):
        fi = np.array([solutions[i]["objectives"]["lcc"],
                       solutions[i]["objectives"]["annual_carbon"],
                       solutions[i]["objectives"]["ler"]])
        for j in range(n):
            if i == j: continue
            fj = np.array([solutions[j]["objectives"]["lcc"],
                           solutions[j]["objectives"]["annual_carbon"],
                           solutions[j]["objectives"]["ler"]])
            if all(fj <= fi) and any(fj < fi):
                dominated[i] = True
                break
    return [solutions[i] for i in range(n) if not dominated[i]]


# ============================================================
# 主入口
# ============================================================

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--workers", type=int, default=6,
                        help="并行worker数")
    args = parser.parse_args()

    if args.quick:
        weight_combos = [(1.0, 0.0, 0.0), (0.5, 0.5, 0.0), (0.0, 1.0, 0.0)]
        pop, gen = 5, 3
        workers = 1
    else:
        weight_combos = generate_weights(0.2)
        pop, gen = 15, 15
        workers = args.workers

    serial = (workers <= 1)

    print("=" * 60)
    print(f"Weighted-Sum Pareto via PSO")
    print(f"  Weights: {len(weight_combos)} combos, step=0.2")
    print(f"  PSO: pop={pop}, gen={gen}")
    print(f"  Parallel: {workers} workers")
    print("=" * 60)

    # 加载数据（主进程）
    print("\nLoading typical days...")
    pv_data, load_data, weights_td, n_td = load_typical_days(DATA_DIR)
    print(f"  Typical days: {n_td}, weights: {weights_td}")

    # 构建任务列表
    tasks = [(w1, w2, w3, pv_data, load_data, weights_td, n_td, pop, gen)
             for w1, w2, w3 in weight_combos]

    # 检查断点
    done_weights = set()
    all_solutions = []
    if os.path.exists(CKPT_PATH):
        with open(CKPT_PATH, "r") as f:
            ckpt = json.load(f)
        all_solutions = ckpt.get("all_solutions", [])
        done_weights = {tuple((s["weights"]["w_lcc"], s["weights"]["w_co2"],
                               s["weights"]["w_ler"])) for s in all_solutions}
        print(f"Resuming: {len(done_weights)}/{len(weight_combos)} already done")

    pending = [t for t in tasks if (t[0], t[1], t[2]) not in done_weights]

    if pending:
        t_start = time.time()

        if serial:
            # 串行模式：直接在主进程跑，终端能看每代PSO输出
            print(f"\nRunning {len(pending)} weight combos (serial — verbose PSO)...")
            for idx, t in enumerate(pending):
                print(f"\n[{idx+1}/{len(pending)}] w=({t[0]:.1f},{t[1]:.1f},{t[2]:.1f})")
                try:
                    result = run_one_weight(t)
                    all_solutions.append(result)
                    ckpt = {"all_solutions": all_solutions,
                            "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                            "done": len(all_solutions), "total": len(weight_combos)}
                    with open(CKPT_PATH, "w") as f:
                        json.dump(_json_safe(ckpt), f, indent=2, ensure_ascii=False)
                except Exception as e:
                    print(f"  ERROR: {e}")
        else:
            # 并行模式 + 心跳线程
            print(f"\nRunning {len(pending)} weight combos ({workers} workers, "
                  f"pop={pop} gen={gen})...")
            import threading
            heartbeat = {"done": 0, "total": len(pending), "running": True}

            def _heartbeat():
                while heartbeat["running"]:
                    time.sleep(30)
                    if heartbeat["running"]:
                        print(f"  [进度] {heartbeat['done']}/{heartbeat['total']} 完成, "
                              f"已运行 {(time.time()-t_start)/60:.0f}min")

            hb_thread = threading.Thread(target=_heartbeat, daemon=True)
            hb_thread.start()

            with ProcessPoolExecutor(max_workers=workers) as pool:
                futures = {pool.submit(run_one_weight, t): t for t in pending}
                for fut in as_completed(futures):
                    try:
                        result = fut.result()
                        all_solutions.append(result)
                        heartbeat["done"] = len(all_solutions)
                        ckpt = {"all_solutions": all_solutions,
                                "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                                "done": len(all_solutions), "total": len(weight_combos)}
                        with open(CKPT_PATH, "w") as f:
                            json.dump(_json_safe(ckpt), f, indent=2, ensure_ascii=False)
                    except Exception as e:
                        w = futures[fut]
                        print(f"  ERROR w=({w[0]:.1f},{w[1]:.1f},{w[2]:.1f}): {e}")

            heartbeat["running"] = False

        elapsed = (time.time() - t_start) / 60
        print(f"\nCompleted {len(pending)} tasks in {elapsed:.1f} min")

    # 非支配排序
    print("\nFinding non-dominated solutions...")
    pareto = find_nondominated(all_solutions)
    unique_pareto = []
    seen = set()
    for s in pareto:
        key = (round(s["objectives"]["lcc"] / 1e4, 1),
               round(s["objectives"]["annual_carbon"] / 1000, 1),
               round(s["objectives"]["ler"] * 100, 2))
        if key not in seen:
            seen.add(key)
            unique_pareto.append(s)

    # 保存最终结果
    output = {
        "metadata": {
            "created": time.strftime("%Y-%m-%d %H:%M:%S"),
            "method": "Weighted-Sum + PSO",
            "n_weights": len(weight_combos),
            "weight_step": 0.2,
            "psp_pop_size": pop,
            "pso_generations": gen,
            "n_workers": workers,
            "normalization": NORM,
            "n_all_solutions": len(all_solutions),
            "n_pareto": len(unique_pareto),
        },
        "all_solutions": all_solutions,
        "pareto_front": unique_pareto,
        "pareto_summary": {
            "n_solutions": len(unique_pareto),
            "lcc_range": [min(s["objectives"]["lcc"] for s in unique_pareto),
                          max(s["objectives"]["lcc"] for s in unique_pareto)],
            "carbon_range": [min(s["objectives"]["annual_carbon"] for s in unique_pareto),
                             max(s["objectives"]["annual_carbon"] for s in unique_pareto)],
            "ler_range": [min(s["objectives"]["ler"] for s in unique_pareto),
                          max(s["objectives"]["ler"] for s in unique_pareto)],
        },
    }

    with open(OUTPUT_PATH, "w") as f:
        json.dump(_json_safe(output), f, indent=2, ensure_ascii=False)

    print(f"\nResults saved: {OUTPUT_PATH}")
    print(f"Total solutions: {len(all_solutions)}")
    print(f"Pareto front: {len(unique_pareto)} non-dominated")
    print(f"LCC range: {output['pareto_summary']['lcc_range'][0]/1e4:.1f}"
          f" ~ {output['pareto_summary']['lcc_range'][1]/1e4:.1f} 万")
    print(f"Carbon range: {output['pareto_summary']['carbon_range'][0]/1000:.0f}"
          f" ~ {output['pareto_summary']['carbon_range'][1]/1000:.0f} t/y")
    print(f"LER range: {output['pareto_summary']['ler_range'][0]*100:.2f}"
          f" ~ {output['pareto_summary']['ler_range'][1]*100:.2f} %")

    # 多储能统计
    ms = sum(1 for s in unique_pareto
             if sum(1 for e in ESS_TYPES if s["e_cap"][e] > 10) >= 2)
    print(f"Multi-storage solutions: {ms}/{len(unique_pareto)}")

    if os.path.exists(CKPT_PATH):
        os.remove(CKPT_PATH)


def _json_safe(obj):
    if isinstance(obj, (np.integer,)): return int(obj)
    if isinstance(obj, (np.floating,)): return float(obj)
    if isinstance(obj, (np.bool_,)): return bool(obj)
    if isinstance(obj, np.ndarray): return obj.tolist()
    if isinstance(obj, dict): return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)): return [_json_safe(v) for v in obj]
    return obj


if __name__ == "__main__":
    main()
