import sys
import os
import numpy as np

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import optimization_model as om

e_cap = {"LFP_Battery": 3487.34, "VRB_Battery": 6.44, "H2_FuelCell": 0.0, "Supercapacitor": 0.0, "Flywheel": 0.0}
p_cap = {"LFP_Battery": 137.60, "VRB_Battery": 1.29, "H2_FuelCell": 0.0, "Supercapacitor": 0.0, "Flywheel": 0.0}

print("=" * 70)
print("  优化结果详细分析")
print("=" * 70)

print("\n--- 1. 储能配置详情 ---")
total_e = sum(e_cap.values())
total_p = sum(p_cap.values())
for ess in om.ESS_TYPES:
    e = e_cap[ess]
    p = p_cap[ess]
    crate = p / e if e > 0 else 0
    pct_e = e / total_e * 100 if total_e > 0 else 0
    pct_p = p / total_p * 100 if total_p > 0 else 0
    print(f"  {om.ESS_TYPES[ess]:<12} E={e:>8.2f} kWh ({pct_e:>5.1f}%)  P={p:>7.2f} kW ({pct_p:>5.1f}%)  C-rate={crate:.3f}")

print(f"\n  总容量: {total_e:.2f} kWh, 总功率: {total_p:.2f} kW")

print("\n--- 2. 各典型日运行详情 ---")
total_inv = 0.0
total_om = 0.0
total_rep = 0.0
total_res = 0.0
total_run = 0.0
total_ler = 0.0

for ess in om.ESS_TYPES:
    inv = om.SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap[ess] + om.SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap[ess]
    om_cost = om.SYSTEM_PARAMS[ess]["OM_COST_PER_KWH_DAILY"] * e_cap[ess] * 365 * om.MICROGRID_LIFE_SPAN_YEARS
    rep = om.SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * (om.SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap[ess] + om.SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap[ess])
    res = om.SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"] * (om.SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap[ess] + om.SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap[ess])
    total_inv += inv
    total_om += om_cost
    total_rep += rep
    total_res += res

for td in om.model.TYPICAL_DAYS:
    inner_cost, ler = om.solve_inner_model(om.model, td, e_cap, p_cap)
    weight = om.TYPICAL_DAY_WEIGHTS[td]
    total_run += weight * inner_cost
    total_ler += weight * ler
    total_load = sum(om.P_LOAD_typical[td, tp] * om.TIME_STEP_HOURS for tp in range(96))
    total_pv = sum(max(0, om.P_PV_typical[td, tp]) * om.TIME_STEP_HOURS for tp in range(96))
    print(f"  典型日{td}: LER={ler*100:.4f}%, 日运行成本={inner_cost:,.2f}元, 负载={total_load:.1f}kWh, 光伏={total_pv:.1f}kWh, 权重={weight}")

total_lcc = total_inv + total_om + total_rep - total_res + total_run

print("\n--- 3. LCC成本分解 ---")
print(f"  初始投资成本: {total_inv:>14,.2f} 元 ({total_inv/total_lcc*100:.1f}%)")
print(f"  运维成本:     {total_om:>14,.2f} 元 ({total_om/total_lcc*100:.1f}%)")
print(f"  更换成本:     {total_rep:>14,.2f} 元 ({total_rep/total_lcc*100:.1f}%)")
print(f"  残值回收:     {total_res:>14,.2f} 元 ({total_res/total_lcc*100:.1f}%)")
print(f"  运行成本:     {total_run:>14,.2f} 元 ({total_run/total_lcc*100:.1f}%)")
print(f"  {'-'*50}")
print(f"  总LCC:        {total_lcc:>14,.2f} 元")
print(f"  加权LER:      {total_ler*100:.4f}%")

print("\n--- 4. 各储能技术投资成本分解 ---")
for ess in om.ESS_TYPES:
    if e_cap[ess] > 0 or p_cap[ess] > 0:
        inv = om.SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * e_cap[ess] + om.SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * p_cap[ess]
        print(f"  {om.ESS_TYPES[ess]}: 投资={inv:,.2f}元 ({inv/total_inv*100:.1f}%)")

print("\n--- 5. 结果评估 ---")
if total_ler <= 0.01:
    print(f"  [OK] LER={total_ler*100:.4f}% <= 1% 约束满足")
    margin = (0.01 - total_ler) / 0.01 * 100
    print(f"  LER裕度: {margin:.2f}% (距离约束边界的相对裕度)")
    if margin < 5:
        print(f"  [警告] LER裕度极小! 解处于约束边界, 鲁棒性不足")
else:
    print(f"  [FAIL] LER={total_ler*100:.4f}% > 1% 约束不满足!")

only_lfp = all(e_cap[ess] == 0 and p_cap[ess] == 0 for ess in om.ESS_TYPES if ess != "LFP_Battery")
if only_lfp:
    print(f"  [注意] 仅LFP电池被配置, 其他4种储能技术容量为0")
    print(f"  这可能表明: 1) LFP电池经济性最优; 2) 搜索空间需要调整; 3) 需要更多代数收敛")

print(f"\n  LFP电池C-rate={p_cap['LFP_Battery']/e_cap['LFP_Battery']:.4f}")
print(f"  LFP最大允许C-rate={om.SYSTEM_PARAMS['LFP_Battery']['CHARGE_RATE_MAX']}")
print(f"  功率利用率极低, 电池容量相对功率严重过剩")
