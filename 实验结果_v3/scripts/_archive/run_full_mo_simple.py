#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
完整多目标优化 - 简化版本（所有聚类方法）
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

# 先修改优化器参数
print("修改优化器参数...")
with open("unified_optimizer.py", "r", encoding="utf-8") as f:
    content = f.read()

# 备份
with open("unified_optimizer.py.bak", "w", encoding="utf-8") as f:
    f.write(content)

# 修改为完整参数
content = content.replace(
    "population_size=5,  # 小种群快速优化",
    "population_size=30,  # 完整参数"
)
content = content.replace(
    "generations=3,      # 少代数",
    "generations=25,     # 完整代数"
)

with open("unified_optimizer.py", "w", encoding="utf-8") as f:
    f.write(content)

print("[OK] 参数已修改")

# 现在导入模块
from unified_optimizer import (
    UnifiedOptimizer, UnifiedOptimizerConfig, OptimizationMode,
    ScenarioConfig, ObjectiveConfig
)


def load_clustering_weights():
    """加载聚类权重"""
    with open("clustering_weights.json", "r") as f:
        return json.load(f)


def run_multi_objective(clustering_name, pv_file, load_file, weights_dict, output_dir):
    """运行多目标优化"""
    print("\n" + "="*70)
    print(f"多目标优化: {clustering_name}")
    print("="*70)
    
    # 创建配置
    config = UnifiedOptimizerConfig(
        mode=OptimizationMode.MULTI_OBJECTIVE,
        population_size=30,
        generations=20,
        multi_objective_algorithm="NSGA2",
        carbon_budget_daily=500,
        use_dynamic_lifespan=True,
        output_dir=output_dir
    )
    
    # 添加场景
    scenario = ScenarioConfig(
        name=f"MO_{clustering_name}",
        pv_csv=pv_file,
        load_csv=load_file,
        weights=weights_dict,
        scenario_weight=1.0,
        description=f"多目标优化 - {clustering_name}"
    )
    config.scenarios.append(scenario)
    
    # 添加目标
    objectives = [
        ObjectiveConfig(name="LCC", weight=1.0, minimize=True),
        ObjectiveConfig(name="LER", weight=1.0, minimize=True),
        ObjectiveConfig(name="Carbon", weight=1.0, minimize=True)
    ]
    for obj in objectives:
        config.objectives.append(obj)
    
    print(f"  PV: {pv_file}")
    print(f"  Load: {load_file}")
    print(f"  外层: Pop={config.population_size}, Gen={config.generations}")
    print(f"  内层: Pop=30, Gen=25 (完整)")
    
    # 运行优化
    print(f"\n开始优化 {clustering_name}...")
    start_time = time.time()
    optimizer = UnifiedOptimizer(config)
    result = optimizer.optimize()
    runtime = time.time() - start_time
    
    print(f"\n[OK] {clustering_name} 完成!")
    print(f"  运行时间: {runtime:.2f}秒 ({runtime/60:.2f}分钟)")
    print(f"  帕累托解: {len(result['pareto_front'])}")
    
    # 显示前3个解
    print(f"\n帕累托前沿 (前3):")
    print(f"{'解':<5} {'LCC(万元)':<15} {'LER(%)':<15} {'Carbon(吨)':<15}")
    print("-"*60)
    for i, sol in enumerate(result['pareto_front'][:3]):
        objs = sol['objectives']
        lcc = objs[0] * 1e6 / 1e4
        ler = objs[1] * 0.01 * 100
        carbon = objs[2] * 100
        print(f"{i+1:<5} {lcc:<15.2f} {ler:<15.4f} {carbon:<15.2f}")
    
    return {
        "clustering": clustering_name,
        "runtime": runtime,
        "pareto_size": len(result['pareto_front'])
    }


def main():
    print("="*70)
    print("完整多目标优化 - 所有聚类方法")
    print("="*70)
    print("\n[!] 警告：这将运行很长时间 (约60-90分钟)!")
    print("="*70)
    
    weights = load_clustering_weights()
    
    clustering_methods = [
        ("K-means", "typical_pv_kmeans.csv", "typical_load_kmeans.csv", weights["kmeans"]),
        ("Hierarchical", "typical_pv_hierarchical.csv", "typical_load_hierarchical.csv", weights["hierarchical"]),
        ("DBSCAN", "typical_pv_dbscan.csv", "typical_load_dbscan.csv", weights["dbscan"])
    ]
    
    all_results = {}
    total_start = time.time()
    
    try:
        for i, (name, pv, load, w) in enumerate(clustering_methods, 1):
            print(f"\n\n{'='*70}")
            print(f"进度: {i}/3 - {name}")
            print(f"{'='*70}")
            
            w_dict = {int(k): v for k, v in w.items()}
            out_dir = f"results_multi_objective_full/{name.lower()}"
            
            result = run_multi_objective(name, pv, load, w_dict, out_dir)
            all_results[name] = result
            
        # 汇总
        total_time = time.time() - total_start
        print("\n\n" + "="*70)
        print("所有优化完成!")
        print("="*70)
        print(f"\n总时间: {total_time/60:.2f}分钟")
        print(f"\n{'方法':<15} {'时间(分)':<15} {'帕累托解数':<15}")
        print("-"*60)
        for name, r in all_results.items():
            print(f"{name:<15} {r['runtime']/60:<15.2f} {r['pareto_size']:<15}")
        
        # 保存报告
        report = {
            "total_time": total_time,
            "results": all_results
        }
        with open("results_multi_objective_full/final_report.json", "w") as f:
            json.dump(report, f, indent=2)
        print("\n[OK] 报告已保存")
        
    except KeyboardInterrupt:
        print("\n\n[!] 用户中断")
    finally:
        # 恢复原文件
        print("\n恢复原文件...")
        with open("unified_optimizer.py.bak", "r", encoding="utf-8") as f:
            orig = f.read()
        with open("unified_optimizer.py", "w", encoding="utf-8") as f:
            f.write(orig)
        print("[OK] 已恢复")


if __name__ == "__main__":
    main()
