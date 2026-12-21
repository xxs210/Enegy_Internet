"""
调度演化图：展示PSO收敛过程中调度策略的变化
从 weighted_pareto_results.json 读取收敛基因，重新跑LP出调度图

用法: python fig_dispatch_evolution.py
输出: ../figures/
"""

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import json, os, sys, warnings
warnings.filterwarnings("ignore")

try:
    mpl.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
except:
    pass
mpl.rcParams.update({
    "font.size": 7, "axes.unicode_minus": False,
    "axes.spines.right": False, "axes.spines.top": False,
    "axes.linewidth": 0.6, "legend.frameon": False,
    "legend.fontsize": 6, "figure.dpi": 150, "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
MID_DIR = os.path.dirname(SRC_DIR)
PROJ_ROOT = os.path.dirname(MID_DIR)
sys.path.insert(0, os.path.join(PROJ_ROOT, "实验重新设计", "src"))

from phase3_carbon_solver import (
    ESS_TYPES, PARAMS, DT, N_T, TOU_PRICE, SELL_PRICE, CO2_FACTOR,
    build_and_solve_inner_lp, load_typical_days,
)
OUT_DIR = os.path.join(MID_DIR, "figures")
DATA_PATH = os.path.join(MID_DIR, "04_运行日志", "weighted_pareto_results.json")
DATA_DIR = os.path.join(PROJ_ROOT, "实验结果_v3", "06_数据")

# 配色
CPV = "#F4B436"; CLOAD = "#D64545"; CCHARGE = "#3A7CA5"
CDISCHARGE = "#5A9E6F"; CBUY = "#7B6AAD"; CSELL = "#E8913A"
CSOC = "#2C3E50"; CTOU_PEAK = "#FFD6D6"; CTOU_CRIT = "#FFB3B3"

HOURS = np.arange(96) * 0.25

def save_fig(fig, name):
    fig.savefig(os.path.join(OUT_DIR, name), dpi=300, bbox_inches="tight",
                facecolor="white", edgecolor="none")
    print(f"  Saved: {name}")


def run_lp_for_genes(genes, pv, load):
    """用给定基因跑LP，返回调度数据"""
    e_cap = {ess: max(0, genes[i]) for i, ess in enumerate(ESS_TYPES)}
    p_cap = {ess: max(0, genes[5+i]) for i, ess in enumerate(ESS_TYPES)}
    p_grid = max(0, genes[10])
    return build_and_solve_inner_lp(e_cap, p_cap, p_grid, pv, load, carbon_budget=None)


# ============================================================
# Fig D1: 单典型日调度演化 — Gen0 vs Gen8 vs Gen15
# ============================================================
def figD1_evolution_one_day(data, pv_data, load_data, td=2):
    """选一个典型日，展示调度从Gen0到最终的变化"""
    sol = data["pareto_front"][0]  # 最低LCC解
    conv = sol["convergence"]
    n_gens = len(conv)
    gen_picks = [0, n_gens//2, n_gens-1]  # 首、中、末

    pv = pv_data[td]
    load = load_data[td]

    fig, axes = plt.subplots(3, 1, figsize=(12, 9), sharex=True)

    for row, gen_idx in enumerate(gen_picks):
        ax = axes[row]
        genes = np.array(conv[gen_idx]["best_genes"])
        r = run_lp_for_genes(genes, pv, load)

        lcc_est = conv[gen_idx]["best_fitness"]
        soc = r["schedule"]["LFP"]["SOC"] if "LFP" in r["schedule"] else np.zeros(N_T)
        e_cap = max(genes[0], 1)

        # 功率流
        ax.fill_between(HOURS, 0, pv, alpha=0.35, color=CPV, label="PV")
        ax.fill_between(HOURS, 0, -load, alpha=0.3, color=CLOAD, label="Load")
        ax.step(HOURS, r["P_buy"], "-", color=CBUY, linewidth=1.2, label="Grid Buy", where="mid")
        ax.step(HOURS, -r["P_sell"], "-", color=CSELL, linewidth=1.2, label="Grid Sell", where="mid")
        ax.step(HOURS, r["schedule"]["LFP"]["P_discharge"], "-", color=CDISCHARGE, linewidth=1, label="LFP Discharge", where="mid")
        ax.step(HOURS, -r["schedule"]["LFP"]["P_charge"], "-", color=CCHARGE, linewidth=1, label="LFP Charge", where="mid")

        ax.axhline(0, color="black", linewidth=0.5)
        ax.set_ylabel("Power (kW)")
        ax.set_title(f"Gen {conv[gen_idx]['gen']}  |  LCC(fitness)={lcc_est/1e4:.1f}万  |  "
                     f"E_LFP={genes[0]:.0f}kWh  P_grid={genes[10]:.0f}kW")
        if row == 0:
            ax.legend(fontsize=6, ncol=7, loc="upper right")

        # SOC on twin axis
        ax2 = ax.twinx()
        ax2.plot(HOURS, soc/e_cap*100, "-", color=CSOC, linewidth=1.5, alpha=0.7)
        ax2.set_ylabel("SOC (%)", color=CSOC)
        ax2.set_ylim(0, 105)
        ax2.tick_params(axis="y", labelcolor=CSOC)

        # TOU背景
        for t in range(N_T):
            h = t * 0.25
            if 10 <= (h%24) < 15:
                ax.axvspan(h, h+0.25, alpha=0.12, color=CTOU_PEAK, linewidth=0)
            elif 18 <= (h%24) < 21:
                ax.axvspan(h, h+0.25, alpha=0.15, color=CTOU_CRIT, linewidth=0)

    ax.set_xlabel("Hour")
    fig.suptitle(f"Dispatch Evolution — Typical Day {td} (weight={0.44:.2f})\n"
                 "Gen 0 → Gen 8 → Gen 15: PSO learns optimal scheduling",
                 fontweight="bold", fontsize=10)
    fig.tight_layout()
    save_fig(fig, "figD1_dispatch_evolution.png")


# ============================================================
# Fig D2: 所有典型日 Gen15 vs Gen0 对比
# ============================================================
def figD2_gen0_vs_final_all_days(data, pv_data, load_data, weights_td, n_td):
    """三个典型日，Gen0 vs Gen15 并排"""
    sol = data["pareto_front"][0]
    conv = sol["convergence"]
    genes0 = np.array(conv[0]["best_genes"])
    genes15 = np.array(conv[-1]["best_genes"])

    fig, axes = plt.subplots(3, 2, figsize=(14, 10), sharex=True)

    for td in range(n_td):
        pv, load = pv_data[td], load_data[td]
        w = weights_td[td]

        for col, (genes, label) in enumerate([(genes0, "Gen 0"), (genes15, f"Gen {conv[-1]['gen']}")]):
            ax = axes[td][col]
            r = run_lp_for_genes(genes, pv, load)
            e_cap = max(genes[0], 1)

            ax.fill_between(HOURS, 0, pv, alpha=0.35, color=CPV)
            ax.fill_between(HOURS, 0, -load, alpha=0.3, color=CLOAD)
            ax.step(HOURS, r["P_buy"], "-", color=CBUY, linewidth=1, where="mid")
            ax.step(HOURS, -r["P_sell"], "-", color=CSELL, linewidth=1, where="mid")
            ax.axhline(0, color="black", linewidth=0.5)

            ax2 = ax.twinx()
            soc = r["schedule"]["LFP"]["SOC"] if "LFP" in r["schedule"] else np.zeros(N_T)
            ax2.plot(HOURS, soc/e_cap*100, "-", color=CSOC, linewidth=1.5, alpha=0.7)
            ax2.set_ylim(0, 105)

            E_str = f"E_LFP={genes[0]:.0f}" if td == 0 else ""
            ax.set_title(f"TD{td} (w={w:.2f}) — {label}  {E_str}", fontsize=8)
            ax.set_ylabel("Power" if col == 0 else "")
            if col == 1:
                ax2.set_ylabel("SOC %", color=CSOC)

            for t in range(N_T):
                h = t * 0.25
                if 10 <= (h%24) < 15: ax.axvspan(h, h+0.25, alpha=0.08, color=CTOU_PEAK, linewidth=0)
                elif 18 <= (h%24) < 21: ax.axvspan(h, h+0.25, alpha=0.10, color=CTOU_CRIT, linewidth=0)

    for ax in axes[-1]: ax.set_xlabel("Hour")
    fig.suptitle("Dispatch Strategy: Gen 0 (Random) vs Final (Optimized)\n"
                 "3 Typical Days × 2 Generations", fontweight="bold", fontsize=11)
    fig.tight_layout()
    save_fig(fig, "figD2_gen0_vs_final.png")


# ============================================================
# Fig D3: 收敛过程关键指标 — LFP容量/功率/P_grid/购电量变化
# ============================================================
def figD3_convergence_metrics(data, pv_data, load_data, weights_td, n_td):
    """对每个Pareto解的前3个，画出LFP容量、功率、P_grid、日购电量的收敛"""
    pf = sorted(data["pareto_front"], key=lambda s: s["objectives"]["lcc"])
    selected = pf[:3]  # 最低LCC的3个

    fig, axes = plt.subplots(3, 3, figsize=(14, 10))
    metric_names = ["E_LFP (kWh)", "P_LFP (kW)", "P_grid (kW)"]
    gene_indices = [0, 5, 10]

    for col, (name, gi) in enumerate(zip(metric_names, gene_indices)):
        for row, s in enumerate(selected):
            ax = axes[row][col]
            conv = s["convergence"]
            gens = [c["gen"] for c in conv]
            vals = [c["best_genes"][gi] for c in conv]
            ax.plot(gens, vals, "o-", color=("#3A7CA5" if gi==0 else "#D67B2D" if gi==10 else "#5A9E6F"),
                    linewidth=1.3, markersize=3)
            lcc = s["objectives"]["lcc"]/1e4
            co2 = s["objectives"]["annual_carbon"]/1000
            w = s["weights"]
            ax.set_title(f"LCC={lcc:.0f}万 CO2={co2:.0f}t w=({w['w_lcc']},{w['w_co2']},{w['w_ler']})", fontsize=7)
            ax.set_ylabel(name)
            if row == 2:
                ax.set_xlabel("Generation")

    fig.suptitle("Key Decision Variables During PSO Convergence\n(Top 3 Pareto Solutions)",
                 fontweight="bold", fontsize=10)
    fig.tight_layout()
    save_fig(fig, "figD3_convergence_metrics.png")


# ============================================================
# Fig D4: 极值对比 — 最低LCC vs 零碳排放 调度
# ============================================================
def figD4_extreme_comparison(data, pv_data, load_data, td=2):
    """Pareto两端：最省钱 vs 零碳，调度策略有何不同"""
    pf = sorted(data["pareto_front"], key=lambda s: s["objectives"]["lcc"])
    cheap = pf[0]
    zero_carbon = pf[-1]

    pv, load = pv_data[td], load_data[td]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)

    for ax, s, label in [(ax1, cheap, "Min LCC"),
                          (ax2, zero_carbon, "Zero Carbon")]:
        genes = np.array(s["best_genes"])
        r = run_lp_for_genes(genes, pv, load)
        e_cap = max(genes[0], 1)

        ax.fill_between(HOURS, 0, pv, alpha=0.3, color=CPV)
        ax.fill_between(HOURS, 0, -load, alpha=0.25, color=CLOAD)
        ax.step(HOURS, r["P_buy"], "-", color=CBUY, linewidth=1.2, where="mid", label="Buy")
        ax.step(HOURS, -r["P_sell"], "-", color=CSELL, linewidth=1.2, where="mid", label="Sell")
        ax.step(HOURS, r["schedule"]["LFP"]["P_discharge"], "-", color=CDISCHARGE, linewidth=1, where="mid", label="Discharge")
        ax.step(HOURS, -r["schedule"]["LFP"]["P_charge"], "-", color=CCHARGE, linewidth=1, where="mid", label="Charge")
        ax.axhline(0, color="black", linewidth=0.5)

        ax2_soc = ax.twinx()
        soc = r["schedule"]["LFP"]["SOC"] if "LFP" in r["schedule"] else np.zeros(N_T)
        ax2_soc.plot(HOURS, soc/e_cap*100, "-", color=CSOC, linewidth=2, alpha=0.8)
        ax2_soc.set_ylabel("SOC (%)", color=CSOC)
        ax2_soc.set_ylim(0, 105)

        for t in range(N_T):
            h = t * 0.25
            if 10 <= (h%24) < 15: ax.axvspan(h, h+0.25, alpha=0.1, color=CTOU_PEAK, linewidth=0)
            elif 18 <= (h%24) < 21: ax.axvspan(h, h+0.25, alpha=0.12, color=CTOU_CRIT, linewidth=0)

        annual_buy = sum(r["P_buy"]) * DT / 1000
        annual_sell = sum(r["P_sell"]) * DT / 1000
        ax.set_title(f"{label}: E_LFP={genes[0]:.0f}kWh P_grid={genes[10]:.0f}kW  "
                     f"LCC={s['objectives']['lcc']/1e4:.0f}万 "
                     f"CO2={s['objectives']['annual_carbon']/1000:.0f}t/y  "
                     f"Buy={annual_buy:.0f}kWh Sell={annual_sell:.0f}kWh")
        ax.set_ylabel("Power (kW)")
        if ax == ax1:
            ax.legend(fontsize=6, ncol=5, loc="upper right")

    ax2.set_xlabel("Hour")
    fig.suptitle(f"Extreme Pareto Solutions: Dispatch Comparison (TD{td})",
                 fontweight="bold", fontsize=10)
    fig.tight_layout()
    save_fig(fig, "figD4_extreme_dispatch.png")


# ============================================================
# Main
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Dispatch Evolution Figure Generator")
    print("=" * 60)

    with open(DATA_PATH, "r") as f:
        data = json.load(f)
    pv_data, load_data, weights_td, n_td = load_typical_days(DATA_DIR)

    print(f"Typical days: {n_td}, weights: {weights_td}")
    print(f"Pareto solutions: {len(data['pareto_front'])}")

    figD1_evolution_one_day(data, pv_data, load_data)
    figD2_gen0_vs_final_all_days(data, pv_data, load_data, weights_td, n_td)
    figD3_convergence_metrics(data, pv_data, load_data, weights_td, n_td)
    figD4_extreme_comparison(data, pv_data, load_data)

    print(f"\nAll figures saved to: {OUT_DIR}")
    for f in sorted(os.listdir(OUT_DIR)):
        if f.startswith("figD"):
            sz = os.path.getsize(os.path.join(OUT_DIR, f))/1024
            print(f"  {f} ({sz:.0f} KB)")
