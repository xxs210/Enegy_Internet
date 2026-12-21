#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
完整多目标优化 - 使用完整参数运行NSGA-II（所有聚类方法）

警告：这将运行很长时间！
- 每种聚类方法：外层30代 × 30种群 = 900次评估
- 每次评估：内层25代 × 30种群 = 750次迭代
- 每种聚类总计：900 × 750 = 675,000次内层迭代
- 三种聚类总计：约 60-90 分钟（取决于硬件）
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from unified_optimizer import (
    UnifiedOptimizer, UnifiedOptimizerConfig, OptimizationMode,
    ScenarioConfig, ObjectiveConfig
)
from bilevel_solver_v3_aging import run_optimization


def load_clustering_weights():
    """加载聚类权重"""
    with open("clustering_weights.json", "r") as f:
        return json.load(f)


def modify_optimizer_params(use_full_params=True):
    """修改优化器参数"""
    # 读取原文件
    with open("unified_optimizer.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    if use_full_params:
        # 修改为完整参数
        content = content.replace(
            "population_size=5,  # 小种群快速优化",
            "population_size=30,  # 完整参数"
        )
        content = content.replace(
            "generations=3,      # 少代数",
            "generations=25,     # 完整代数"
        )
        print("[OK] 参数已修改为完整模式 (Pop=30, Gen=25)")
    else:
        # 恢复快速参数
        content = content.replace(
            "population_size=30,  # 完整参数",
            "population_size=5,  # 小种群快速优化"
        )
        content = content.replace(
            "generations=25,     # 完整代数",
            "generations=3,      # 少代数"
        )
        print("[OK] 参数已恢复为快速模式 (Pop=5, Gen=3)")
    
    with open("unified_optimizer.py", "w", encoding="utf-8") as f:
        f.write(content)


def run_multi_objective_for_clustering(clustering_name, pv_file, load_file, weights_dict, output_dir):
    """
    为特定聚类方法运行多目标优化
    
    Args:
        clustering_name: 聚类方法名称
        pv_file: PV数据文件
        load_file: 负载数据文件
        weights_dict: 权重字典
        output_dir: 输出目录
    """
    print("\n" + "="*70)
    print(f"多目标优化: {clustering_name}")
    print("="*70)
    print(f"  PV数据: {pv_file}")
    print(f"  负载数据: {load_file}")
    print(f"  权重: {weights_dict}")
    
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
    
    print("\n优化配置:")
    print(f"  算法: NSGA-II")
    print(f"  外层种群: {config.population_size}")
    print(f"  外层代数: {config.generations}")
    print(f"  内层种群: 30 (完整)")
    print(f"  内层代数: 25 (完整)")
    print(f"  目标数: {len(config.objectives)} (LCC, LER, Carbon)")
    
    # 重新导入修改后的模块
    import importlib
    import unified_optimizer
    importlib.reload(unified_optimizer)
    
    # 运行优化
    print(f"\n开始优化 {clustering_name}...")
    start_time = time.time()
    optimizer = unified_optimizer.UnifiedOptimizer(config)
    result = optimizer.optimize()
    runtime = time.time() - start_time
    
    print("\n" + "-"*70)
    print(f"{clustering_name} 优化完成！")
    print("-"*70)
    print(f"运行时间: {runtime:.2f}秒 ({runtime/60:.2f}分钟)")
    print(f"帕累托解数量: {len(result['pareto_front'])}")
    
    # 显示帕累托前沿
    print(f"\n{clustering_name} 帕累托前沿（前5个解）:")
    print("-"*70)
    print(f"{'解':<5} {'LCC(万元)':<15} {'LER(%)':<15} {'Carbon(吨)':<15}")
    print("-"*70)
    
    pareto_solutions = []
    for i, sol in enumerate(result['pareto_front'][:5]):
        objs = sol['objectives']
        lcc = objs[0] * 1e6 / 1e4  # 转换为万元
        ler = objs[1] * 0.01 * 100  # 转换为百分比
        carbon = objs[2] * 100  # 吨
        print(f"{i+1:<5} {lcc:<15.2f} {ler:<15.4f} {carbon:<15.2f}")
        
        pareto_solutions.append({
            "lcc": lcc,
            "ler": ler / 100,
            "carbon": carbon
        })
    
    return {
        "clustering": clustering_name,
        "runtime": runtime,
        "pareto_size": len(result['pareto_front']),
        "pareto_solutions": pareto_solutions
    }


def run_full_multi_objective_all_clustering():
    """运行所有聚类方法的完整多目标优化"""
    print("\n" + "="*70)
    print("完整多目标优化 - 所有聚类方法")
    print("="*70)
    print("\n[!] 警告：这将运行很长时间！")
    print("  - 每种聚类方法:")
    print("    - 外层NSGA-II: 30代 × 30种群 = 900次评估")
    print("    - 内层GA: 25代 × 30种群 = 750次迭代/评估")
    print("    - 总计: 675,000次内层迭代")
    print("    - 预计时间: 20-30分钟/种")
    print("  - 三种聚类总计: 约60-90分钟")
    print("="*70)
    
    weights = load_clustering_weights()
    
    # 定义三种聚类方法
    clustering_methods = [
        ("K-means", "typical_pv_kmeans.csv", "typical_load_kmeans.csv", weights["kmeans"]),
        ("Hierarchical", "typical_pv_hierarchical.csv", "typical_load_hierarchical.csv", weights["hierarchical"]),
        ("DBSCAN", "typical_pv_dbscan.csv", "typical_load_dbscan.csv", weights["dbscan"])
    ]
    
    # 备份原文件
    print("\n备份原文件...")
    with open("unified_optimizer.py", "r", encoding="utf-8") as f:
        original_content = f.read()
    with open("unified_optimizer.py.bak", "w", encoding="utf-8") as f:
        f.write(original_content)
    print("[OK] 备份完成")
    
    # 修改为完整参数
    print("\n修改优化器参数...")
    modify_optimizer_params(use_full_params=True)
    
    all_results = {}
    total_start_time = time.time()
    
    try:
        # 顺序运行三种聚类方法
        for i, (clustering_name, pv_file, load_file, method_weights) in enumerate(clustering_methods, 1):
            print(f"\n\n{'='*70}")
            print(f"进度: {i}/3 - {clustering_name}")
            print(f"{'='*70}")
            
            # 转换权重格式
            weights_dict = {int(k): v for k, v in method_weights.items()}
            
            # 运行多目标优化
            result = run_multi_objective_for_clustering(
                clustering_name=clustering_name,
                pv_file=pv_file,
                load_file=load_file,
                weights_dict=weights_dict,
                output_dir=f"results_multi_objective_full/{clustering_name.lower()}"
            )
            
            all_results[clustering_name] = result
            
            # 保存中间结果
            with open("results_multi_objective_full/progress.json", "w") as f:
                json.dump({
                    "completed": list(all_results.keys()),
                    "remaining": [m[0] for m in clustering_methods[i:]],
                    "results": all_results
                }, f, indent=2)
        
        # 总运行时间
        total_runtime = time.time() - total_start_time
        
        # 汇总报告
        print("\n\n" + "="*70)
        print("所有聚类方法优化完成！")
        print("="*70)
        print(f"\n总运行时间: {total_runtime:.2f}秒 ({total_runtime/60:.2f}分钟)")
        print(f"\n{'='*70}")
        print("三种聚类方法对比汇总")
        print(f"{'='*70}")
        print(f"\n{'聚类方法':<15} {'运行时间(分)':<15} {'帕累托解数':<15}")
        print("-"*70)
        
        for clustering_name, result in all_results.items():
            print(f"{clustering_name:<15} {result['runtime']/60:<15.2f} {result['pareto_size']:<15}")
        
        # 保存完整报告
        final_report = {
            "mode": "multi_objective_full_all_clustering",
            "total_runtime": total_runtime,
            "clustering_methods": all_results,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
        with open("results_multi_objective_full/final_report.json", "w") as f:
            json.dump(final_report, f, indent=2)
        
        print(f"\n[OK] 完整报告已保存: results_multi_objective_full/final_report.json")
        
    except KeyboardInterrupt:
        print("\n\n[!] 用户中断运行")
        print("已保存的进度:")
        for name in all_results.keys():
            print(f"  - {name}")
        
    finally:
        # 恢复原文件
        print("\n恢复原文件...")
        with open("unified_optimizer.py.bak", "r", encoding="utf-8") as f:
            original_content = f.read()
        with open("unified_optimizer.py", "w", encoding="utf-8") as f:
            f.write(original_content)
        print("[OK] 已恢复原文件")


if __name__ == "__main__":
    run_full_multi_objective_all_clustering()
