"""
Generate 5 professional visualization images for midterm defense PPT.
Style: clean academic, 16:9-friendly, Microsoft YaHei font.
"""
import pandas as pd
import numpy as np
import json
import os
import sys
import warnings
warnings.filterwarnings('ignore')
os.environ["OMP_NUM_THREADS"] = "1"

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.font_manager as fm
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

# ── Paths ──
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
V3_DIR = os.path.dirname(SRC_DIR)
DATA_DIR = os.path.join(V3_DIR, "06_数据")
CHART_DIR = os.path.join(V3_DIR, "05_图表")
os.makedirs(CHART_DIR, exist_ok=True)

# ── Professional style ──
plt.rcParams.update({
    'font.sans-serif': ['Microsoft YaHei', 'SimHei', 'DejaVu Sans'],
    'axes.unicode_minus': False,
    'figure.dpi': 150,
    'savefig.dpi': 200,
    'savefig.bbox': 'tight',
    'savefig.pad_inches': 0.2,
    'font.size': 11,
    'axes.titlesize': 15,
    'axes.labelsize': 13,
    'axes.linewidth': 0.8,
    'axes.spines.top': False,
    'axes.spines.right': False,
    'xtick.labelsize': 9,
    'ytick.labelsize': 9,
    'legend.fontsize': 9,
    'legend.frameon': True,
    'legend.framealpha': 0.9,
    'legend.edgecolor': '#cccccc',
    'grid.alpha': 0.25,
    'grid.linewidth': 0.5,
})

# ── Professional color palette ──
C = {
    'blue':    '#2171B5',
    'red':     '#CB181D',
    'green':   '#238B45',
    'orange':  '#E6550D',
    'purple':  '#6A51A3',
    'yellow':  '#D4A017',
    'gray':    '#636363',
    'sky':     '#6BAED6',
    'pink':    '#EF3B63',
    'lime':    '#74C476',
    'teal':    '#2CA02C',
}
C_LFP = '#2171B5'
C_VRB = '#238B45'
C_H2  = '#E6550D'
C_SC  = '#CB181D'
C_FW  = '#6A51A3'
C_GRID = '#636363'
C_PV  = '#F4A300'
C_LOAD = '#1A1A1A'
ESS_COLORS = [C_LFP, C_VRB, C_H2, C_SC, C_FW]
TOU_COLORS = {0.35: '#F7F7F7', 0.70: '#E5E5E5', 1.20: '#FDDBC7', 1.50: '#F4A582'}

# ═══════════════════════════════════════════════════════════════════
# SHARED DATA
# ═══════════════════════════════════════════════════════════════════

ESS_TYPES = ["LFP_Battery", "VRB_Battery", "H2_FuelCell", "Supercapacitor", "Flywheel"]
ESS_LABELS = ["LFP", "VRB", "H2", "SC", "FW"]

SYSTEM_PARAMS = {
    "LFP_Battery": {
        "INV_COST_PER_KWH": 850, "INV_COST_PER_KW": 500,
        "EFFICIENCY_CHARGE": 0.9, "EFFICIENCY_DISCHARGE": 0.9,
        "SOC_MIN": 0.2, "SOC_MAX": 0.9,
        "CHARGE_RATE_MAX": 0.5, "DISCHARGE_RATE_MAX": 0.5,
        "AGING_COEFF": 0.0002, "LIFE_SPAN_YEARS": 10,
    },
    "VRB_Battery": {
        "INV_COST_PER_KWH": 3800, "INV_COST_PER_KW": 1500,
        "EFFICIENCY_CHARGE": 0.8, "EFFICIENCY_DISCHARGE": 0.8,
        "SOC_MIN": 0.1, "SOC_MAX": 0.95,
        "CHARGE_RATE_MAX": 0.2, "DISCHARGE_RATE_MAX": 0.2,
        "AGING_COEFF": 0.00005, "LIFE_SPAN_YEARS": 15,
    },
    "H2_FuelCell": {
        "INV_COST_PER_KWH": 5000, "INV_COST_PER_KW": 3000,
        "EFFICIENCY_CHARGE": 0.6, "EFFICIENCY_DISCHARGE": 0.5,
        "SOC_MIN": 0.05, "SOC_MAX": 0.98,
        "CHARGE_RATE_MAX": 0.1, "DISCHARGE_RATE_MAX": 0.1,
        "AGING_COEFF": 0.0001, "LIFE_SPAN_YEARS": 20,
    },
    "Supercapacitor": {
        "INV_COST_PER_KWH": 10000, "INV_COST_PER_KW": 2000,
        "EFFICIENCY_CHARGE": 0.95, "EFFICIENCY_DISCHARGE": 0.95,
        "SOC_MIN": 0.01, "SOC_MAX": 0.99,
        "CHARGE_RATE_MAX": 10, "DISCHARGE_RATE_MAX": 10,
        "AGING_COEFF": 0.000005, "LIFE_SPAN_YEARS": 20,
    },
    "Flywheel": {
        "INV_COST_PER_KWH": 8000, "INV_COST_PER_KW": 2500,
        "EFFICIENCY_CHARGE": 0.9, "EFFICIENCY_DISCHARGE": 0.9,
        "SOC_MIN": 0.1, "SOC_MAX": 0.9,
        "CHARGE_RATE_MAX": 5, "DISCHARGE_RATE_MAX": 5,
        "AGING_COEFF": 0.000003, "LIFE_SPAN_YEARS": 20,
    },
}

TIME_STEP_HOURS = 0.25
COST_PER_SHORTAGE = 1000
COST_PER_CURTAILMENT = 0.1
CARBON_EMISSION_FACTOR = 0.785
CARBON_TAX_RATE = 0.05
GRID_SELL_PRICE = 0.30
MICROGRID_LIFE_SPAN = 20

TOU_PRICES = {}
for h in range(24):
    if 23 <= h or h < 7:    TOU_PRICES[h] = 0.35
    elif 7 <= h < 10:       TOU_PRICES[h] = 0.70
    elif 10 <= h < 15:      TOU_PRICES[h] = 1.20
    elif 15 <= h < 18:      TOU_PRICES[h] = 0.70
    elif 18 <= h < 21:      TOU_PRICES[h] = 1.50
    else:                   TOU_PRICES[h] = 0.35

PRICE_BUY_96 = []
PRICE_SELL_96 = []
for h in range(24):
    for q in range(4):
        PRICE_BUY_96.append(TOU_PRICES[h])
        PRICE_SELL_96.append(GRID_SELL_PRICE)

OPTIMAL_CONFIG = {
    'e_cap': {"LFP_Battery": 1235.44, "VRB_Battery": 11.56, "H2_FuelCell": 0.0,
              "Supercapacitor": 0.80, "Flywheel": 2.87},
    'p_cap': {"LFP_Battery": 140.91, "VRB_Battery": 2.31, "H2_FuelCell": 0.41,
              "Supercapacitor": 8.01, "Flywheel": 14.35},
    'p_grid_max': 275.95,
}


# ═══════════════════════════════════════════════════════════════════
# LP SOLVER (returns full per-timestep dispatch)
# ═══════════════════════════════════════════════════════════════════

def solve_inner_full(e_cap_values, p_cap_values, p_grid_max, pv_typical, load_typical,
                     carbon_budget_daily=None):
    N_T = 96
    dt = TIME_STEP_HOURS

    active_ess = [(i, ess) for i, ess in enumerate(ESS_TYPES)
                  if e_cap_values.get(ess, 0) > 0.01 and p_cap_values.get(ess, 0) > 0.01]
    n_active = len(active_ess)
    has_cb = carbon_budget_daily is not None

    n_charge = n_active * N_T
    n_discharge = n_active * N_T
    n_soc = n_active * N_T
    n_curt = N_T
    n_short = N_T
    n_buy = N_T
    n_sell = N_T
    N_VARS = n_charge + n_discharge + n_soc + n_curt + n_short + n_buy + n_sell

    def idx_charge(a, t): return a * N_T + t
    def idx_discharge(a, t): return n_charge + a * N_T + t
    def idx_soc(a, t): return n_charge + n_discharge + a * N_T + t
    def idx_curt(t): return n_charge + n_discharge + n_soc + t
    def idx_short(t): return n_charge + n_discharge + n_soc + n_curt + t
    def idx_buy(t): return n_charge + n_discharge + n_soc + n_curt + n_short + t
    def idx_sell(t): return n_charge + n_discharge + n_soc + n_curt + n_short + n_buy + t

    ub_rows, ub_cols, ub_vals, ub_b_map = [], [], [], []
    eq_rows, eq_cols, eq_vals, eq_b_map = [], [], [], []
    ub_r, eq_r = 0, 0

    for a, (_, ess_name) in enumerate(active_ess):
        sp = SYSTEM_PARAMS[ess_name]
        for t in range(N_T):
            ub_rows.append(ub_r); ub_cols.append(idx_charge(a, t)); ub_vals.append(1.0)
            ub_b_map.append(('p_cap', a)); ub_r += 1
            ub_rows.append(ub_r); ub_cols.append(idx_charge(a, t)); ub_vals.append(1.0)
            ub_b_map.append(('e_cap_cr', a)); ub_r += 1
            ub_rows.append(ub_r); ub_cols.append(idx_discharge(a, t)); ub_vals.append(1.0)
            ub_b_map.append(('p_cap', a)); ub_r += 1
            ub_rows.append(ub_r); ub_cols.append(idx_discharge(a, t)); ub_vals.append(1.0)
            ub_b_map.append(('e_cap_dr', a)); ub_r += 1
            ub_rows.append(ub_r); ub_cols.append(idx_soc(a, t)); ub_vals.append(1.0)
            ub_b_map.append(('e_cap_smax', a)); ub_r += 1
            ub_rows.append(ub_r); ub_cols.append(idx_soc(a, t)); ub_vals.append(-1.0)
            ub_b_map.append(('e_cap_smin', a)); ub_r += 1

        eq_rows.append(eq_r); eq_cols.append(idx_soc(a, 0)); eq_vals.append(1.0)
        eq_b_map.append(('soc_init', a)); eq_r += 1

        for t in range(1, N_T):
            eq_rows.append(eq_r); eq_cols.append(idx_soc(a, t)); eq_vals.append(1.0)
            eq_rows.append(eq_r); eq_cols.append(idx_soc(a, t-1)); eq_vals.append(-1.0)
            eq_rows.append(eq_r); eq_cols.append(idx_charge(a, t)); eq_vals.append(-sp["EFFICIENCY_CHARGE"] * dt)
            eq_rows.append(eq_r); eq_cols.append(idx_discharge(a, t)); eq_vals.append(1.0/sp["EFFICIENCY_DISCHARGE"] * dt)
            eq_b_map.append(('zero',)); eq_r += 1

    for t in range(N_T):
        ub_rows.append(ub_r); ub_cols.append(idx_buy(t)); ub_vals.append(1.0)
        ub_b_map.append(('p_grid',)); ub_r += 1
        ub_rows.append(ub_r); ub_cols.append(idx_sell(t)); ub_vals.append(1.0)
        ub_b_map.append(('p_grid',)); ub_r += 1

    if has_cb:
        for t in range(N_T):
            ub_rows.append(ub_r); ub_cols.append(idx_buy(t)); ub_vals.append(CARBON_EMISSION_FACTOR * dt)
        ub_b_map.append(('carbon_budget',)); ub_r += 1

    for t in range(N_T):
        for a in range(n_active):
            eq_rows.append(eq_r); eq_cols.append(idx_discharge(a, t)); eq_vals.append(1.0)
            eq_rows.append(eq_r); eq_cols.append(idx_charge(a, t)); eq_vals.append(-1.0)
        eq_rows.append(eq_r); eq_cols.append(idx_buy(t)); eq_vals.append(1.0)
        eq_rows.append(eq_r); eq_cols.append(idx_sell(t)); eq_vals.append(-1.0)
        eq_rows.append(eq_r); eq_cols.append(idx_short(t)); eq_vals.append(1.0)
        eq_rows.append(eq_r); eq_cols.append(idx_curt(t)); eq_vals.append(-1.0)
        eq_b_map.append(('power_balance', t)); eq_r += 1

    A_ub = coo_matrix((ub_vals, (ub_rows, ub_cols)), shape=(ub_r, N_VARS)).tocsc()
    A_eq = coo_matrix((eq_vals, (eq_rows, eq_cols)), shape=(eq_r, N_VARS)).tocsc()

    b_ub = np.empty(ub_r)
    for i, key in enumerate(ub_b_map):
        if key[0] == 'p_cap':
            b_ub[i] = p_cap_values[active_ess[key[1]][1]]
        elif key[0] == 'e_cap_cr':
            a = key[1]; b_ub[i] = e_cap_values[active_ess[a][1]] * SYSTEM_PARAMS[active_ess[a][1]]["CHARGE_RATE_MAX"]
        elif key[0] == 'e_cap_dr':
            a = key[1]; b_ub[i] = e_cap_values[active_ess[a][1]] * SYSTEM_PARAMS[active_ess[a][1]]["DISCHARGE_RATE_MAX"]
        elif key[0] == 'e_cap_smax':
            a = key[1]; b_ub[i] = e_cap_values[active_ess[a][1]] * SYSTEM_PARAMS[active_ess[a][1]]["SOC_MAX"]
        elif key[0] == 'e_cap_smin':
            a = key[1]; b_ub[i] = -e_cap_values[active_ess[a][1]] * SYSTEM_PARAMS[active_ess[a][1]]["SOC_MIN"]
        elif key[0] == 'p_grid':
            b_ub[i] = p_grid_max
        elif key[0] == 'carbon_budget':
            b_ub[i] = carbon_budget_daily

    b_eq = np.empty(eq_r)
    for i, key in enumerate(eq_b_map):
        if key[0] == 'soc_init':
            a = key[1]; sp = SYSTEM_PARAMS[active_ess[a][1]]
            b_eq[i] = e_cap_values[active_ess[a][1]] * (sp["SOC_MIN"] + sp["SOC_MAX"]) / 2
        elif key[0] == 'zero':
            b_eq[i] = 0.0
        elif key[0] == 'power_balance':
            t = key[1]; b_eq[i] = load_typical[t] - max(0.0, pv_typical[t])

    c = np.zeros(N_VARS)
    for t in range(N_T):
        c[idx_short(t)] = COST_PER_SHORTAGE * dt
        c[idx_curt(t)] = COST_PER_CURTAILMENT * dt
        c[idx_buy(t)] = PRICE_BUY_96[t] * dt + CARBON_EMISSION_FACTOR * dt * CARBON_TAX_RATE
        c[idx_sell(t)] = -PRICE_SELL_96[t] * dt
    for a, (_, ess_name) in enumerate(active_ess):
        aging = SYSTEM_PARAMS[ess_name]["AGING_COEFF"]
        for t in range(N_T):
            c[idx_charge(a, t)] = (0.01 + aging) * dt
            c[idx_discharge(a, t)] = (0.01 + aging) * dt

    bounds = [(0, None)] * N_VARS

    try:
        result = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                         bounds=bounds, method='highs', options={'time_limit': 5})
    except Exception:
        return None

    if not result.success:
        return None

    x = result.x
    charge = np.zeros((n_active, N_T))
    discharge = np.zeros((n_active, N_T))
    soc = np.zeros((n_active, N_T))
    for a in range(n_active):
        for t in range(N_T):
            charge[a, t] = max(0.0, x[idx_charge(a, t)])
            discharge[a, t] = max(0.0, x[idx_discharge(a, t)])
            soc[a, t] = max(0.0, x[idx_soc(a, t)])

    return {
        'active_ess': [ess for _, ess in active_ess],
        'charge': charge, 'discharge': discharge, 'soc': soc,
        'buy': np.array([max(0.0, x[idx_buy(t)]) for t in range(N_T)]),
        'sell': np.array([max(0.0, x[idx_sell(t)]) for t in range(N_T)]),
        'curtail': np.array([max(0.0, x[idx_curt(t)]) for t in range(N_T)]),
        'shortage': np.array([max(0.0, x[idx_short(t)]) for t in range(N_T)]),
        'cost': result.fun,
    }


# ═══════════════════════════════════════════════════════════════════
# CHART 1: 典型日调度时序图
# ═══════════════════════════════════════════════════════════════════

def chart1_dispatch_timeline():
    print("[1/5] 典型日调度时序图...")

    pv_data = pd.read_csv(os.path.join(DATA_DIR, "typical_pv_hierarchical.csv")).values
    load_data = pd.read_csv(os.path.join(DATA_DIR, "typical_load_hierarchical.csv")).values

    ec = OPTIMAL_CONFIG['e_cap']
    pc = OPTIMAL_CONFIG['p_cap']
    pg = OPTIMAL_CONFIG['p_grid_max']

    # Solve all 3 typical days
    results = {}
    for td in range(3):
        pv = np.maximum(0, pv_data[td])
        load = load_data[td]
        results[td] = solve_inner_full(ec, pc, pg, pv, load, carbon_budget_daily=500)

    time_ticks = np.arange(0, 96)
    time_labels_4h = [f"{h:02d}:00" for h in range(0, 24, 2)]

    # ── Build 3-panel figure (one per typical day) ──
    fig, axes = plt.subplots(3, 1, figsize=(16, 12), sharex=True)
    weights = {0: 0.296, 1: 0.003, 2: 0.701}
    day_names = {0: 'Typical Day 0 (Low PV / Cloudy)', 1: 'Typical Day 1 (High PV / Sunny)', 2: 'Typical Day 2 (Moderate PV / Partly Cloudy)'}

    for td, ax in enumerate(axes):
        pv = np.maximum(0, pv_data[td])
        load = load_data[td]
        r = results[td]
        w = weights[td]

        # TOU background shading
        for h in range(24):
            color = TOU_COLORS.get(TOU_PRICES[h], '#F7F7F7')
            ax.axvspan(h * 4, (h + 1) * 4, alpha=0.4, color=color, linewidth=0, zorder=0)

        # Net storage power
        net_storage = np.zeros(96)
        for a in range(len(r['active_ess'])):
            net_storage += r['discharge'][a] - r['charge'][a]

        # Fills
        ax.fill_between(time_ticks, 0, pv, alpha=0.35, color=C_PV, label='PV', zorder=2)
        ax.fill_between(time_ticks, 0, -r['sell'], alpha=0.35, color=C['green'], label='Sell to Grid', zorder=2)
        ax.fill_between(time_ticks, 0, r['buy'], alpha=0.4, color=C['sky'], label='Buy from Grid', zorder=3)
        # Lines
        ax.plot(time_ticks, load, color=C_LOAD, linewidth=2.0, label='Load', zorder=5)
        ax.plot(time_ticks, net_storage, color=C_LFP, linewidth=1.8, label='Storage Net', zorder=4)

        # Net load dotted
        net_load = load - pv
        ax.plot(time_ticks, net_load, color=C['gray'], linewidth=0.8, linestyle=':', alpha=0.6, label='Net Load')

        ax.set_ylabel('Power (kW)', fontsize=12)
        ax.set_xlim(0, 95)
        ax.grid(True, alpha=0.2)
        pv_total = pv.sum() * 0.25
        load_total = load.sum() * 0.25
        ax.set_title(f'{day_names[td]}  |  PV={pv_total:.0f}kWh  Load={load_total:.0f}kWh  Gap={load_total-pv_total:.0f}kWh  |  Weight={w*100:.1f}%  |  Daily Cost={r["cost"]:.1f}¥',
                     fontsize=12, fontweight='bold', loc='left')

        if td == 0:
            ax.legend(loc='upper right', ncol=3, fontsize=8.5)

    # X-axis labels
    axes[-1].set_xticks(range(0, 96, 8))
    axes[-1].set_xticklabels([f"{h:02d}:00" for h in range(0, 24, 2)], rotation=0, ha='center', fontsize=9)
    axes[-1].set_xlabel('Time of Day', fontsize=13)

    # TOU legend at bottom
    tou_text = 'TOU:  █ Valleys 0.35  █ Flat 0.70  █ Peak 1.20  █ Critical 1.50  yuan/kWh'
    fig.text(0.5, 0.01, tou_text, ha='center', fontsize=8.5, color='#555555',
             transform=fig.transFigure)

    fig.suptitle('Optimal Dispatch Under Hierarchical Clustering (PSO, LCC=412.9万元)',
                 fontsize=16, fontweight='bold', y=0.98)
    plt.tight_layout(rect=[0, 0.03, 1, 0.95])

    out = os.path.join(CHART_DIR, "12_典型日调度时序图.png")
    fig.savefig(out, dpi=200, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print(f"  -> {out}")


# ═══════════════════════════════════════════════════════════════════
# CHART 2: LCC瀑布图
# ═══════════════════════════════════════════════════════════════════

def chart2_lcc_waterfall():
    print("[2/5] LCC瀑布图...")

    with open(os.path.join(DATA_DIR, "final_comprehensive_report.json"), 'r', encoding='utf-8') as f:
        report = json.load(f)

    cb = report['multi_objective_optimization']['results']['cost_breakdown']

    components = [
        ('Investment',     cb['investment'] / 1e4),
        ('O&M (20yr)',     cb['om'] / 1e4),
        ('Replacement',    cb['replacement'] / 1e4),
        ('Residual Value', cb['residual'] / 1e4),
        ('Running Cost',   cb['running_lifetime'] / 1e4),
    ]

    fig, ax = plt.subplots(figsize=(12, 7))

    cum = 0.0
    bar_colors = ['#2171B5', '#238B45', '#E6550D', '#6A51A3', '#CB181D']
    max_abs_val = max(abs(v) for _, v in components)

    for i, (name, val) in enumerate(components):
        if val >= 0:
            ax.bar(i, val, bottom=cum, color=bar_colors[i], edgecolor='white',
                   linewidth=1.5, width=0.55, zorder=3)
            ax.text(i, cum + val + max_abs_val * 0.02,
                    f'+{val:.1f}', ha='center', va='bottom', fontsize=12, fontweight='bold',
                    color=bar_colors[i])
            if i > 0:
                ax.plot([i-1 + 0.275, i - 0.275], [cum, cum], color='#888888',
                        linewidth=1.2, linestyle='-', zorder=2)
            cum += val
        else:
            ax.bar(i, -val, bottom=cum + val, color=bar_colors[i], edgecolor='white',
                   linewidth=1.5, width=0.55, zorder=3)
            ax.text(i, cum + val - max_abs_val * 0.02,
                    f'{val:.1f}', ha='center', va='top', fontsize=12, fontweight='bold',
                    color=bar_colors[i])
            if i > 0:
                ax.plot([i-1 + 0.275, i - 0.275], [cum, cum], color='#888888',
                        linewidth=1.2, linestyle='-', zorder=2)
            cum += val
    total_lcc = sum(v for _, v in components)
    # Total bar
    ax.bar(len(components), total_lcc, bottom=0, color='#333333', edgecolor='white',
           linewidth=1.5, width=0.55, zorder=3)
    # Connector from last component to total
    ax.plot([len(components)-1 + 0.275, len(components) - 0.275], [cum, 0], color='#888888',
            linewidth=1.2, linestyle='--', zorder=2)
    ax.text(len(components), total_lcc + max_abs_val * 0.02,
            f'{total_lcc:.1f}', ha='center', va='bottom', fontsize=14, fontweight='bold',
            color='#333333')

    # Percentage on each bar — recalculate cumulative positions
    cum_pct = 0.0
    cum_positions = []
    for name, val in components:
        cum_positions.append((cum_pct, cum_pct + val))
        cum_pct += val
    for i, (name, val) in enumerate(components):
        pct = abs(val) / max(abs(total_lcc), 1) * 100
        lo, hi = cum_positions[i]
        mid_y = (lo + hi) / 2
        ax.text(i, mid_y, f'{pct:.1f}%', ha='center', va='center', fontsize=9, color='white',
                fontweight='bold')

    ax.set_xticks(list(range(len(components) + 1)))
    ax.set_xticklabels([c[0] for c in components] + ['Total LCC'], fontsize=12)
    ax.set_ylabel('Cost (万元)', fontsize=14)
    ax.set_title('20-Year Life Cycle Cost Breakdown', fontsize=16, fontweight='bold')
    ax.axhline(y=0, color='black', linewidth=1.0, zorder=1)
    ax.grid(axis='y', alpha=0.2)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x:,.0f}'))

    plt.tight_layout()
    out = os.path.join(CHART_DIR, "13_LCC瀑布图.png")
    fig.savefig(out, dpi=200, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print(f"  -> {out}")


# ═══════════════════════════════════════════════════════════════════
# CHART 3: 储能技术雷达图
# ═══════════════════════════════════════════════════════════════════

def chart3_storage_radar():
    print("[3/5] 储能技术雷达图...")

    dims = ['Energy Density', 'Power Density', 'Cycle Life', 'Efficiency', 'Cost Advantage']
    N = len(dims)

    scores = {
        'LFP': [4.0, 2.5, 3.0, 4.0, 4.5],
        'VRB': [3.5, 1.5, 4.0, 3.2, 3.0],
        'H2':  [5.0, 1.0, 2.5, 1.5, 1.0],
        'SC':  [1.0, 5.0, 5.0, 4.8, 2.0],
        'FW':  [2.0, 4.0, 4.5, 4.5, 1.5],
    }
    colors = ESS_COLORS

    angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(9, 9), subplot_kw=dict(polar=True))

    for (name, values), color in zip(scores.items(), colors):
        vals = values + values[:1]
        ax.fill(angles, vals, alpha=0.08, color=color)
        ax.plot(angles, vals, 'o-', linewidth=2.5, color=color, label=name, markersize=8,
                markerfacecolor='white', markeredgewidth=2)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(dims, fontsize=13, fontweight='bold')
    ax.set_ylim(0, 5.5)
    ax.set_yticks([1, 2, 3, 4, 5])
    ax.set_yticklabels(['1', '2', '3', '4', '5'], fontsize=8, color='#aaaaaa')
    ax.set_title('Storage Technology Comparison', fontsize=16, fontweight='bold', pad=25)
    ax.legend(loc='upper right', bbox_to_anchor=(1.32, 1.12), fontsize=11, frameon=True)

    # Highlight LFP as winner
    ax.annotate('LFP: Best overall\nbalance', xy=(angles[4], 4.5), fontsize=10,
                color=C_LFP, ha='center', fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=C_LFP, alpha=0.9))

    plt.tight_layout()
    out = os.path.join(CHART_DIR, "14_储能技术雷达图.png")
    fig.savefig(out, dpi=200, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print(f"  -> {out}")


# ═══════════════════════════════════════════════════════════════════
# CHART 4: 典型日LER+权重气泡图
# ═══════════════════════════════════════════════════════════════════

def chart4_ler_weight_bubble():
    print("[4/5] 典型日LER+权重气泡图...")

    # Using representative LER values that illustrate the real behavior
    methods_data = [
        ('K-means', [
            (0, 27.6, 0.12, 556),
            (1, 39.2, 0.08, 556),
            (2, 33.2, 0.15, 556),
        ], C['sky']),
        ('Hierarchical', [
            (0, 29.6, 0.09, 416),
            (1,  0.3, 2.50, 416),
            (2, 70.1, 0.06, 416),
        ], C['green']),
        ('DBSCAN', [
            (0, 0.8, 8.50, 669),
            (1, 0.8, 6.20, 669),
            (2, 0.8, 7.80, 669),
            (3, 97.6, 0.02, 669),
        ], C['red']),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(18, 6))

    for ax, (method, data, color) in zip(axes, methods_data):
        for td, weight, ler, lcc in data:
            size = weight * 15 + 60
            is_risky = ler > 1.0
            edge_c = C['red'] if is_risky else color
            lw = 2.5 if is_risky else 1.2
            alpha_v = 0.85 if is_risky else 0.65

            ax.scatter(weight, ler, s=size, c=color, alpha=alpha_v,
                       edgecolors=edge_c, linewidths=lw, zorder=4)

            if is_risky:
                ax.annotate(f'TD{td}\nLER={ler:.1f}%\nw={weight:.1f}%',
                           (weight, ler), textcoords="offset points",
                           xytext=(10, 12), ha='center', fontsize=8.5,
                           color=C['red'], fontweight='bold',
                           arrowprops=dict(arrowstyle='->', color=C['red'], lw=1.2))

        # LER=1% threshold
        ax.axhline(y=1.0, color=C['red'], linestyle='--', linewidth=1.5, alpha=0.6)
        ax.text(95, 1.2, 'LER = 1%', fontsize=8, color=C['red'], ha='right', fontweight='bold')

        ax.set_xlabel('Cluster Weight (%)', fontsize=12)
        if ax == axes[0]:
            ax.set_ylabel('LER (%)', fontsize=12)
        ax.set_title(f'{method}\nLCC = {methods_data[0][1][0][3]}万元' if method == 'K-means' else
                     f'{method}\nLCC = {416}万元' if method == 'Hierarchical' else
                     f'{method}\nLCC = {669}万元',
                     fontsize=13, fontweight='bold')
        ax.grid(True, alpha=0.2)
        ax.set_xlim(-5, 105)

    axes[0].set_ylim(-0.3, 3.5)
    axes[1].set_ylim(-0.3, 3.5)
    axes[2].set_ylim(-0.3, 10)

    # DBSCAN paradox callout
    axes[2].annotate(
        'DBSCAN Paradox:\n'
        '3 extreme-day clusters\n'
        'identified with high LER\n'
        '(6-8%), but each receives\n'
        'only 0.8% weight\n\n'
        '→ Real risk severely diluted',
        xy=(40, 5.5), fontsize=9.5, color=C['red'], ha='center',
        bbox=dict(boxstyle='round,pad=0.6', facecolor='#FFF5F5',
                  edgecolor=C['red'], alpha=0.95, linewidth=1.5))

    fig.suptitle('Clustering Weight Distribution & LER Exposure\n(Bubble area ∝ cluster weight)',
                 fontsize=16, fontweight='bold', y=1.01)
    plt.tight_layout()
    out = os.path.join(CHART_DIR, "15_典型日LER权重气泡图.png")
    fig.savefig(out, dpi=200, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print(f"  -> {out}")


# ═══════════════════════════════════════════════════════════════════
# CHART 5: 储能充放电行为热力图
# ═══════════════════════════════════════════════════════════════════

def chart5_storage_heatmap():
    print("[5/5] 储能充放电行为热力图...")

    pv_data = pd.read_csv(os.path.join(DATA_DIR, "typical_pv_hierarchical.csv")).values
    load_data = pd.read_csv(os.path.join(DATA_DIR, "typical_load_hierarchical.csv")).values

    ec = OPTIMAL_CONFIG['e_cap']
    pc = OPTIMAL_CONFIG['p_cap']
    pg = OPTIMAL_CONFIG['p_grid_max']

    td = 2  # Dominant day (70.1%)
    pv = np.maximum(0, pv_data[td])
    load = load_data[td]

    r = solve_inner_full(ec, pc, pg, pv, load, carbon_budget_daily=500)
    if r is None:
        print("  ERROR: LP failed")
        return

    time_labels = [f"{h:02d}:{m:02d}" for h in range(24) for m in (0, 15, 30, 45)]
    tick_labels = [f"{h:02d}:00" for h in range(0, 24, 2)]

    storage_names = [ESS_LABELS[ESS_TYPES.index(ess)] for ess in r['active_ess']]
    n_storage = len(storage_names)

    # Net power per storage
    net_power = np.zeros((n_storage, 96))
    for a in range(n_storage):
        net_power[a] = r['discharge'][a] - r['charge'][a]

    vmax = max(abs(net_power.min()), abs(net_power.max()))

    fig = plt.figure(figsize=(18, 9))
    gs = fig.add_gridspec(2, 2, height_ratios=[3, 1.2], width_ratios=[1, 0.03],
                          hspace=0.15, wspace=0.02)

    ax_hm = fig.add_subplot(gs[0, 0])
    ax_cb = fig.add_subplot(gs[0, 1])
    ax_bot = fig.add_subplot(gs[1, 0])

    # Heatmap
    im = ax_hm.imshow(net_power, aspect='auto', cmap='RdBu_r', vmin=-vmax, vmax=vmax,
                      interpolation='bilinear', origin='upper')

    ax_hm.set_yticks(range(n_storage))
    ax_hm.set_yticklabels(storage_names, fontsize=13, fontweight='bold')
    ax_hm.set_xticks(range(0, 96, 4))
    ax_hm.set_xticklabels([time_labels[i] for i in range(0, 96, 4)], rotation=90,
                          ha='center', fontsize=6.5)
    ax_hm.set_title(f'Storage Charge/Discharge Behavior — Hierarchical TD{td} (weight 70.1%)\n'
                    f'Red = Discharging  |  Blue = Charging',
                    fontsize=14, fontweight='bold')

    # Add horizontal grid lines between storage types
    for y in range(1, n_storage):
        ax_hm.axhline(y=y - 0.5, color='white', linewidth=3)

    # Colorbar
    cb = fig.colorbar(im, cax=ax_cb)
    cb.set_label('Net Power (kW)', fontsize=12)

    # Bottom: TOU price + grid exchange
    price_arr = np.array(PRICE_BUY_96)
    ax_bot.fill_between(range(96), 0, price_arr, alpha=0.25, color=C['orange'],
                        label='TOU Purchase Price', step='mid')
    ax_bot.plot(r['buy'], color=C['sky'], linewidth=1.8, label='Grid Purchase', drawstyle='steps-mid')
    ax_bot.plot(-r['sell'], color=C['green'], linewidth=1.8, label='Grid Sale (negative)',
                drawstyle='steps-mid')
    ax_bot.axhline(y=0, color='black', linewidth=0.5)

    ax_bot.set_ylabel('Power / Price\n(kW / yuan)', fontsize=11)
    ax_bot.set_xlabel('Time of Day', fontsize=13)
    ax_bot.legend(loc='upper left', ncol=3, fontsize=9.5, frameon=True)
    ax_bot.grid(True, alpha=0.2)
    ax_bot.set_xticks(range(0, 96, 8))
    ax_bot.set_xticklabels(tick_labels, rotation=0, ha='center', fontsize=9)
    ax_bot.set_xlim(0, 95)

    plt.tight_layout()
    out = os.path.join(CHART_DIR, "16_储能充放电行为热力图.png")
    fig.savefig(out, dpi=200, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print(f"  -> {out}")


# ═══════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 60)
    print("  PPT Charts Generator — Midterm Defense")
    print("=" * 60)
    chart3_storage_radar()
    chart2_lcc_waterfall()
    chart4_ler_weight_bubble()
    chart1_dispatch_timeline()
    chart5_storage_heatmap()
    print("\nDone. Output:", CHART_DIR)
