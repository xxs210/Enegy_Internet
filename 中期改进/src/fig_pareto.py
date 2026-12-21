"""
NSGA-II Pareto前沿出图脚本
根据 nsga2_pareto_results.json 生成图表

用法: python fig_pareto.py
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
    "axes.labelsize": 8, "axes.titlesize": 9,
    "figure.dpi": 150, "savefig.dpi": 300, "savefig.bbox": "tight",
})

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(SRC_DIR, "..", "04_运行日志", "nsga2_pareto_results.json")
OUT_DIR = os.path.join(SRC_DIR, "..", "figures")
os.makedirs(OUT_DIR, exist_ok=True)

ESS_NAMES = ["LFP", "VRB", "H2", "SC", "FW"]
ESS_COLORS = {"LFP": "#3A7CA5", "VRB": "#E67E22", "H2": "#8E44AD",
              "SC": "#C44E52", "FW": "#5A9E6F"}

def save_fig(fig, name):
    fig.savefig(os.path.join(OUT_DIR, name), dpi=300, bbox_inches="tight",
                facecolor="white", edgecolor="none")
    print(f"  Saved: {name}")

def load_nsga2():
    with open(DATA_PATH, "r") as f:
        return json.load(f)


# ============================================================
# Fig P1: 3D Pareto Front (scatter)
# ============================================================
def figP1_pareto_3d(data):
    fp = data["final_pareto_front"]
    lcc = [s["objectives"]["lcc"] / 1e4 for s in fp]
    carbon = [s["objectives"]["annual_carbon"] / 1000 for s in fp]
    ler = [s["objectives"]["ler"] * 100 for s in fp]

    fig = plt.figure(figsize=(8, 6))
    ax = fig.add_subplot(111, projection="3d")

    sc = ax.scatter(lcc, carbon, ler, c=carbon, cmap="RdYlGn_r", s=40,
                    edgecolors="white", linewidth=0.5, alpha=0.9)

    ax.set_xlabel("LCC (10k yuan)")
    ax.set_ylabel("Carbon (tons/y)")
    ax.set_zlabel("LER (%)")
    ax.set_title("NSGA-II 3D Pareto Front\nmin {LCC, Carbon, LER}", fontsize=10, fontweight="bold")
    ax.view_init(elev=25, azim=-45)
    fig.colorbar(sc, ax=ax, shrink=0.5, label="Carbon (tons/y)")
    fig.tight_layout()
    save_fig(fig, "figP1_pareto_3d.png")


# ============================================================
# Fig P2: LCC vs Carbon (2D projection)
# ============================================================
def figP2_pareto_2d_lcc_carbon(data):
    fp = data["final_pareto_front"]
    lcc = [s["objectives"]["lcc"] / 1e4 for s in fp]
    carbon = [s["objectives"]["annual_carbon"] / 1000 for s in fp]

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.scatter(lcc, carbon, c="#E74C3C", s=50, zorder=5, edgecolors="white", linewidth=0.5)
    ax.plot(lcc, carbon, "--", color="#E74C3C", linewidth=0.8, alpha=0.4)
    ax.set_xlabel("LCC (10k yuan)")
    ax.set_ylabel("Annual Carbon Emissions (tons/y)")
    ax.set_title("Pareto Front: LCC vs Carbon Emissions", fontsize=10, fontweight="bold")
    ax.invert_xaxis()   # 低LCC在左
    fig.tight_layout()
    save_fig(fig, "figP2_pareto_lcc_carbon.png")


# ============================================================
# Fig P3: LCC vs LER (2D projection)
# ============================================================
def figP3_pareto_2d_lcc_ler(data):
    fp = data["final_pareto_front"]
    lcc = [s["objectives"]["lcc"] / 1e4 for s in fp]
    ler = [s["objectives"]["ler"] * 100 for s in fp]

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.scatter(lcc, ler, c="#3A7CA5", s=50, zorder=5, edgecolors="white", linewidth=0.5)
    ax.set_xlabel("LCC (10k yuan)")
    ax.set_ylabel("LER (%)")
    ax.set_title("Pareto Front: LCC vs LER", fontsize=10, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "figP3_pareto_lcc_ler.png")


# ============================================================
# Fig P4: Storage configuration along Pareto front
# ============================================================
def figP4_storage_along_pareto(data):
    fp = sorted(data["final_pareto_front"], key=lambda s: s["objectives"]["lcc"])
    n = len(fp)
    e_data = np.zeros((n, 5))

    for i, s in enumerate(fp):
        for j in range(5):
            e_data[i, j] = s["e_cap"][ESS_NAMES[j]]

    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(n)
    bottom = np.zeros(n)
    for j in range(5):
        ax.bar(x, e_data[:, j], bottom=bottom, color=ESS_COLORS[ESS_NAMES[j]],
               alpha=0.85, label=ESS_NAMES[j], width=0.8)
        bottom += e_data[:, j]

    ax.set_xlabel("Pareto Solution Index (sorted by LCC)")
    ax.set_ylabel("Storage Capacity (kWh)")
    ax.set_title("Storage Mix Along Pareto Front", fontsize=10, fontweight="bold")
    ax.legend(fontsize=7, ncol=5, loc="upper left")
    fig.tight_layout()
    save_fig(fig, "figP4_storage_along_pareto.png")


# ============================================================
# Fig P5: Convergence — non-dominated count
# ============================================================
def figP5_convergence(data):
    gens = [g["gen"] for g in data["per_generation"]]
    n_nd = [g["n_nondominated"] for g in data["per_generation"]]
    elapsed = [g["elapsed_seconds"] / 60 for g in data["per_generation"]]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 3.5))

    ax1.plot(gens, n_nd, "o-", color="#5A9E6F", linewidth=1.5, markersize=3)
    ax1.set_xlabel("Generation")
    ax1.set_ylabel("Non-dominated count")
    ax1.set_title("Pareto Front Size Evolution")

    ax2.plot(elapsed, n_nd, "o-", color="#D67B2D", linewidth=1.5, markersize=3)
    ax2.set_xlabel("Elapsed (min)")
    ax2.set_ylabel("Non-dominated count")
    ax2.set_title("Pareto Front Size vs Time")

    fig.suptitle("NSGA-II Convergence", fontsize=10, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "figP5_convergence.png")


# ============================================================
# Fig P6: Gen0 vs Gen50 population evolution
# ============================================================
def figP6_population_evolution(data):
    g0 = data["per_generation"][0]
    gf = data["per_generation"][-1]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.5))

    for ax, gdata, title in [(ax1, g0, "Gen 0"), (ax2, gf, f"Gen {gf['gen']}")]:
        pop = gdata["population"]
        lcc = [p["objectives"]["lcc"] / 1e4 for p in pop]
        carbon = [p["objectives"]["annual_carbon"] / 1000 for p in pop]

        # Non-dominated
        pareto_idx = set(gdata["pareto_indices"])
        non_nd_x = [lcc[i] for i in range(len(lcc)) if i not in pareto_idx]
        non_nd_y = [carbon[i] for i in range(len(carbon)) if i not in pareto_idx]
        nd_x = [lcc[i] for i in pareto_idx]
        nd_y = [carbon[i] for i in pareto_idx]

        ax.scatter(non_nd_x, non_nd_y, c="#95A5A6", s=20, alpha=0.4, label="Dominated")
        ax.scatter(nd_x, nd_y, c="#E74C3C", s=45, zorder=5, edgecolors="white",
                   linewidth=0.5, label=f"Non-dominated ({len(pareto_idx)})")
        ax.set_xlabel("LCC (10k yuan)")
        ax.set_ylabel("Carbon (tons/y)")
        ax.set_title(title)
        ax.legend(fontsize=7)

    fig.suptitle("Population Evolution: Gen 0 vs Final", fontsize=10, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "figP6_population_evolution.png")


# ============================================================
# Fig P7: Cost Breakdown along Pareto front
# ============================================================
def figP7_cost_breakdown(data):
    fp = sorted(data["final_pareto_front"], key=lambda s: s["objectives"]["lcc"])
    n = len(fp)
    inv = np.array([s["cost_breakdown"]["inv"] / 1e4 for s in fp])
    om  = np.array([s["cost_breakdown"]["om"] / 1e4 for s in fp])
    rep = np.array([s["cost_breakdown"]["rep"] / 1e4 for s in fp])
    res = np.array([s["cost_breakdown"]["res"] / 1e4 for s in fp])
    run = np.array([s["cost_breakdown"]["run"] / 1e4 for s in fp])

    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(n)
    w = 0.65
    ax.bar(x, inv, w, color="#2471A3", label="Investment")
    ax.bar(x, om, w, bottom=inv, color="#D67B2D", label="O&M")
    ax.bar(x, rep, w, bottom=inv+om, color="#5A9E6F", label="Replacement")
    ax.bar(x, res, w, bottom=inv+om+rep, color="#C44E52", label="Residual")
    ax.bar(x, run, w, bottom=inv+om+rep+res, color="#937860", label="Operation")
    lcc_tot = inv + om + rep + res + run
    ax.scatter(x, lcc_tot, marker="_", s=200, color="black", zorder=5, linewidth=2)

    ax.set_xticks(x[::5])
    ax.set_xticklabels([str(i) for i in range(0, n, 5)])
    ax.set_xlabel("Pareto Solution Index")
    ax.set_ylabel("LCC Components (10k yuan)")
    ax.set_title("Cost Structure Along Pareto Front", fontsize=10, fontweight="bold")
    ax.legend(fontsize=7, ncol=5, loc="upper right")
    fig.tight_layout()
    save_fig(fig, "figP7_cost_breakdown.png")


# ============================================================
# Main
# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("NSGA-II Pareto Figure Generator")
    print("=" * 60)
    data = load_nsga2()
    meta = data["metadata"]
    print(f"Algorithm: {meta['algorithm']}, pop={meta['pop_size']}, gen={meta['generations']}")
    print(f"Pareto solutions: {len(data['final_pareto_front'])}")
    print(f"Gen records: {len(data['per_generation'])}")

    for name, fn in [
        ("figP1_pareto_3d", figP1_pareto_3d),
        ("figP2_pareto_lcc_carbon", figP2_pareto_2d_lcc_carbon),
        ("figP3_pareto_lcc_ler", figP3_pareto_2d_lcc_ler),
        ("figP4_storage_along_pareto", figP4_storage_along_pareto),
        ("figP5_convergence", figP5_convergence),
        ("figP6_population_evolution", figP6_population_evolution),
        ("figP7_cost_breakdown", figP7_cost_breakdown),
    ]:
        fn(data)

    print(f"\nAll figures saved to: {OUT_DIR}")
    for f in sorted(os.listdir(OUT_DIR)):
        if f.startswith("figP"):
            sz = os.path.getsize(os.path.join(OUT_DIR, f)) / 1024
            print(f"  {f} ({sz:.0f} KB)")
