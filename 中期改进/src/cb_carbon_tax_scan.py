"""
CB (碳预算) 敏感性扫描 + 碳税敏感性扫描
基于 Phase 3 碳约束双层优化模型，使用 PSO 算法

用法:
    python cb_carbon_tax_scan.py              # 全量运行
    python cb_carbon_tax_scan.py --cb-only    # 只扫CB
    python cb_carbon_tax_scan.py --tax-only   # 只扫碳税
    python cb_carbon_tax_scan.py --quick      # 快速测试 (pop=5,gen=3)

输出: ../04_运行日志/cb_sensitivity_results.json
"""

import sys, os

# ── 路径设置 ──
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
MID_DIR = os.path.dirname(SRC_DIR)                     # 中期改进/
PROJ_ROOT = os.path.dirname(MID_DIR)                   # 项目根目录
sys.path.insert(0, os.path.join(PROJ_ROOT, "实验重新设计", "src"))
sys.path.insert(0, SRC_DIR)                                    # 本地修改版优先

import numpy as np
import json, time, warnings, copy
warnings.filterwarnings("ignore")

from phase3_carbon_solver import (
    evaluate_individual, correct_genes_11, BOUNDS, ESS_TYPES, PARAMS,
    CO2_FACTOR, CARBON_TAX, DT, N_T, T_PROJ, LER_THRESHOLD,
    LER_PENALTY_BASE, LER_PENALTY_SLOPE,
    TOU_PRICE, SELL_PRICE, GRID_INV_COST, GRID_OM_COST_YEAR,
    build_and_solve_inner_lp, load_typical_days,
)
from solvers_pso_de import run_pso

# ── 常量 ──
CB_SCAN_VALUES = [None, 800, 500, 450, 400, 350, 300, 250, 200, 150, 120, 100]
CARBON_TAX_VALUES = [0.02, 0.05, 0.10, 0.15, 0.20]
POP_SIZE = 30
GENERATIONS = 30

LOG_DIR = os.path.join(MID_DIR, "04_运行日志")
os.makedirs(LOG_DIR, exist_ok=True)
OUTPUT_PATH = os.path.join(LOG_DIR, "cb_sensitivity_results.json")
CKPT_PATH = os.path.join(LOG_DIR, "cb_sensitivity_checkpoint.json")

DATA_DIR = os.path.join(PROJ_ROOT, "实验结果_v3", "06_数据")
EXISTING_LOG_DIR = os.path.join(PROJ_ROOT, "实验重新设计", "04_运行日志")


# ============================================================
# 辅助函数
# ============================================================

def cb_to_label(cb):
    """CB值 → 目录标签"""
    return "cb_none" if cb is None else f"cb_{int(cb)}"


def _make_bounds_list(include_grid=True):
    """构造 (lo, hi) 边界列表，与 cross_validation._bounds_list 一致"""
    lo, hi = [], []
    for ess in ESS_TYPES:
        lo.append(BOUNDS[ess]["E"][0]); hi.append(BOUNDS[ess]["E"][1])
    for ess in ESS_TYPES:
        lo.append(BOUNDS[ess]["P"][0]); hi.append(BOUNDS[ess]["P"][1])
    if include_grid:
        lo.append(BOUNDS["GRID"]["P"][0]); hi.append(BOUNDS["GRID"]["P"][1])
    return list(zip(lo, hi))


def _compute_full_breakdown(genes, pv_data, load_data, weights, n_td, cb,
                            carbon_tax_override=None):
    """
    给定基因，运行 LP 并返回完整 cost breakdown。
    不修改全局状态（通过 try/finally 保证 carbon_tax 恢复）。
    """
    import phase3_carbon_solver as p3

    e_cap = {ess: genes[i] for i, ess in enumerate(ESS_TYPES)}
    p_cap = {ess: genes[5 + i] for i, ess in enumerate(ESS_TYPES)}
    p_grid = genes[10]

    # Monkey-patch carbon tax if needed
    old_tax = p3.CARBON_TAX
    if carbon_tax_override is not None:
        p3.CARBON_TAX = carbon_tax_override

    try:
        inner_results = {}
        for td in range(n_td):
            r = build_and_solve_inner_lp(e_cap, p_cap, p_grid,
                                         pv_data[td], load_data[td],
                                         carbon_budget=cb)
            if r is None:
                return {"feasible": False, "lcc": 1e12}
            inner_results[td] = r

        # LCC 各项
        c_inv = sum(PARAMS[e]["inv_e"] * e_cap[e] + PARAMS[e]["inv_p"] * p_cap[e]
                    for e in ESS_TYPES)
        c_inv += GRID_INV_COST * p_grid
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
        annual_buy = 0.0
        annual_sell = 0.0
        annual_carbon = 0.0
        for td in range(n_td):
            r = inner_results[td]
            c_run += weights[td] * r["daily_cost"] * 365 * T_PROJ
            ler_w += weights[td] * r["ler"]
            annual_buy += weights[td] * r["p_buy_total"] * 365
            annual_sell += weights[td] * r["p_sell_total"] * 365
            annual_carbon += weights[td] * r["daily_carbon"] * 365

        lcc = c_inv + c_om + c_rep - c_res + c_run
        if ler_w > LER_THRESHOLD:
            lcc += LER_PENALTY_BASE + LER_PENALTY_SLOPE * (ler_w - LER_THRESHOLD)

        cb_annual = cb * 365 / 1000 if cb is not None else None
        carbon_binding = bool(cb_annual is not None
                              and annual_carbon <= cb_annual * 1000 * 1.01)

        return {
            "feasible": True,
            "lcc": float(lcc),
            "ler": float(ler_w),
            "inv": float(c_inv),
            "om": float(c_om),
            "rep": float(c_rep),
            "res": float(c_res),
            "run": float(c_run),
            "annual_buy": float(annual_buy),
            "annual_sell": float(annual_sell),
            "annual_carbon": float(annual_carbon),
            "e_cap": {e: float(e_cap[e]) for e in ESS_TYPES},
            "p_cap": {e: float(p_cap[e]) for e in ESS_TYPES},
            "p_grid": float(p_grid),
            "carbon_binding": carbon_binding,
            "cb_annual_tons": cb_annual,
        }
    finally:
        p3.CARBON_TAX = old_tax


def _load_existing_pso(cb_label):
    """读取已有PSO结果，返回 (best_genes, convergence) 或 (None, None)"""
    pso_path = os.path.join(EXISTING_LOG_DIR, "phase4_algorithms", "phase3",
                            cb_label, "pso_result.json")
    if not os.path.exists(pso_path):
        return None, None
    with open(pso_path, "r") as f:
        data = json.load(f)
    return np.array(data["best_genes"]), data["convergence"]


def _load_existing_de(cb_label):
    """读取已有DE结果，返回 lcc 或 None"""
    de_path = os.path.join(EXISTING_LOG_DIR, "phase4_algorithms", "phase3",
                           cb_label, "de_result.json")
    if not os.path.exists(de_path):
        return None
    try:
        with open(de_path, "r") as f:
            data = json.load(f)
        return float(data["best_fitness"])
    except Exception:
        return None


def _load_existing_ga(cb_label):
    """从 carbon_comparison.json 读取GA结果，返回 lcc 或 None"""
    ga_path = os.path.join(EXISTING_LOG_DIR, "phase3_carbon",
                           "carbon_comparison.json")
    if not os.path.exists(ga_path):
        return None
    try:
        try:
            with open(ga_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (UnicodeDecodeError, json.JSONDecodeError):
            with open(ga_path, "r", encoding="gbk") as f:
                data = json.load(f)
        cn_map = {"cb_none": "无碳预算",
                  "cb_800": "CB=800", "cb_500": "CB=500", "cb_300": "CB=300"}
        key = cn_map.get(cb_label, cb_label)
        if key in data:
            return float(data[key].get("lcc", data[key].get("LCC", None)))
        return None
    except Exception:
        return None


def _json_safe(obj):
    """递归转换 numpy 类型为 Python 原生类型"""
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    return obj


def _save_checkpoint(cb_results, tax_cb300, tax_cb_none):
    """保存断点"""
    ckpt = _json_safe({
        "cb_scan": cb_results,
        "carbon_tax_scan_cb300": tax_cb300,
        "carbon_tax_scan_cb_none": tax_cb_none,
        "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    })
    with open(CKPT_PATH, "w") as f:
        json.dump(ckpt, f, indent=2, ensure_ascii=False)


def _load_checkpoint():
    """读取断点，返回 (cb_results, tax_cb300, tax_cb_none)"""
    if not os.path.exists(CKPT_PATH):
        return None, None, None
    with open(CKPT_PATH, "r") as f:
        ckpt = json.load(f)
    return ckpt.get("cb_scan", []), ckpt.get("carbon_tax_scan_cb300", []), ckpt.get("carbon_tax_scan_cb_none", [])


# ============================================================
# CB 扫描
# ============================================================

def run_cb_scan(pv_data, load_data, weights, n_td, quick=False):
    pop = 5 if quick else POP_SIZE
    gen = 3 if quick else GENERATIONS
    bounds_list = _make_bounds_list(include_grid=True)

    # 尝试从断点恢复
    existing_results, _, _ = _load_checkpoint()
    done_cb = {r["cb"] for r in (existing_results or [])} if existing_results else set()
    cb_results = existing_results or []

    existing_cb_set = {None, 800, 500, 300}  # 有GA/DE历史对比数据的CB点

    for cb in CB_SCAN_VALUES:
        cb_label = cb_to_label(cb)

        if cb in done_cb:
            print(f"[跳过] CB={cb_label} (已有结果)")
            continue

        print(f"\n{'='*60}")
        print(f"[CB扫描] CB={cb_label}  ({cb if cb else '无约束'} kgCO2/day)")
        print(f"{'='*60}")
        t0 = time.time()

        entry = {"cb": cb, "cb_label": cb_label}

        # 全部重新跑 PSO（确保每代 best_genes 完整保存）
        def make_eval(_cb):
            def f(genes):
                return evaluate_individual(genes, pv_data, load_data, weights, n_td, _cb)
            return f

        eval_fn = make_eval(cb)
        result = run_pso(eval_fn, correct_genes_11, bounds_list, 11,
                         pop_size=pop, generations=gen, verbose=True)
        best_genes = result["best_genes"]
        bd = _compute_full_breakdown(best_genes, pv_data, load_data,
                                     weights, n_td, cb)

        entry.update({
            "source": "computed",
            "algorithm": "pso",
            "pop_size": pop, "generations": gen,
            "best_genes": best_genes.tolist(),
            "best_fitness": float(result["best_fitness"]),
            "convergence": result["convergence"],
            "elapsed_minutes": (time.time() - t0) / 60,
        })
        entry.update(bd)
        # 附加已有 GA/DE（如果此CB恰好是已有4点之一）
        if cb in existing_cb_set:
            entry["ga_lcc"] = _load_existing_ga(cb_label)
            entry["de_lcc"] = _load_existing_de(cb_label)
        cb_results.append(entry)
        _save_checkpoint(cb_results, None, None)

        elapsed = (time.time() - t0) / 60
        feasible_str = "" if bd["feasible"] else " [不可行!]"
        bind_str = " [绑定]" if bd.get("carbon_binding") else ""
        print(f"  完成: LCC={bd['lcc']/1e4:.2f}万, "
              f"LER={bd['ler']*100:.2f}%, "
              f"年碳排={bd['annual_carbon']/1000:.1f}吨{bind_str}, "
              f"耗时={elapsed:.1f}min{feasible_str}")

    return cb_results


# ============================================================
# 碳税扫描
# ============================================================

def run_carbon_tax_scan(pv_data, load_data, weights, n_td, cb_target,
                        label, quick=False):
    """扫描碳税值，返回结果列表"""
    import phase3_carbon_solver as p3

    pop = 5 if quick else POP_SIZE
    gen = 3 if quick else GENERATIONS
    bounds_list = _make_bounds_list(include_grid=True)
    results = []

    for tax in CARBON_TAX_VALUES:
        print(f"\n{'='*60}")
        print(f"[碳税扫描] CB={cb_target}, 碳税={tax} 元/kgCO2")
        print(f"{'='*60}")
        t0 = time.time()

        def make_tax_eval(_cb, _tax):
            def f(genes):
                old = p3.CARBON_TAX
                p3.CARBON_TAX = _tax
                try:
                    return evaluate_individual(genes, pv_data, load_data,
                                               weights, n_td, _cb)
                finally:
                    p3.CARBON_TAX = old
            return f

        eval_fn = make_tax_eval(cb_target, tax)
        result = run_pso(eval_fn, correct_genes_11, bounds_list, 11,
                         pop_size=pop, generations=gen, verbose=True)
        best_genes = result["best_genes"]
        cb = cb_target  # 可以是 None
        bd = _compute_full_breakdown(best_genes, pv_data, load_data,
                                     weights, n_td, cb,
                                     carbon_tax_override=tax)

        entry = {
            "carbon_tax": tax,
            "cb": cb_target,
            "source": "computed",
            "algorithm": "pso",
            "pop_size": pop, "generations": gen,
            "best_genes": best_genes.tolist(),
            "best_fitness": float(result["best_fitness"]),
            "convergence": result["convergence"],
            "elapsed_minutes": (time.time() - t0) / 60,
        }
        entry.update(bd)
        results.append(entry)

        elapsed = (time.time() - t0) / 60
        print(f"  完成: LCC={bd['lcc']/1e4:.2f}万, "
              f"年碳排={bd['annual_carbon']/1000:.1f}吨, "
              f"耗时={elapsed:.1f}min")

    return results


# ============================================================
# 主入口
# ============================================================

def main():
    import argparse
    parser = argparse.ArgumentParser(description="CB + 碳税敏感性扫描")
    parser.add_argument("--cb-only", action="store_true")
    parser.add_argument("--tax-only", action="store_true")
    parser.add_argument("--quick", action="store_true",
                        help="快速测试: pop=5, gen=3")
    args = parser.parse_args()

    do_cb = not args.tax_only
    do_tax = not args.cb_only

    print("=" * 60)
    print("CB + 碳税敏感性扫描")
    print(f"模式: {'快速测试' if args.quick else '正式运行'}"
          f" (pop={5 if args.quick else POP_SIZE},"
          f" gen={3 if args.quick else GENERATIONS})")
    print(f"CB扫描点: {CB_SCAN_VALUES}")
    print(f"碳税范围: {CARBON_TAX_VALUES} 元/kgCO2")
    print("=" * 60)

    # 加载数据
    print("\n加载典型日数据...")
    pv_data, load_data, weights, n_td = load_typical_days(DATA_DIR)
    print(f"  典型日数: {n_td}, 权重: {weights}")

    # 尝试断点恢复
    cb_results, tax_cb300, tax_cb_none = _load_checkpoint()
    if cb_results:
        print(f"\n[断点恢复] 已有 {len(cb_results)} 个CB结果")
    if tax_cb300:
        print(f"[断点恢复] 已有 {len(tax_cb300)} 个碳税(CB=300)结果")
    if tax_cb_none:
        print(f"[断点恢复] 已有 {len(tax_cb_none)} 个碳税(CB=None)结果")

    # ── CB 扫描 ──
    if do_cb:
        cb_results = run_cb_scan(pv_data, load_data, weights, n_td,
                                 quick=args.quick)

    # ── 碳税扫描 ──
    if do_tax:
        tax_cb300 = run_carbon_tax_scan(pv_data, load_data, weights, n_td,
                                        cb_target=300, label="cb_300",
                                        quick=args.quick)
        _save_checkpoint(cb_results or [], tax_cb300, tax_cb_none or [])

        tax_cb_none = run_carbon_tax_scan(pv_data, load_data, weights, n_td,
                                          cb_target=None, label="cb_none",
                                          quick=args.quick)

    # ── 汇总已有 GA/DE 对比数据 ──
    print("\n汇总已有对比数据...")
    existing_ga = {}
    existing_de = {}
    for cb in [None, 800, 500, 300]:
        label = cb_to_label(cb)
        existing_ga[label] = {"lcc": _load_existing_ga(label)}
        existing_de[label] = {"lcc": _load_existing_de(label)}

    # ── 最终保存 ──
    output = {
        "metadata": {
            "created": time.strftime("%Y-%m-%d %H:%M:%S"),
            "script": "cb_carbon_tax_scan.py",
            "algorithm": "PSO",
            "pop_size": POP_SIZE,
            "generations": GENERATIONS,
            "n_typical_days": int(n_td),
            "co2_factor": CO2_FACTOR,
            "default_carbon_tax": CARBON_TAX,
        },
        "cb_scan": cb_results or [],
        "carbon_tax_scan_cb300": tax_cb300 or [],
        "carbon_tax_scan_cb_none": tax_cb_none or [],
        "existing_ga_results": existing_ga,
        "existing_de_results": existing_de,
    }

    with open(OUTPUT_PATH, "w") as f:
        json.dump(_json_safe(output), f, indent=2, ensure_ascii=False)
    print(f"\n{'='*60}")
    print(f"结果已保存: {OUTPUT_PATH}")
    print(f"CB点数: {len(cb_results)}, 碳税(CB=300): {len(tax_cb300 or [])},"
          f" 碳税(CB=None): {len(tax_cb_none or [])}")
    print(f"{'='*60}")

    # 清理断点
    if os.path.exists(CKPT_PATH):
        os.remove(CKPT_PATH)
        print("断点文件已清理")


if __name__ == "__main__":
    main()
