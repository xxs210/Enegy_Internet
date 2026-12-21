"""
论文级能源调度图：展示各典型日的光伏、负载、储能充放、电网交互

基于阶段2最优配置（LFP=865kWh, P=197kW, P_grid=396kW）
生成 3 典型日 × 96 时刻的完整调度可视化

用法：
    python dispatch_plot.py
"""

import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import json, os, sys, warnings
warnings.filterwarnings('ignore')

# 路径设置
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(SRC_DIR, "..", "figures")
os.makedirs(OUT_DIR, exist_ok=True)

# 导入阶段2求解器
sys.path.insert(0, SRC_DIR)
from phase2_grid_solver import (
    build_and_solve_inner_lp, load_typical_days,
    ESS_TYPES, PARAMS, DT, N_T, TOU_PRICE, SELL_PRICE
)

# ============================================================
# 0. 全局样式 — 投稿级
# ============================================================

mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["SimHei", "Microsoft YaHei", "Arial"],
    "font.size": 10,
    "axes.unicode_minus": False,
    "axes.spines.right": False,
    "axes.spines.top": False,
    "axes.linewidth": 0.8,
    "legend.frameon": True,
    "legend.fontsize": 8,
    "legend.edgecolor": "#cccccc",
    "legend.fancybox": False,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "axes.labelsize": 9,
    "axes.titlesize": 11,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

# 配色方案
C_PV      = '#F4B436'  # gold — 光伏
C_LOAD    = '#D64545'  # red — 负载
C_CHARGE  = '#3A7CA5'  # steel blue — 充电
C_DISCHARGE = '#5A9E6F'  # sage green — 放电
C_GRID_BUY  = '#7B6AAD'  # purple — 购电
C_GRID_SELL = '#E8913A'  # orange — 售电
C_SOC     = '#2C3E50'  # dark navy — SOC
C_SHORT   = '#C44E52'  # dark red — 失电
C_CURT    = '#95A5A6'  # gray — 弃光
C_TOU_BG  = '#FFF8E1'  # light gold — 峰时背景

# ============================================================
# 1. 加载数据 + 求解
# ============================================================

def get_schedule_data():
    """用阶段2最优配置求解所有典型日，返回调度数据"""
    data_dir = os.path.join(SRC_DIR, "..", "..", "实验结果_v3", "06_数据")
    pv_data, load_data, weights, n_td = load_typical_days(data_dir)

    # 阶段2最优配置
    e_cap = {'LFP': 865.23, 'VRB': 0.0, 'H2': 0.0, 'SC': 0.0, 'FW': 0.0}
    p_cap = {'LFP': 197.09, 'VRB': 0.0, 'H2': 0.0, 'SC': 0.0, 'FW': 0.0}
    p_grid = 396.31

    results = {}
    for td in range(n_td):
        r = build_and_solve_inner_lp(e_cap, p_cap, p_grid, pv_data[td], load_data[td])
        if r:
            results[td] = {
                'pv': pv_data[td],
                'load': load_data[td],
                'P_buy': r['P_buy'],
                'P_sell': r['P_sell'],
                'P_short': r['P_short'],
                'P_curt': r['P_curt'],
                'LFP_charge': r['schedule']['LFP']['P_charge'],
                'LFP_discharge': r['schedule']['LFP']['P_discharge'],
                'LFP_SOC': r['schedule']['LFP']['SOC'],
                'daily_cost': r['daily_cost'],
                'ler': r['ler'],
                'p_buy_total': r['p_buy_total'],
                'p_sell_total': r['p_sell_total'],
            }
        else:
            results[td] = None

    return results, weights


# ============================================================
# 2. 主图：单典型日完整调度（带 SOC + TOU 背景）
# ============================================================

def plot_single_day_dispatch(results, weights, td=1):
    """
    绘制单个典型日的完整调度图
    上轴：功率流（堆叠面积 + 折线）
    下轴：SOC 轨迹 + TOU 电价背景
    """
    r = results[td]
    if r is None:
        print(f"  Typical day {td}: no data")
        return

    hours = np.arange(0, 24, 0.25)  # 96 points at 15-min

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.5),
                                     gridspec_kw={'height_ratios': [2.5, 1]},
                                     sharex=True)

    # ---- 上轴：功率流 ----
    # 填充区域：PV、负载、放电、充电
    ax1.fill_between(hours, 0, r['pv'], alpha=0.35, color=C_PV,
                      label=f"PV ({r['pv'].sum()*DT:.0f} kWh/day)", step='mid')
    ax1.fill_between(hours, 0, -r['load'], alpha=0.25, color=C_LOAD,
                      label=f"Load ({r['load'].sum()*DT:.0f} kWh/day)", step='mid')

    # 储能充电（负值，向下）和放电（正值，向上）
    ax1.fill_between(hours, 0, r['LFP_discharge'], alpha=0.5, color=C_DISCHARGE,
                      label=f"LFP Discharge ({r['LFP_discharge'].sum()*DT:.0f} kWh)", step='mid')
    ax1.fill_between(hours, 0, -r['LFP_charge'], alpha=0.5, color=C_CHARGE,
                      label=f"LFP Charge ({r['LFP_charge'].sum()*DT:.0f} kWh)", step='mid')

    # 电网购电（正/负）
    ax1.step(hours, r['P_buy'], where='mid', color=C_GRID_BUY, linewidth=1.2,
             label=f"Grid Buy ({r['p_buy_total']:.0f} kWh)")
    ax1.step(hours, -r['P_sell'], where='mid', color=C_GRID_SELL, linewidth=1.2,
             label=f"Grid Sell ({r['p_sell_total']:.0f} kWh)")

    # 失电（如果有）
    if r['P_short'].max() > 0.01:
        ax1.step(hours, r['P_short'], where='mid', color=C_SHORT, linewidth=1.5,
                 linestyle='--', label='Shortage')

    ax1.axhline(y=0, color='black', linewidth=0.5)
    ax1.set_ylabel('Power (kW)', fontweight='bold')
    ax1.set_title(f'Typical Day {td+1} — Power Dispatch  '
                  f'(weight={weights[td]:.1%}, daily cost=¥{r["daily_cost"]:.0f}, LER={r["ler"]*100:.3f}%)',
                  fontweight='bold')
    ax1.legend(loc='upper left', ncol=2, fontsize=7)
    ax1.set_ylim(-250, 250)
    ax1.grid(axis='y', alpha=0.3, linewidth=0.5)

    # ---- 下轴：SOC + TOU ----
    soc_kwh = r['LFP_SOC']
    soc_percent = soc_kwh / 865.23 * 100  # 转为百分比

    ax2.fill_between(hours, 0, soc_percent, alpha=0.4, color=C_SOC, step='mid')
    ax2.plot(hours, soc_percent, color=C_SOC, linewidth=1.5, drawstyle='steps-mid')
    ax2.set_ylabel('LFP SOC (%)', fontweight='bold', color=C_SOC)
    ax2.set_ylim(15, 95)
    ax2.tick_params(axis='y', labelcolor=C_SOC)

    # TOU 电价背景
    for t_idx in range(96):
        hour = t_idx * 0.25
        price = TOU_PRICE[t_idx]
        if price >= 1.20:
            ax2.axvspan(hour - 0.125, hour + 0.125, alpha=0.12, color='red', linewidth=0)
    ax2.text(10.5, 93, 'Peak ¥1.20', fontsize=7, color='red', alpha=0.6, ha='center')
    ax2.text(19.5, 93, 'Critical ¥1.50', fontsize=7, color='darkred', alpha=0.6, ha='center')

    # SOC min/max reference lines
    ax2.axhline(y=20, color='gray', linestyle=':', linewidth=0.8, alpha=0.6)
    ax2.axhline(y=90, color='gray', linestyle=':', linewidth=0.8, alpha=0.6)
    ax2.text(23.5, 21, 'SOC_min 20%', fontsize=6, color='gray', ha='right')
    ax2.text(23.5, 89, 'SOC_max 90%', fontsize=6, color='gray', ha='right')

    ax2.set_xlabel('Hour of Day', fontweight='bold')
    ax2.set_xlim(0, 24)
    ax2.set_xticks(range(0, 25, 3))
    ax2.grid(axis='y', alpha=0.3, linewidth=0.5)

    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, f'dispatch_td{td+1}.png'), dpi=300,
                facecolor='white', edgecolor='none')
    print(f"  Saved: figures/dispatch_td{td+1}.png")
    plt.close(fig)


# ============================================================
# 3. 三典型日对比图（紧凑版，适合论文双栏）
# ============================================================

def plot_three_day_comparison(results, weights):
    """三典型日水平排列对比图 — 论文标准格式"""
    n_td = len(results)
    hours = np.arange(0, 24, 0.25)

    fig, axes = plt.subplots(3, 1, figsize=(10, 10), sharex=True)

    day_labels = [
        f"Day 1 (w={weights[0]:.1%}) — Low PV, high storage reliance",
        f"Day 2 (w={weights[1]:.1%}) — High PV, grid export dominant",
        f"Day 3 (w={weights[2]:.1%}) — Medium PV, balanced operation",
    ]

    for td, ax in enumerate(axes):
        r = results[td]
        if r is None:
            continue

        # 净负荷 = 负载 - 光伏
        net_load = r['load'] - r['pv']

        # 储能净出力（正=放电，负=充电）
        net_ess = r['LFP_discharge'] - r['LFP_charge']

        # 电网净购电（正=买，负=卖）
        net_grid = r['P_buy'] - r['P_sell']

        # 堆叠面积图
        ax.fill_between(hours, 0, r['pv'], alpha=0.3, color=C_PV, label='PV', step='mid')
        ax.fill_between(hours, 0, -r['load'], alpha=0.2, color=C_LOAD, label='Load', step='mid')

        # 储能 + 电网 折线
        ax.step(hours, net_ess, where='mid', color=C_DISCHARGE, linewidth=1.3,
                label=f'LFP net (discharge={r["LFP_discharge"].sum()*DT:.0f}kWh)')
        ax.step(hours, net_grid, where='mid', color=C_GRID_BUY, linewidth=1.3,
                label=f'Grid net (buy={r["p_buy_total"]:.0f}, sell={r["p_sell_total"]:.0f}kWh)')

        ax.axhline(y=0, color='black', linewidth=0.4)
        ax.set_ylabel('Power (kW)', fontweight='bold')
        ax.set_title(day_labels[td], fontsize=10, fontweight='bold')
        ax.legend(loc='upper left', fontsize=7, ncol=2)
        ax.set_ylim(-250, 250)
        ax.grid(axis='y', alpha=0.25, linewidth=0.4)

        # 标注关键数值
        soc_min = r['LFP_SOC'].min()
        soc_max = r['LFP_SOC'].max()
        ax.text(23.5, 220, f'LER={r["ler"]*100:.3f}%\nCost=¥{r["daily_cost"]:.0f}',
                fontsize=7, ha='right', va='top',
                bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8, edgecolor='#ccc'))

    axes[-1].set_xlabel('Hour of Day', fontweight='bold')
    axes[-1].set_xlim(0, 24)
    axes[-1].set_xticks(range(0, 25, 3))

    fig.suptitle('Three Typical Days — Power Dispatch Comparison (LFP 865kWh, Grid 396kW)',
                 fontweight='bold', fontsize=12, y=1.01)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, 'dispatch_three_day_comparison.png'), dpi=300,
                facecolor='white', edgecolor='none')
    print(f"  Saved: figures/dispatch_three_day_comparison.png")
    plt.close(fig)


# ============================================================
# 4. 综合图：三面板（功率/SOC/电价）— 论文首页配图
# ============================================================

def plot_comprehensive_dispatch(results, weights):
    """
    论文级综合调度图 — 3列(典型日) × 3行(功率/SOC/电价)
    这是最完整的版本，适合放在论文的 Results 部分。
    """
    n_td = len(results)
    hours = np.arange(0, 24, 0.25)

    fig, axes = plt.subplots(3, 3, figsize=(14, 9),
                              gridspec_kw={'height_ratios': [2.5, 1, 0.8]})

    day_titles = ['Day 1 — Low PV', 'Day 2 — High PV', 'Day 3 — Balanced']

    for col in range(3):
        td = col
        r = results[td]
        if r is None:
            continue

        ax_power = axes[0, col]
        ax_soc   = axes[1, col]
        ax_price = axes[2, col]

        # ---- Row 1: Power Dispatch ----
        ax_power.fill_between(hours, 0, r['pv'], alpha=0.35, color=C_PV, step='mid')
        ax_power.fill_between(hours, 0, -r['load'], alpha=0.25, color=C_LOAD, step='mid')
        ax_power.fill_between(hours, 0, r['LFP_discharge'], alpha=0.45,
                               color=C_DISCHARGE, step='mid')
        ax_power.fill_between(hours, 0, -r['LFP_charge'], alpha=0.45,
                               color=C_CHARGE, step='mid')
        ax_power.step(hours, r['P_buy'], where='mid', color=C_GRID_BUY, linewidth=1.0)
        ax_power.step(hours, -r['P_sell'], where='mid', color=C_GRID_SELL, linewidth=1.0)

        ax_power.axhline(y=0, color='black', linewidth=0.3)
        ax_power.set_ylim(-200, 200)
        ax_power.set_title(day_titles[col], fontweight='bold', fontsize=10)
        ax_power.grid(axis='y', alpha=0.2, linewidth=0.3)

        if col == 0:
            ax_power.set_ylabel('Power (kW)', fontweight='bold')
            # 图例放第一个子图
            from matplotlib.patches import Patch
            legend_elements = [
                Patch(facecolor=C_PV, alpha=0.35, label=f'PV ({r["pv"].sum()*DT:.0f} kWh)'),
                Patch(facecolor=C_LOAD, alpha=0.25, label=f'Load ({r["load"].sum()*DT:.0f} kWh)'),
                Patch(facecolor=C_DISCHARGE, alpha=0.45, label=f'Discharge ({r["LFP_discharge"].sum()*DT:.0f}kWh)'),
                Patch(facecolor=C_CHARGE, alpha=0.45, label=f'Charge ({r["LFP_charge"].sum()*DT:.0f}kWh)'),
                mpl.lines.Line2D([0],[0], color=C_GRID_BUY, linewidth=1.0, label='Grid Buy'),
                mpl.lines.Line2D([0],[0], color=C_GRID_SELL, linewidth=1.0, label='Grid Sell'),
            ]
            ax_power.legend(handles=legend_elements, loc='upper left', fontsize=6.5, ncol=2)

        # ---- Row 2: SOC ----
        soc_percent = r['LFP_SOC'] / 865.23 * 100
        ax_soc.fill_between(hours, 0, soc_percent, alpha=0.5, color=C_SOC, step='mid')
        ax_soc.plot(hours, soc_percent, color=C_SOC, linewidth=1.5, drawstyle='steps-mid')
        ax_soc.set_ylim(15, 95)
        ax_soc.axhline(y=20, color='gray', linestyle=':', linewidth=0.5, alpha=0.5)
        ax_soc.axhline(y=90, color='gray', linestyle=':', linewidth=0.5, alpha=0.5)
        ax_soc.grid(axis='y', alpha=0.2, linewidth=0.3)

        if col == 0:
            ax_soc.set_ylabel('SOC (%)', fontweight='bold')

        # ---- Row 3: TOU Price ----
        price_profile = TOU_PRICE
        ax_price.fill_between(hours, 0, price_profile, alpha=0.5, color='#F4D35E', step='mid')
        ax_price.plot(hours, price_profile, color='#D4A017', linewidth=1.0, drawstyle='steps-mid')
        ax_price.set_ylim(0, 1.8)
        ax_price.set_xlim(0, 24)
        ax_price.set_xticks(range(0, 25, 3))
        ax_price.set_yticks([0.35, 0.70, 1.20, 1.50])
        ax_price.grid(axis='y', alpha=0.2, linewidth=0.3)

        if col == 0:
            ax_price.set_ylabel('TOU Price\n(¥/kWh)', fontweight='bold', fontsize=8)
        ax_price.set_xlabel('Hour', fontsize=8)

        # 标注各时段的电价文字
        for t_start, t_end, price, label, y_pos in [
            (0, 7, 0.35, 'Valley\n¥0.35', 1.6),
            (10, 15, 1.20, 'Peak\n¥1.20', 1.6),
            (18, 21, 1.50, 'Critical\n¥1.50', 1.6),
        ]:
            mid = (t_start + t_end) / 2
            ax_price.text(mid, y_pos, label, fontsize=6, ha='center', va='top',
                          color='#8B7355', alpha=0.8)

        # 标注统计信息
        ax_power.text(23.8, 180,
                      f"LER={r['ler']*100:.3f}%\nCost=¥{r['daily_cost']:.0f}\n"
                      f"w={weights[td]:.1%}",
                      fontsize=7, ha='right', va='top',
                      bbox=dict(boxstyle='round', facecolor='white', alpha=0.85,
                                edgecolor='#ccc', pad=3))

    fig.suptitle('Optimal Daily Dispatch — Grid-Connected Microgrid (LFP 865 kWh, 197 kW, P$_{grid}$=396 kW)',
                 fontweight='bold', fontsize=13, y=1.01)

    # 底部总览统计
    fig.text(0.5, -0.01,
             f'Annual Statistics: LCC=¥2.73M | Buy=170MWh/yr | Sell=98MWh/yr | Net Import=72MWh/yr | Weighted LER=0%',
             ha='center', fontsize=8, style='italic', color='gray')

    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, 'dispatch_comprehensive.png'), dpi=300,
                facecolor='white', edgecolor='none')
    print(f"  Saved: figures/dispatch_comprehensive.png")
    plt.close(fig)


# ============================================================
# 5. 主入口
# ============================================================

if __name__ == '__main__':
    print("=" * 60)
    print("Publication-Quality Dispatch Figure Generator")
    print("=" * 60)

    print("\n[1/3] Loading data + solving LP...")
    results, weights = get_schedule_data()

    for td in range(len(results)):
        r = results[td]
        if r:
            print(f"  Day{td+1}: PV={r['pv'].sum()*DT:.0f}kWh  Load={r['load'].sum()*DT:.0f}kWh  "
                  f"Buy={r['p_buy_total']:.0f}kWh  Sell={r['p_sell_total']:.0f}kWh  "
                  f"LER={r['ler']*100:.3f}%  Cost={r['daily_cost']:.0f} yuan")

    print("\n[2/3] Generating single-day dispatch charts...")
    for td in range(len(results)):
        plot_single_day_dispatch(results, weights, td)

    print("\n[3/3] Generating comparison panels...")
    plot_three_day_comparison(results, weights)
    plot_comprehensive_dispatch(results, weights)

    print(f"\nDone! Figures saved to: {OUT_DIR}")
    print("  For paper: dispatch_comprehensive.png (3x3 panel)")
    print("  For PPT:   dispatch_td1.png / dispatch_td2.png / dispatch_td3.png")
