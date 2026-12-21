"""
参数敏感性分析：关键参数 ±20% 扫描

基于阶段2最优配置，运行时修改模块级参数，重新评估LCC/LER变化。
关键参数：LFP成本、TOU电价、碳税、光伏容量、电网售电价

用法：
    PYTHONUNBUFFERED=1 python -u sensitivity_analysis.py
"""

import numpy as np
import json, os, copy, warnings
warnings.filterwarnings('ignore')

src_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(src_dir)

import phase2_grid_solver as p2
from phase2_grid_solver import load_typical_days

# 基准配置（阶段2最优）
BASE_E = {'LFP': 865.23, 'VRB': 0.0, 'H2': 0.0, 'SC': 0.0, 'FW': 0.0}
BASE_P = {'LFP': 197.09, 'VRB': 0.0, 'H2': 0.0, 'SC': 0.0, 'FW': 0.0}
BASE_GRID = 396.31


def full_eval(e_cap, p_cap, p_grid, pv_data, load_data, weights, n_td,
              lfp_cost_mult=1.0, tou_mult=1.0, sell_price_override=None,
              carbon_tax_override=None, pv_mult=1.0):
    """
    完整评估：临时修改模块级参数 → 运行LP → 计算LCC → 恢复参数。
    """
    ESS = p2.ESS_TYPES
    DT = p2.DT; N_T = p2.N_T; T_PROJ = p2.T_PROJ
    LER_THRESHOLD = p2.LER_THRESHOLD
    LER_PENALTY_BASE = p2.LER_PENALTY_BASE
    LER_PENALTY_SLOPE = p2.LER_PENALTY_SLOPE
    GRID_INV = p2.GRID_INV_COST
    GRID_OM = p2.GRID_OM_COST_YEAR

    # 备份模块级变量
    _tou_backup = p2.TOU_PRICE.copy()
    _sell_backup = p2.SELL_PRICE
    _co2_tax_backup = p2.CARBON_TAX
    _params_backup = copy.deepcopy(p2.PARAMS)

    try:
        # 修改 TOU 电价
        if tou_mult != 1.0:
            p2.TOU_PRICE = _tou_backup * tou_mult

        # 修改售电价
        if sell_price_override is not None:
            p2.SELL_PRICE = sell_price_override

        # 修改碳税
        if carbon_tax_override is not None:
            p2.CARBON_TAX = carbon_tax_override

        # 修改 LFP 成本
        if lfp_cost_mult != 1.0:
            p2.PARAMS['LFP']['inv_e'] = _params_backup['LFP']['inv_e'] * lfp_cost_mult
            p2.PARAMS['LFP']['inv_p'] = _params_backup['LFP']['inv_p'] * lfp_cost_mult

        # 运行 LP（每个典型日用修正后的光伏数据）
        inner = {}
        for td in range(n_td):
            pv_mod = pv_data[td] * pv_mult if pv_mult != 1.0 else pv_data[td]
            r = p2.build_and_solve_inner_lp(e_cap, p_cap, p_grid, pv_mod, load_data[td])
            if r is None:
                return {'lcc': float('inf'), 'ler': float('inf'), 'feasible': False}
            inner[td] = r

        # 计算 LCC（使用修正后的 PARAMS）
        params = p2.PARAMS
        c_inv = sum(params[e]['inv_e']*e_cap[e] + params[e]['inv_p']*p_cap[e] for e in ESS) + GRID_INV*p_grid
        c_om = sum(params[e]['om_daily']*e_cap[e]*365*T_PROJ for e in ESS) + GRID_OM*T_PROJ
        c_rep = sum(params[e]['rep_ratio']*(params[e]['inv_e']*e_cap[e]+params[e]['inv_p']*p_cap[e])*
                    max(0,int(np.ceil(T_PROJ/params[e]['cal_life']))-1) for e in ESS)
        c_res = sum(params[e]['res_ratio']*(params[e]['inv_e']*e_cap[e]+params[e]['inv_p']*p_cap[e]) for e in ESS)

        c_run = 0.0; ler_w = 0.0; ann_buy = 0.0; ann_sell = 0.0
        for td in range(n_td):
            r = inner[td]
            c_run += weights[td]*r['daily_cost']*365*T_PROJ
            ler_w += weights[td]*r['ler']
            ann_buy += weights[td]*r['p_buy_total']*365
            ann_sell += weights[td]*r['p_sell_total']*365

        lcc = c_inv + c_om + c_rep - c_res + c_run
        if ler_w > LER_THRESHOLD:
            lcc += LER_PENALTY_BASE + LER_PENALTY_SLOPE*(ler_w - LER_THRESHOLD)

        return {
            'lcc': float(lcc), 'ler': float(ler_w),
            'INV': float(c_inv), 'OM': float(c_om), 'REP': float(c_rep),
            'RES': float(c_res), 'RUN': float(c_run),
            'annual_buy': float(ann_buy), 'annual_sell': float(ann_sell),
            'feasible': True,
        }
    finally:
        # 恢复
        p2.TOU_PRICE = _tou_backup
        p2.SELL_PRICE = _sell_backup
        p2.CARBON_TAX = _co2_tax_backup
        p2.PARAMS = _params_backup


if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    data_dir = "../../实验结果_v3/06_数据"
    log_dir = "../04_运行日志/phase5_sensitivity"
    os.makedirs(log_dir, exist_ok=True)

    print("=" * 60)
    print("参数敏感性分析（±20% + 边界扫描）")
    print("=" * 60)

    pv_data, load_data, weights, n_td = load_typical_days(data_dir)
    print(f"数据: {n_td}典型日, 权重={weights}")

    print(f"\n基准配置: LFP E={BASE_E['LFP']:.0f}kWh P={BASE_P['LFP']:.0f}kW P_grid={BASE_GRID:.0f}kW")

    # 基准评估
    base_r = full_eval(BASE_E, BASE_P, BASE_GRID, pv_data, load_data, weights, n_td)
    print(f"基准LCC: {base_r['lcc']/1e4:.2f}万  LER: {base_r['ler']*100:.2f}%")

    all_results = {'base': base_r}
    mults = [0.6, 0.7, 0.8, 0.9, 0.95, 1.0, 1.05, 1.1, 1.2, 1.3, 1.4]

    # ── 1. LFP 成本 ──
    print("\n" + "=" * 60)
    print("1. LFP 成本敏感性 (INV/OM/REP变动)")
    print("=" * 60)
    scan = []
    for m in mults:
        r = full_eval(BASE_E, BASE_P, BASE_GRID, pv_data, load_data, weights, n_td, lfp_cost_mult=m)
        r['multiplier'] = m
        scan.append(r)
        print(f"  ×{m:.2f}: LCC={r['lcc']/1e4:.2f}万 LER={r['ler']*100:.2f}% INV={r['INV']/1e4:.2f}万")
    all_results['LFP_cost'] = scan

    # ── 2. TOU 电价 ──
    print("\n" + "=" * 60)
    print("2. TOU 电价敏感性 (RUN变动)")
    print("=" * 60)
    scan = []
    for m in mults:
        r = full_eval(BASE_E, BASE_P, BASE_GRID, pv_data, load_data, weights, n_td, tou_mult=m)
        r['multiplier'] = m
        scan.append(r)
        print(f"  ×{m:.2f}: LCC={r['lcc']/1e4:.2f}万 LER={r['ler']*100:.2f}% RUN={r['RUN']/1e4:.2f}万")
    all_results['TOU_price'] = scan

    # ── 3. 售电价 ──
    print("\n" + "=" * 60)
    print("3. 售电价敏感性")
    print("=" * 60)
    base_sell = 0.30
    scan = []
    for m in mults:
        val = base_sell * m
        r = full_eval(BASE_E, BASE_P, BASE_GRID, pv_data, load_data, weights, n_td, sell_price_override=val)
        r['multiplier'] = m; r['param_value'] = val
        scan.append(r)
        print(f"  {val:.3f}元/kWh(×{m:.2f}): LCC={r['lcc']/1e4:.2f}万 RUN={r['RUN']/1e4:.2f}万")
    all_results['sell_price'] = scan

    # ── 4. 碳税 ──
    print("\n" + "=" * 60)
    print("4. 碳税敏感性")
    print("=" * 60)
    scan = []
    for m in mults:
        val = 0.05 * m
        r = full_eval(BASE_E, BASE_P, BASE_GRID, pv_data, load_data, weights, n_td, carbon_tax_override=val)
        r['multiplier'] = m; r['param_value'] = val
        scan.append(r)
        print(f"  {val:.4f}元/kgCO2(×{m:.2f}): LCC={r['lcc']/1e4:.2f}万 RUN={r['RUN']/1e4:.2f}万")
    all_results['carbon_tax'] = scan

    # ── 5. 光伏容量 ──
    print("\n" + "=" * 60)
    print("5. 光伏容量敏感性")
    print("=" * 60)
    scan = []
    for m in mults:
        r = full_eval(BASE_E, BASE_P, BASE_GRID, pv_data, load_data, weights, n_td, pv_mult=m)
        r['multiplier'] = m
        scan.append(r)
        print(f"  ×{m:.2f}: LCC={r['lcc']/1e4:.2f}万 LER={r['ler']*100:.2f}% RUN={r['RUN']/1e4:.2f}万")
    all_results['PV_capacity'] = scan

    # 保存
    with open(os.path.join(log_dir, 'sensitivity_results.json'), 'w') as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False, default=float)

    print(f"\n结果已保存到 {log_dir}/sensitivity_results.json")
    print("=" * 60)
    print("敏感性分析完成！")
    print("=" * 60)
