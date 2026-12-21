#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
最终结果汇总 - 单目标、多目标、联合优化对比
"""

import json
from pathlib import Path

print("="*80)
print("微电网储能优化 - 最终结果汇总")
print("="*80)

# 单目标优化结果（GA）
print("\n" + "="*80)
print("一、单目标优化（GA - 最小化LCC）")
print("="*80)

single_results = {}
for method in ["hierarchical", "k-means", "dbscan"]:
    path = f"results_ga_{method}/result.json"
    if Path(path).exists():
        with open(path, "r") as f:
            data = json.load(f)
        single_results[method] = data
        print(f"\n{method.upper()}:")
        print(f"  LCC: {data['lcc']/1e4:.2f}万元")
        print(f"  LER: {data['ler']:.6f}")
        print(f"  Runtime: {data['runtime']:.1f}s")
        for ess, cfg in data['ess_config'].items():
            if cfg['energy_capacity_kwh'] > 0.1:
                print(f"  {ess}: E={cfg['energy_capacity_kwh']:.1f}kWh, P={cfg['power_capacity_kw']:.1f}kW")

# 多目标优化结果（NSGA-II）
print("\n" + "="*80)
print("二、多目标优化（NSGA-II - LCC + LER）")
print("="*80)

mo_results = {}
for method in ["hierarchical", "k-means", "dbscan"]:
    path = f"results_mo_{method}/mo_result.json"
    if Path(path).exists():
        with open(path, "r") as f:
            data = json.load(f)
        mo_results[method] = data
        print(f"\n{method.upper()}:")
        psize = data.get('pareto_size', data.get('pareto_front_size', 0))
        print(f"  Pareto front size: {psize}")
        solutions = data.get('solutions', data.get('pareto_solutions', []))
        if solutions:
            best = min(solutions, key=lambda x: x['lcc'])
            print(f"  Best LCC: {best['lcc']/1e4:.2f}万元")
            print(f"  Best LER: {best['ler']:.6f}")
        print(f"  Runtime: {data['runtime']:.1f}s")

# 联合优化结果（Bilevel）
print("\n" + "="*80)
print("三、联合优化（Bilevel - 多场景联合）")
print("="*80)

joint_results = {}
for method in ["hierarchical", "k-means", "dbscan"]:
    path = f"results_joint_{method}/joint_result.json"
    if Path(path).exists():
        with open(path, "r") as f:
            data = json.load(f)
        joint_results[method] = data
        print(f"\n{method.upper()}:")
        print(f"  LCC: {data['best_lcc']/1e4:.2f}万元")
        print(f"  Runtime: {data['runtime']:.1f}s")
        for ess, cfg in data['best_config'].items():
            if cfg['E'] > 0.1:
                print(f"  {ess}: E={cfg['E']:.1f}kWh, P={cfg['P']:.1f}kW")
        print(f"  Grid: P={data['grid_capacity_kw']:.1f}kW")

# 对比汇总
print("\n" + "="*80)
print("四、三种优化方法对比汇总")
print("="*80)

print(f"\n{'聚类方法':<15} {'单目标LCC(万)':<15} {'多目标LCC(万)':<15} {'联合优化LCC(万)':<15}")
print("-"*60)

for method in ["hierarchical", "k-means", "dbscan"]:
    s_lcc = single_results.get(method, {}).get('lcc', 0) / 1e4
    solutions = mo_results.get(method, {}).get('solutions', mo_results.get(method, {}).get('pareto_solutions', []))
    m_lcc = min([sol['lcc'] for sol in solutions], default=0) / 1e4
    j_lcc = joint_results.get(method, {}).get('best_lcc', 0) / 1e4
    print(f"{method.upper():<15} {s_lcc:<15.2f} {m_lcc:<15.2f} {j_lcc:<15.2f}")

print("\n" + "="*80)
print("优化完成！所有结果已保存到对应目录。")
print("="*80)
