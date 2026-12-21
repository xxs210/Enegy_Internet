"""
CB灵敏度分析出图脚本
根据 cb_sensitivity_results.json 生成全套论文级图表

用法: python fig_cb_sensitivity.py
输出: ../figures/
"""

import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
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
DATA_PATH = os.path.join(SRC_DIR, "..", "04_运行日志", "cb_sensitivity_results.json")
OUT_DIR = os.path.join(SRC_DIR, "..", "figures")
os.makedirs(OUT_DIR, exist_ok=True)

# ── 配色 ──
C = {
    "lcc": "#2471A3", "carbon": "#E74C3C", "lfp_e": "#3A7CA5",
    "pgrid": "#D67B2D", "natural": "#95A5A6", "ref45": "#B0B0B0",
    "binding": "#FADBD8", "nonbinding": "#D5F5E3",
    "mac": "#8E44AD", "buy": "#C44E52", "sell": "#5A9E6F",
    "inv": "#2471A3", "om": "#D67B2D", "rep": "#5A9E6F",
    "res": "#C44E52", "run": "#937860",
}
ESS_NAMES = ["LFP", "VRB", "H2", "SC", "FW"]
ESS_COLORS = {"LFP": "#3A7CA5", "VRB": "#E67E22", "H2": "#8E44AD",
              "SC": "#C44E52", "FW": "#5A9E6F"}
ESS_LABELS_CN = {"LFP": "LFP", "VRB": "VRB", "H2": "H2", "SC": "SC", "FW": "FW"}

NATURAL_EMISSIONS = 132.9  # tons/year (from CB=None)

def save_fig(fig, name):
    path = os.path.join(OUT_DIR, name)
    fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="white", edgecolor="none")
    print(f"  Saved: {name}")

def load_data():
    with open(DATA_PATH, "r") as f:
        return json.load(f)

def _sorted_pts(data):
    """返回按CB值排序的点列表，None放最后。分离None和数值CB。"""
    pts = data["cb_scan"]
    with_cb = sorted([r for r in pts if r["cb"] is not None], key=lambda r: r["cb"])
    no_cb = [r for r in pts if r["cb"] is None]
    # CB值的实际顺序: 100,120,150,200,250,300,350,400,450,500,800
    return with_cb, no_cb

def _x_axis(pts_with_cb):
    """返回实际碳预算年吨值作为x轴"""
    return [r["cb_annual_tons"] for r in pts_with_cb], [str(int(r["cb"])) for r in pts_with_cb]

# ============================================================
# Fig A: CB vs LCC
# ============================================================
def figA_cb_vs_lcc(data):
    with_cb, no_cb = _sorted_pts(data)
    xs, labels = _x_axis(with_cb)
    lcc_vals = [r["lcc"] / 1e4 for r in with_cb]
    binding = [r.get("carbon_binding", False) for r in with_cb]
    # None
    lcc_none = no_cb[0]["lcc"] / 1e4 if no_cb else None

    fig, ax = plt.subplots(figsize=(7, 4.5))

    # 绑定阈值 = 系统自然排放
    ax.axvline(NATURAL_EMISSIONS, color=C["natural"], linestyle="--", linewidth=1.2,
               label=f"Unconstrained emissions: ~{NATURAL_EMISSIONS:.0f} t/y")

    # 不绑定/绑定区域
    ax.axvspan(NATURAL_EMISSIONS, max(xs)+30, alpha=0.04, color=C["nonbinding"])
    ax.axvspan(min(xs)-20, NATURAL_EMISSIONS, alpha=0.06, color=C["binding"])

    # 散点+连线（仅含CB的）
    pt_colors = ["#E74C3C" if b else C["lcc"] for b in binding]
    ax.plot(xs, lcc_vals, "-", color=C["lcc"], linewidth=1.2, alpha=0.6, zorder=3)
    ax.scatter(xs, lcc_vals, c=pt_colors, s=45, zorder=5, edgecolors="white", linewidth=0.5)

    # Unconstrained: 水平虚线 + 特殊标记
    if lcc_none:
        ax.axhline(lcc_none, color=C["natural"], linestyle=":", linewidth=1.2, alpha=0.7)
        ax.scatter([xs[-1] + 50], [lcc_none], marker="D", s=60, c=C["natural"],
                   zorder=6, edgecolors="white", linewidth=0.5)
        ax.annotate(f"Unconstrained\nLCC={lcc_none:.1f}",
                    (xs[-1] + 50, lcc_none),
                    textcoords="offset points", xytext=(12, 0),
                    fontsize=7, color=C["natural"],
                    arrowprops=dict(arrowstyle="->", color=C["natural"], lw=0.8))

    ax.set_xlabel("Carbon Budget (tons CO2 / year)")
    ax.set_ylabel("LCC (10k yuan)")
    ax.set_title("Impact of Carbon Budget on Life-Cycle Cost", fontsize=10, fontweight="bold")
    ax.legend(fontsize=7, loc="upper left")
    ax.set_xlim(min(xs) - 20, max(xs) + 80)
    fig.tight_layout()
    save_fig(fig, "figA_cb_vs_lcc.png")


# ============================================================
# Fig B: CB vs Actual Carbon Emissions
# ============================================================
def figB_cb_vs_emissions(data):
    with_cb, no_cb = _sorted_pts(data)
    xs, labels = _x_axis(with_cb)
    actual = [r["annual_carbon"] / 1000 for r in with_cb]
    natural = no_cb[0]["annual_carbon"] / 1000 if no_cb else NATURAL_EMISSIONS

    fig, ax = plt.subplots(figsize=(7, 4.5))
    max_val = max(max(xs), natural) * 1.15

    ax.plot([0, max_val], [0, max_val], "--", color=C["ref45"], linewidth=1,
            label="y=x (constraint = actual)")
    ax.axhline(natural, color=C["natural"], linestyle=":", linewidth=1.2,
               label=f"Unconstrained emissions: {natural:.0f} t/y")

    # 实际数据点
    ax.plot(xs, actual, "-", color=C["carbon"], linewidth=1.2, alpha=0.6, zorder=3)
    ax.scatter(xs, actual, c=C["carbon"], s=45, zorder=5, edgecolors="white", linewidth=0.5)

    # 不绑定/绑定 着色
    for i in range(len(xs)):
        if actual[i] < xs[i] * 1.02:
            ax.scatter(xs[i], actual[i], c="#E74C3C", s=55, zorder=6,
                       edgecolors="white", linewidth=0.5)

    ax.set_xlabel("Carbon Budget Constraint (tons CO2 / year)")
    ax.set_ylabel("Actual Carbon Emissions (tons CO2 / year)")
    ax.set_title("Carbon Budget vs Actual Emissions", fontsize=10, fontweight="bold")
    ax.legend(fontsize=7)
    ax.set_xlim(0, max_val)
    ax.set_ylim(0, max_val)
    fig.tight_layout()
    save_fig(fig, "figB_cb_vs_emissions.png")


# ============================================================
# Fig C: CB vs LFP + P_grid
# ============================================================
def figC_cb_vs_config(data):
    with_cb, no_cb = _sorted_pts(data)
    xs, labels = _x_axis(with_cb)
    e_lfp = [r["e_cap"]["LFP"] for r in with_cb]
    p_grid = [r["p_grid"] for r in with_cb]

    fig, ax1 = plt.subplots(figsize=(7, 4.5))
    ax1.bar(xs, e_lfp, width=12, color=C["lfp_e"], alpha=0.6, label="E_LFP (kWh)")
    ax1.set_xlabel("Carbon Budget (tons CO2 / year)")
    ax1.set_ylabel("LFP Capacity (kWh)", color=C["lfp_e"])
    ax1.tick_params(axis="y", labelcolor=C["lfp_e"])
    ax1.axvline(NATURAL_EMISSIONS, color=C["natural"], linestyle="--", linewidth=1.2)

    ax2 = ax1.twinx()
    ax2.plot(xs, p_grid, "D-", color=C["pgrid"], linewidth=1.5, markersize=5,
             label="P_grid (kW)")
    ax2.set_ylabel("Grid Power (kW)", color=C["pgrid"])
    ax2.tick_params(axis="y", labelcolor=C["pgrid"])

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, fontsize=7, loc="upper left")

    ax1.set_title("Carbon Budget vs Storage & Grid Configuration", fontsize=10, fontweight="bold")
    ax1.set_xlim(min(xs) - 20, max(xs) + 20)
    fig.tight_layout()
    save_fig(fig, "figC_cb_vs_config.png")


# ============================================================
# Fig D: Cost Breakdown
# ============================================================
def figD_cost_breakdown(data):
    with_cb, no_cb = _sorted_pts(data)
    xs_raw, xlabels = _x_axis(with_cb)

    # 添加 None
    labels = xlabels + ["None"]
    inv = np.array([r["inv"] / 1e4 for r in with_cb] + [no_cb[0]["inv"] / 1e4])
    om  = np.array([r["om"]  / 1e4 for r in with_cb] + [no_cb[0]["om"]  / 1e4])
    rep = np.array([r["rep"] / 1e4 for r in with_cb] + [no_cb[0]["rep"] / 1e4])
    res = np.array([r["res"] / 1e4 for r in with_cb] + [no_cb[0]["res"] / 1e4])
    run = np.array([r["run"] / 1e4 for r in with_cb] + [no_cb[0]["run"] / 1e4])

    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(labels))
    w = 0.6

    ax.bar(x, inv, w, color=C["inv"], label="Investment")
    ax.bar(x, om, w, bottom=inv, color=C["om"], label="O&M")
    ax.bar(x, rep, w, bottom=inv + om, color=C["rep"], label="Replacement")
    ax.bar(x, res, w, bottom=inv + om + rep, color=C["res"], label="Residual recovery")
    ax.bar(x, run, w, bottom=inv + om + rep + res, color=C["run"], label="Operation")

    lcc_tot = inv + om + rep + res + run
    ax.scatter(x, lcc_tot, marker="_", s=200, color="black", zorder=5, linewidth=2)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=45, ha="right")
    ax.set_ylabel("LCC Components (10k yuan)")
    ax.set_xlabel("Carbon Budget (kgCO2/day)")
    ax.set_title("Cost Structure Under Different Carbon Budgets", fontsize=10, fontweight="bold")
    ax.legend(fontsize=7, ncol=5, loc="upper left")
    fig.tight_layout()
    save_fig(fig, "figD_cost_breakdown.png")


# ============================================================
# Fig E: Grid Energy Buy/Sell
# ============================================================
def figE_grid_energy(data):
    with_cb, no_cb = _sorted_pts(data)
    xs, labels = _x_axis(with_cb)
    buy = np.array([r["annual_buy"] / 1000 for r in with_cb])
    sell = np.array([r["annual_sell"] / 1000 for r in with_cb])
    buy_none = no_cb[0]["annual_buy"] / 1000 if no_cb else 0
    sell_none = no_cb[0]["annual_sell"] / 1000 if no_cb else 0

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.2))

    ax1.fill_between(xs, 0, buy, alpha=0.4, color=C["buy"])
    ax1.plot(xs, buy, "o-", color=C["buy"], linewidth=1.2, markersize=4)
    ax1.axhline(buy_none, color=C["natural"], linestyle=":", linewidth=1.2,
                label=f"Unconstrained: {buy_none:.0f} MWh")
    ax1.axvline(NATURAL_EMISSIONS, color=C["natural"], linestyle="--", linewidth=1.2)
    ax1.set_xlabel("Carbon Budget (tons CO2/year)")
    ax1.set_ylabel("Annual Purchase (MWh)")
    ax1.set_title("Grid Electricity Purchase")
    ax1.legend(fontsize=6)

    ax2.fill_between(xs, 0, sell, alpha=0.4, color=C["sell"])
    ax2.plot(xs, sell, "o-", color=C["sell"], linewidth=1.2, markersize=4)
    ax2.axhline(sell_none, color=C["natural"], linestyle=":", linewidth=1.2,
                label=f"Unconstrained: {sell_none:.0f} MWh")
    ax2.axvline(NATURAL_EMISSIONS, color=C["natural"], linestyle="--", linewidth=1.2)
    ax2.set_xlabel("Carbon Budget (tons CO2/year)")
    ax2.set_ylabel("Annual Sale (MWh)")
    ax2.set_title("Grid Electricity Sale")
    ax2.legend(fontsize=6)

    fig.suptitle("Grid Interaction Under Carbon Constraints", fontsize=10, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "figE_grid_energy.png")


# ============================================================
# Fig F: Marginal Abatement Cost
# ============================================================
def figF_mac_curve(data):
    with_cb, no_cb = _sorted_pts(data)
    carbon = np.array([r["annual_carbon"] / 1000 for r in with_cb])
    lcc = np.array([r["lcc"] / 1e4 for r in with_cb])

    # 按碳排降序（宽松→严格），计算MAC
    idx = np.argsort(carbon)[::-1]
    mac_vals, mac_labels = [], []
    prev_c, prev_l = None, None
    for i in idx:
        if prev_c is not None:
            dc = prev_c - carbon[i]
            if dc > 0.01:
                mac = (lcc[i] - prev_l) / dc
                if mac >= 0:
                    mac_vals.append(mac)
                    mac_labels.append(f"CB={int(with_cb[i]['cb'])}")
        prev_c, prev_l = carbon[i], lcc[i]

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(np.arange(len(mac_vals)), mac_vals, color=C["mac"], alpha=0.8, width=0.55)
    ax.set_xticks(np.arange(len(mac_vals)))
    ax.set_xticklabels(mac_labels, rotation=45, ha="right")
    ax.set_xlabel("Carbon Budget Level")
    ax.set_ylabel("Marginal Abatement Cost (10k yuan / ton CO2)")
    ax.set_title("Marginal Carbon Abatement Cost Curve", fontsize=10, fontweight="bold")
    ax.axhline(0.005, color=C["natural"], linestyle="--", linewidth=1.2,
               label="China carbon market price: ~50 yuan/ton")
    ax.legend(fontsize=7)
    fig.tight_layout()
    save_fig(fig, "figF_mac_curve.png")


# ============================================================
# Fig G: Convergence — all storage types' capacity evolution
# ============================================================
def figG_convergence_storage(data):
    with_cb, no_cb = _sorted_pts(data)
    # 选6个代表性CB：100, 200, 300, 450, 800, None
    selected_cbs = [100, 200, 300, 450, 800]
    selected = [r for r in with_cb if r["cb"] in selected_cbs]
    selected.sort(key=lambda r: r["cb"])
    if no_cb:
        selected.append(no_cb[0])

    fig, axes = plt.subplots(2, 3, figsize=(13, 8.5))
    for idx, r in enumerate(selected):
        ax = axes[idx // 3][idx % 3]
        cb_str = "Unconstrained" if r["cb"] is None else f"CB={int(r['cb'])} kg/d"

        gens = [c["gen"] for c in r["convergence"]]
        for i, ess in enumerate(ESS_NAMES):
            e_vals = [c["best_genes"][i] for c in r["convergence"]]
            ax.plot(gens, e_vals, "-", color=ESS_COLORS[ess], linewidth=1.3, alpha=0.85, label=ess)

        ax.set_title(f"{cb_str}\nLCC={r['lcc']/1e4:.0f} wan", fontsize=8)
        ax.set_xlabel("Generation")
        ax.set_ylabel("Capacity (kWh)")
        ax.legend(fontsize=6, ncol=5, loc="upper right")

    fig.suptitle("Storage Capacity Evolution During PSO Optimization", fontsize=11, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "figG_convergence_storage.png")


# ============================================================
# Fig H: Gen0 diversity vs Gen29 — 全部12点
# ============================================================
def figH_gen0_vs_final(data):
    with_cb, no_cb = _sorted_pts(data)
    all_pts = with_cb + no_cb
    labels = [("None" if r["cb"] is None else str(int(r["cb"]))) for r in all_pts]
    n = len(labels)
    gen0 = np.zeros((n, 5))
    final = np.zeros((n, 5))

    for i, r in enumerate(all_pts):
        for j in range(5):
            gen0[i, j] = r["convergence"][0]["best_genes"][j]
            final[i, j] = r["convergence"][-1]["best_genes"][j]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    x = np.arange(n)
    w = 0.14

    for j, ess in enumerate(ESS_NAMES):
        ax1.bar(x + j * w, gen0[:, j], w, color=ESS_COLORS[ess], alpha=0.85, label=ess)
    ax1.set_xticks(x + w * 2)
    ax1.set_xticklabels(labels, rotation=45, ha="right")
    ax1.set_ylabel("Storage Capacity (kWh)")
    ax1.set_title("Generation 0 — Population Initialization")
    ax1.legend(fontsize=7, ncol=5)

    for j, ess in enumerate(ESS_NAMES):
        ax2.bar(x + j * w, final[:, j], w, color=ESS_COLORS[ess], alpha=0.85, label=ess)
    ax2.set_xticks(x + w * 2)
    ax2.set_xticklabels(labels, rotation=45, ha="right")
    ax2.set_ylabel("Storage Capacity (kWh)")
    ax2.set_title("Generation 29 — Converged Solution")

    fig.suptitle("Multi-Storage Diversity: Initial vs Final Population", fontsize=11, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "figH_gen0_vs_final.png")


# ============================================================
# Fig I: P_grid convergence
# ============================================================
def figI_pgrid_convergence(data):
    with_cb, no_cb = _sorted_pts(data)
    selected_cbs = [100, 200, 300, 450, 800]
    selected = [r for r in with_cb if r["cb"] in selected_cbs]
    selected.sort(key=lambda r: r["cb"])
    if no_cb: selected.append(no_cb[0])

    fig, axes = plt.subplots(2, 3, figsize=(13, 8.5))
    for idx, r in enumerate(selected):
        ax = axes[idx // 3][idx % 3]
        cb_str = "Unconstrained" if r["cb"] is None else f"CB={int(r['cb'])} kg/d"

        gens = [c["gen"] for c in r["convergence"]]
        pg = [c["best_genes"][10] for c in r["convergence"]]
        plfp = [c["best_genes"][5] for c in r["convergence"]]

        ax.plot(gens, pg, "-", color=C["pgrid"], linewidth=1.5, label="P_grid")
        ax.plot(gens, plfp, "-", color=C["lfp_e"], linewidth=1.5, label="P_LFP")
        ax.set_title(f"{cb_str}", fontsize=9)
        ax.set_xlabel("Generation")
        ax.set_ylabel("Power (kW)")
        ax.legend(fontsize=7)

    fig.suptitle("Grid Power & LFP Power Convergence Trajectories", fontsize=11, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "figI_pgrid_convergence.png")


# ============================================================
# Fig J: 四合一综合大图
# ============================================================
def figJ_overview(data):
    with_cb, no_cb = _sorted_pts(data)
    xs, labels = _x_axis(with_cb)
    lcc = [r["lcc"] / 1e4 for r in with_cb]
    lcc_none = no_cb[0]["lcc"] / 1e4
    carbon = [r["annual_carbon"] / 1000 for r in with_cb]
    carbon_none = no_cb[0]["annual_carbon"] / 1000
    lfp_e = [r["e_cap"]["LFP"] for r in with_cb]
    p_grid = [r["p_grid"] for r in with_cb]
    buy = [r["annual_buy"] / 1000 for r in with_cb]
    sell = [r["annual_sell"] / 1000 for r in with_cb]

    fig, axes = plt.subplots(2, 2, figsize=(11, 8))

    # (a) CB vs LCC
    ax = axes[0, 0]
    ax.plot(xs, lcc, "o-", color=C["lcc"], linewidth=1.5, markersize=5)
    ax.axvline(NATURAL_EMISSIONS, color=C["natural"], linestyle="--", linewidth=1.2,
               label=f"Unconstrained emissions: {NATURAL_EMISSIONS:.0f} t/y")
    ax.axhline(lcc_none, color=C["natural"], linestyle=":", linewidth=1.2,
               label=f"Unconstrained LCC: {lcc_none:.0f} wan")
    ax.set_xlabel("Carbon Budget (tons CO2/y)")
    ax.set_ylabel("LCC (10k yuan)")
    ax.set_title("(a) LCC vs Carbon Budget")
    ax.legend(fontsize=6)

    # (b) CB vs Carbon Emissions
    ax = axes[0, 1]
    ax.plot(xs, carbon, "o-", color=C["carbon"], linewidth=1.5, markersize=5)
    ax.plot([0, max(xs)+30], [0, max(xs)+30], "--", color=C["ref45"], linewidth=1)
    ax.axhline(carbon_none, color=C["natural"], linestyle=":", linewidth=1.2,
               label=f"Unconstrained: {carbon_none:.0f} t/y")
    ax.set_xlabel("Carbon Budget (tons CO2/y)")
    ax.set_ylabel("Actual Emissions (tons CO2/y)")
    ax.set_title("(b) Carbon Emissions vs Budget")
    ax.legend(fontsize=6)

    # (c) CB vs LFP + P_grid
    ax = axes[1, 0]
    ax.bar(xs, lfp_e, width=10, color=C["lfp_e"], alpha=0.5, label="E_LFP")
    ax2_c = ax.twinx()
    ax2_c.plot(xs, p_grid, "D-", color=C["pgrid"], linewidth=1.5, markersize=5, label="P_grid")
    ax.axvline(NATURAL_EMISSIONS, color=C["natural"], linestyle="--", linewidth=1.2)
    ax.set_xlabel("Carbon Budget (tons CO2/y)")
    ax.set_ylabel("LFP Capacity (kWh)", color=C["lfp_e"])
    ax2_c.set_ylabel("P_grid (kW)", color=C["pgrid"])
    ax.set_title("(c) Configuration Evolution")
    lines1, lab1 = ax.get_legend_handles_labels()
    lines2, lab2 = ax2_c.get_legend_handles_labels()
    ax.legend(lines1 + lines2, lab1 + lab2, fontsize=6)

    # (d) CB vs Grid Energy
    ax = axes[1, 1]
    ax.plot(xs, buy, "o-", color=C["buy"], linewidth=1.5, markersize=5, label="Purchase")
    ax.plot(xs, sell, "s-", color=C["sell"], linewidth=1.5, markersize=5, label="Sale")
    ax.axvline(NATURAL_EMISSIONS, color=C["natural"], linestyle="--", linewidth=1.2)
    ax.set_xlabel("Carbon Budget (tons CO2/y)")
    ax.set_ylabel("Annual Grid Energy (MWh)")
    ax.set_title("(d) Grid Energy Exchange")
    ax.legend(fontsize=7)

    fig.suptitle("Comprehensive Carbon Budget Sensitivity Analysis", fontsize=12, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, "figJ_overview.png")


# ============================================================
if __name__ == "__main__":
    print("=" * 60)
    print("CB Sensitivity Figure Generator")
    print("=" * 60)
    data = load_data()
    print(f"CB scan points: {len(data['cb_scan'])}")

    for name, fn in [
        ("figA_cb_vs_lcc", figA_cb_vs_lcc),
        ("figB_cb_vs_emissions", figB_cb_vs_emissions),
        ("figC_cb_vs_config", figC_cb_vs_config),
        ("figD_cost_breakdown", figD_cost_breakdown),
        ("figE_grid_energy", figE_grid_energy),
        ("figF_mac_curve", figF_mac_curve),
        ("figG_convergence_storage", figG_convergence_storage),
        ("figH_gen0_vs_final", figH_gen0_vs_final),
        ("figI_pgrid_convergence", figI_pgrid_convergence),
        ("figJ_overview", figJ_overview),
    ]:
        fn(data)

    print(f"\nAll figures saved to: {OUT_DIR}")
    for f in sorted(os.listdir(OUT_DIR)):
        sz = os.path.getsize(os.path.join(OUT_DIR, f)) / 1024
        print(f"  {f} ({sz:.0f} KB)")
    print(f"Total: {len(os.listdir(OUT_DIR))} figures")
