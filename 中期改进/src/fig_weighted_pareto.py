"""
加权和PSO Pareto前沿出图
用法: python fig_weighted_pareto.py
输出: ../figures/
"""

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import json, os, warnings
warnings.filterwarnings("ignore")

try:
    mpl.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
except Exception:
    pass
mpl.rcParams.update({
    "font.size": 8, "axes.unicode_minus": False,
    "axes.spines.right": False, "axes.spines.top": False,
    "axes.linewidth": 0.8, "legend.frameon": False,
    "legend.fontsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.labelsize": 9, "axes.titlesize": 10,
    "figure.dpi": 150, "savefig.dpi": 300, "savefig.bbox": "tight",
})

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_WP = os.path.join(SRC_DIR, "..", "04_运行日志", "weighted_pareto_results.json")
DATA_CB = os.path.join(SRC_DIR, "..", "04_运行日志", "cb_sensitivity_results.json")
OUT_DIR = os.path.join(SRC_DIR, "..", "figures")
os.makedirs(OUT_DIR, exist_ok=True)

C = {"lcc": "#2471A3", "carbon": "#E74C3C", "ler": "#3A7CA5",
     "lfp": "#3A7CA5", "pgrid": "#D67B2D", "natural": "#95A5A6",
     "pareto": "#E74C3C", "cb_scan": "#2471A3",
     "inv": "#2471A3", "om": "#D67B2D", "rep": "#5A9E6F",
     "res": "#C44E52", "run": "#937860"}

def save_fig(fig, name):
    fig.savefig(os.path.join(OUT_DIR, name), dpi=300, bbox_inches="tight",
                facecolor="white", edgecolor="none")
    print(f"  Saved: {name}")

def load_wp():
    with open(DATA_WP, "r") as f: return json.load(f)

def load_cb():
    if not os.path.exists(DATA_CB): return None
    with open(DATA_CB, "r") as f: return json.load(f)

# ============================================================
# Fig W1: Pareto Front — LCC vs Carbon (主图)
# ============================================================
def figW1_pareto_main(data, cb_data=None):
    pf = sorted(data["pareto_front"], key=lambda s: s["objectives"]["lcc"])
    all_s = data["all_solutions"]

    lcc_pf = [s["objectives"]["lcc"]/1e4 for s in pf]
    co2_pf = [s["objectives"]["annual_carbon"]/1000 for s in pf]

    fig, ax = plt.subplots(figsize=(7.5, 5))

    # Pareto前沿
    ax.plot(lcc_pf, co2_pf, "o-", color=C["pareto"], linewidth=2, markersize=8,
            label=f"Pareto Front ({len(pf)} solutions)", zorder=5)
    ax.fill_between(lcc_pf, co2_pf, alpha=0.08, color=C["pareto"])

    # 被支配解
    pareto_keys = {(round(s["objectives"]["lcc"]/1e4,1),
                    round(s["objectives"]["annual_carbon"]/1000,1))
                   for s in pf}
    dominated = [s for s in all_s
                 if (round(s["objectives"]["lcc"]/1e4,1),
                     round(s["objectives"]["annual_carbon"]/1000,1)) not in pareto_keys]
    if dominated:
        lcc_dom = [s["objectives"]["lcc"]/1e4 for s in dominated]
        co2_dom = [s["objectives"]["annual_carbon"]/1000 for s in dominated]
        ax.scatter(lcc_dom, co2_dom, c="#95A5A6", s=20, alpha=0.3,
                   label=f"Dominated ({len(dominated)} solutions)")

    # 叠加CB扫描点
    if cb_data:
        cb_pts = [r for r in cb_data["cb_scan"] if r["cb"] is not None]
        cb_pts.sort(key=lambda r: r["cb"])
        lcc_cb = [r["lcc"]/1e4 for r in cb_pts]
        co2_cb = [r["annual_carbon"]/1000 for r in cb_pts]
        ax.scatter(lcc_cb, co2_cb, marker="D", c=C["cb_scan"], s=35, zorder=6,
                   edgecolors="white", linewidth=0.5, label=f"CB Scan ({len(cb_pts)} points)")

    # 标注
    for i, s in enumerate(pf):
        w = s["weights"]
        ax.annotate(f"({w['w_lcc']:.1f},{w['w_co2']:.1f},{w['w_ler']:.1f})",
                    (lcc_pf[i], co2_pf[i]), textcoords="offset points",
                    xytext=(5, -12), fontsize=5.5, color="#666", alpha=0.7)

    ax.set_xlabel("LCC (10k yuan)")
    ax.set_ylabel("Annual Carbon Emissions (tons CO2/year)")
    ax.set_title("Pareto Front: LCC vs Carbon Emissions\nWeighted-Sum + PSO", fontweight="bold")
    ax.legend(fontsize=7, loc="upper right")
    ax.set_xlim(min(lcc_pf)*0.95, max(lcc_pf)*1.05)
    fig.tight_layout()
    save_fig(fig, "figW1_pareto_lcc_carbon.png")


# ============================================================
# Fig W2: E_LFP & P_grid along Pareto Front
# ============================================================
def figW2_config_along_pareto(data):
    pf = sorted(data["pareto_front"], key=lambda s: s["objectives"]["lcc"])
    n = len(pf)
    x = np.arange(n)
    e_lfp = [s["e_cap"]["LFP"] for s in pf]
    p_lfp = [s["p_cap"]["LFP"] for s in pf]
    p_grid = [s["p_grid"] for s in pf]
    lcc = [s["objectives"]["lcc"]/1e4 for s in pf]
    co2 = [s["objectives"]["annual_carbon"]/1000 for s in pf]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5))

    # E_LFP bars
    ax1.bar(x, e_lfp, color=C["lfp"], alpha=0.6, width=0.5, label="E_LFP (kWh)")
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{l:.0f}万\n{c:.0f}t" for l, c in zip(lcc, co2)], fontsize=6)
    ax1.set_xlabel("(LCC, CO2)")
    ax1.set_ylabel("LFP Capacity (kWh)", color=C["lfp"])
    ax1.set_title("Storage Capacity Along Pareto Front")
    ax2_p = ax1.twinx()
    ax2_p.plot(x, p_grid, "D-", color=C["pgrid"], linewidth=1.5, markersize=6, label="P_grid")
    ax2_p.set_ylabel("P_grid (kW)", color=C["pgrid"])
    lines1, lab1 = ax1.get_legend_handles_labels()
    lines2, lab2 = ax2_p.get_legend_handles_labels()
    ax1.legend(lines1+lines2, lab1+lab2, fontsize=7)

    # 硬件成本堆叠 (INV+OM+REP)，LCC总额用粗横线
    inv = np.array([s["cost_breakdown"]["inv"]/1e4 for s in pf])
    om  = np.array([s["cost_breakdown"]["om"]/1e4 for s in pf])
    rep = np.array([s["cost_breakdown"]["rep"]/1e4 for s in pf])
    res = np.array([s["cost_breakdown"]["res"]/1e4 for s in pf])
    run = np.array([s["cost_breakdown"]["run"]/1e4 for s in pf])
    lcc_t = inv + om + rep + res + run
    hardware_top = inv + om + rep  # 硬件总成本（不含运行和残值）

    w = 0.55
    ax2.bar(x, inv, w, color=C["inv"], label="INV (equipment)")
    ax2.bar(x, om, w, bottom=inv, color=C["om"], label="O&M")
    ax2.bar(x, rep, w, bottom=inv+om, color=C["rep"], label="Replacement")

    # LCC总额 = 横跨整个图的粗横线
    ax2.scatter(x, lcc_t, marker="_", s=300, color="black", zorder=5, linewidth=3,
                label=f"LCC total ({min(lcc_t):.0f}~{max(lcc_t):.0f}万)")
    ax2.axhline(min(lcc_t), color="black", linewidth=0.5, alpha=0.2, linestyle=":")
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"{l:.0f}万" for l in lcc], fontsize=6)
    ax2.set_xlabel("LCC")
    ax2.set_ylabel("Cost Components (10k yuan)")
    ax2.set_title("Cost Structure Along Pareto Front")
    ax2.legend(fontsize=6, ncol=5)

    fig.suptitle("Configuration & Cost Evolution on Pareto Front", fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "figW2_config_pareto.png")


# ============================================================
# Fig W3: All 21 solutions — Weight map
# ============================================================
def figW3_weight_map(data):
    all_s = data["all_solutions"]
    pf_keys = {(round(s["objectives"]["lcc"]/1e4,1),
                round(s["objectives"]["annual_carbon"]/1000,1))
               for s in data["pareto_front"]}

    fig, ax = plt.subplots(figsize=(7, 6))

    # 三角形坐标
    for s in all_s:
        w = s["weights"]
        x = w["w_co2"]
        y = w["w_ler"]
        is_pf = (round(s["objectives"]["lcc"]/1e4,1),
                 round(s["objectives"]["annual_carbon"]/1000,1)) in pf_keys
        if is_pf:
            ax.scatter(x, y, c=C["pareto"], s=120, zorder=5, edgecolors="white", linewidth=1)
            ax.annotate(f"LCC={s['objectives']['lcc']/1e4:.0f}w\nCO2={s['objectives']['annual_carbon']/1000:.0f}t",
                        (x, y), fontsize=5, ha="center", va="bottom",
                        xytext=(0, 8), textcoords="offset points")
        else:
            ax.scatter(x, y, c="#95A5A6", s=30, alpha=0.4)

    ax.set_xlabel("w_CO2 (Carbon weight)")
    ax.set_ylabel("w_LER (Reliability weight)")
    ax.set_title("Weight Space: Pareto vs Dominated Solutions\n(w_LCC = 1 - w_CO2 - w_LER)", fontweight="bold")
    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(-0.05, 1.05)
    fig.tight_layout()
    save_fig(fig, "figW3_weight_map.png")


# ============================================================
# Fig W4: Convergence — per-weight PSO trajectories
# ============================================================
def figW4_convergence(data):
    all_s = data["all_solutions"]
    pf_keys = {(round(s["objectives"]["lcc"]/1e4,1),
                round(s["objectives"]["annual_carbon"]/1000,1))
               for s in data["pareto_front"]}

    fig, ax = plt.subplots(figsize=(8, 5))
    for s in all_s:
        conv = s["convergence"]
        gens = [c["gen"] for c in conv]
        fits = [c["best_fitness"]/1e4 for c in conv]
        is_pf = (round(s["objectives"]["lcc"]/1e4,1),
                 round(s["objectives"]["annual_carbon"]/1000,1)) in pf_keys
        ax.plot(gens, fits, "-", color=C["pareto"] if is_pf else "#D0D0D0",
                linewidth=1.5 if is_pf else 0.5, alpha=0.9 if is_pf else 0.3)

    ax.set_xlabel("Generation")
    ax.set_ylabel("Weighted Fitness (normalized)")
    ax.set_title("PSO Convergence: All 21 Weight Combinations", fontweight="bold")
    # 添加标注
    ax.plot([], [], "-", color=C["pareto"], linewidth=2, label="Pareto solutions")
    ax.plot([], [], "-", color="#D0D0D0", linewidth=1, label="Dominated")
    ax.legend(fontsize=7)
    fig.tight_layout()
    save_fig(fig, "figW4_convergence.png")


# ============================================================
# Fig W5: Overlay — CB Scan vs Weighted Pareto
# ============================================================
def figW5_overlay_with_cb(data, cb_data):
    pf = sorted(data["pareto_front"], key=lambda s: s["objectives"]["lcc"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

    # 左: LCC vs CO2 叠加
    # Pareto
    lcc_pf = [s["objectives"]["lcc"]/1e4 for s in pf]
    co2_pf = [s["objectives"]["annual_carbon"]/1000 for s in pf]
    ax1.plot(lcc_pf, co2_pf, "o-", color=C["pareto"], linewidth=2, markersize=8,
             label="Weighted-Sum Pareto")
    ax1.fill_between(lcc_pf, co2_pf, alpha=0.06, color=C["pareto"])

    # CB scan
    if cb_data:
        cb_pts = sorted([r for r in cb_data["cb_scan"] if r["cb"] is not None],
                        key=lambda r: r["cb"])
        lcc_cb = [r["lcc"]/1e4 for r in cb_pts]
        co2_cb = [r["annual_carbon"]/1000 for r in cb_pts]
        ax1.scatter(lcc_cb, co2_cb, marker="D", c=C["cb_scan"], s=45, zorder=6,
                    edgecolors="white", linewidth=0.5, label="CB Scan (hard constraint)")

    ax1.set_xlabel("LCC (10k yuan)")
    ax1.set_ylabel("Carbon (tons/y)")
    ax1.set_title("Pareto Front Comparison")
    ax1.legend(fontsize=7)

    # 右: E_LFP vs CO2
    e_lfp_pf = [s["e_cap"]["LFP"] for s in pf]
    ax2.plot(co2_pf, e_lfp_pf, "o-", color=C["pareto"], linewidth=2, markersize=8,
             label="Weighted-Sum Pareto")
    if cb_data:
        e_lfp_cb = [r["e_cap"]["LFP"] for r in cb_pts]
        ax2.scatter(co2_cb, e_lfp_cb, marker="D", c=C["cb_scan"], s=45, zorder=6,
                    edgecolors="white", linewidth=0.5, label="CB Scan")

    ax2.set_xlabel("Carbon Emissions (tons/y)")
    ax2.set_ylabel("LFP Capacity (kWh)")
    ax2.set_title("Storage Sizing vs Emissions")
    ax2.legend(fontsize=7)

    fig.suptitle("Method Comparison: CB Scan vs Weighted-Sum PSO", fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "figW5_comparison.png")


# ============================================================
# Main
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("Weighted Pareto Figure Generator")
    print("=" * 60)

    data = load_wp()
    cb_data = load_cb()
    print(f"Weighted solutions: {len(data['all_solutions'])}")
    print(f"Pareto front: {len(data['pareto_front'])}")
    if cb_data:
        print(f"CB scan: {len(cb_data['cb_scan'])} points")

    figW1_pareto_main(data, cb_data)
    figW2_config_along_pareto(data)
    figW3_weight_map(data)
    figW4_convergence(data)
    figW5_overlay_with_cb(data, cb_data)

    print(f"\nAll figures saved to: {OUT_DIR}")
    for f in sorted(os.listdir(OUT_DIR)):
        if f.startswith("figW"):
            sz = os.path.getsize(os.path.join(OUT_DIR, f))/1024
            print(f"  {f} ({sz:.0f} KB)")
