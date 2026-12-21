#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
综合测试脚本
1. 多目标优化（NSGA-II）
2. 对比不同聚类方法（K-means、Hierarchical、DBSCAN）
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


def run_multi_objective_optimization():
    """运行多目标优化"""
    print("\n" + "="*70)
    print("任务1: 多目标优化 (NSGA-II)")
    print("="*70)
    
    weights = load_clustering_weights()
    hierarchical_weights = weights["hierarchical"]
    
    # 创建配置
    config = UnifiedOptimizerConfig(
        mode=OptimizationMode.MULTI_OBJECTIVE,
        population_size=30,
        generations=20,
        multi_objective_algorithm="NSGA2",
        carbon_budget_daily=500,
        use_dynamic_lifespan=True,
        output_dir="results_multi_objective_real"
    )
    
    # 添加场景
    scenario = ScenarioConfig(
        name="Real_Data_MO",
        pv_csv="typical_pv_hierarchical.csv",
        load_csv="typical_load_hierarchical.csv",
        weights={
            0: hierarchical_weights["0"],
            1: hierarchical_weights["1"],
            2: hierarchical_weights["2"]
        },
        scenario_weight=1.0,
        description="多目标优化 - 真实数据"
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
    print(f"  种群大小: {config.population_size}")
    print(f"  迭代代数: {config.generations}")
    print(f"  目标数: {len(config.objectives)} (LCC, LER, Carbon)")
    
    # 运行优化
    start_time = time.time()
    optimizer = UnifiedOptimizer(config)
    result = optimizer.optimize()
    runtime = time.time() - start_time
    
    print("\n" + "="*70)
    print("多目标优化结果")
    print("="*70)
    print(f"运行时间: {runtime:.2f}秒")
    print(f"帕累托解数量: {len(result['pareto_front'])}")
    
    # 显示帕累托前沿
    print("\n帕累托前沿（前10个解）:")
    print("-"*70)
    print(f"{'解':<5} {'LCC(万元)':<15} {'LER(%)':<15} {'Carbon(吨)':<15}")
    print("-"*70)
    
    for i, sol in enumerate(result['pareto_front'][:10]):
        objs = sol['objectives']
        lcc = objs[0] * 1e6 / 1e4  # 转换为万元
        ler = objs[1] * 0.01 * 100  # 转换为百分比
        carbon = objs[2] * 100  # 吨
        print(f"{i+1:<5} {lcc:<15.2f} {ler:<15.4f} {carbon:<15.2f}")
    
    # 保存详细结果
    mo_result = {
        "mode": "multi_objective",
        "runtime": runtime,
        "pareto_size": len(result['pareto_front']),
        "pareto_front": [
            {
                "lcc": sol['objectives'][0] * 1e6,
                "ler": sol['objectives'][1] * 0.01,
                "carbon": sol['objectives'][2] * 100,
                "config": sol['config']
            }
            for sol in result['pareto_front'][:20]  # 只保存前20个
        ]
    }
    
    with open("results_multi_objective_real/mo_summary.json", "w") as f:
        json.dump(mo_result, f, indent=2)
    
    print(f"\n结果已保存: results_multi_objective_real/")
    
    return result


def run_clustering_comparison():
    """对比不同聚类方法"""
    print("\n" + "="*70)
    print("任务2: 对比不同聚类方法")
    print("="*70)
    
    weights = load_clustering_weights()
    
    clustering_methods = [
        ("K-means", "typical_pv_kmeans.csv", "typical_load_kmeans.csv", weights["kmeans"]),
        ("Hierarchical", "typical_pv_hierarchical.csv", "typical_load_hierarchical.csv", weights["hierarchical"]),
        ("DBSCAN", "typical_pv_dbscan.csv", "typical_load_dbscan.csv", weights["dbscan"])
    ]
    
    results = {}
    
    for method_name, pv_file, load_file, method_weights in clustering_methods:
        print(f"\n{'='*70}")
        print(f"运行 {method_name} 聚类优化")
        print(f"{'='*70}")
        
        print(f"  PV数据: {pv_file}")
        print(f"  负载数据: {load_file}")
        print(f"  权重: {method_weights}")
        
        start_time = time.time()
        
        # 运行优化
        result = run_optimization(
            method_name=f"Real_Data_{method_name}",
            pv_csv=pv_file,
            load_csv=load_file,
            weights=method_weights,
            output_dir=f"results_clustering_comparison",
            population_size=20,
            generations=15,
            carbon_budget_daily=500,
            use_dynamic_lifespan=True
        )
        
        runtime = time.time() - start_time
        
        results[method_name] = {
            "lcc": result["lcc"],
            "ler": result["weighted_ler"],
            "carbon": result["cost_breakdown"]["annual_carbon_tons"],
            "runtime": runtime,
            "config": {
                "e_cap": result["e_cap"],
                "p_cap": result["p_cap"],
                "p_grid_max": result["p_grid_max"]
            }
        }
        
        print(f"\n  结果:")
        print(f"    LCC: {result['lcc']/1e6:.2f}万元")
        print(f"    LER: {result['weighted_ler']:.4f}")
        print(f"    Carbon: {result['cost_breakdown']['annual_carbon_tons']:.2f}吨")
        print(f"    运行时间: {runtime:.2f}秒")
    
    # 对比汇总
    print("\n" + "="*70)
    print("聚类方法对比汇总")
    print("="*70)
    print(f"\n{'方法':<15} {'LCC(万元)':<15} {'LER(%)':<15} {'Carbon(吨)':<15} {'时间(秒)':<15}")
    print("-"*75)
    
    for method_name, result in results.items():
        print(f"{method_name:<15} {result['lcc']/1e6:<15.2f} {result['ler']*100:<15.4f} "
              f"{result['carbon']:<15.2f} {result['runtime']:<15.2f}")
    
    # 找出最优方法
    best_method = min(results.items(), key=lambda x: x[1]["lcc"])
    print(f"\n最优方法: {best_method[0]} (LCC最低)")
    
    # 保存对比结果
    with open("clustering_comparison_summary.json", "w") as f:
        json.dump(results, f, indent=2, default=str)
    
    print(f"\n对比结果已保存: clustering_comparison_summary.json")
    
    return results


def generate_final_report(mo_result, clustering_results):
    """生成最终报告"""
    print("\n" + "="*70)
    print("最终综合报告")
    print("="*70)
    
    report = {
        "test_time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "multi_objective": {
            "pareto_size": len(mo_result['pareto_front']),
            "best_lcc": min(sol['objectives'][0] * 1e6 for sol in mo_result['pareto_front']),
            "best_ler": min(sol['objectives'][1] * 0.01 for sol in mo_result['pareto_front']),
            "best_carbon": min(sol['objectives'][2] * 100 for sol in mo_result['pareto_front'])
        },
        "clustering_comparison": {
            method: {
                "lcc": result["lcc"],
                "ler": result["ler"],
                "carbon": result["carbon"],
                "runtime": result["runtime"]
            }
            for method, result in clustering_results.items()
        }
    }
    
    with open("comprehensive_test_report.json", "w") as f:
        json.dump(report, f, indent=2)
    
    print("\n多目标优化:")
    print(f"  帕累托解数量: {report['multi_objective']['pareto_size']}")
    print(f"  最优LCC: {report['multi_objective']['best_lcc']/1e6:.2f}万元")
    print(f"  最优LER: {report['multi_objective']['best_ler']:.4f}")
    print(f"  最优Carbon: {report['multi_objective']['best_carbon']:.2f}吨")
    
    print("\n聚类方法对比:")
    for method, result in report['clustering_comparison'].items():
        print(f"  {method}: LCC={result['lcc']/1e6:.2f}万元, LER={result['ler']:.4f}")
    
    print(f"\n完整报告已保存: comprehensive_test_report.json")
    
    return report


def main():
    """主函数"""
    print("="*70)
    print("综合测试 - 多目标优化 + 聚类方法对比")
    print("="*70)
    print("\n测试内容:")
    print("  1. 多目标优化 (NSGA-II) - 优化LCC、LER、Carbon")
    print("  2. 对比三种聚类方法 (K-means、Hierarchical、DBSCAN)")
    print("="*70)
    
    total_start = time.time()
    
    try:
        # 任务1: 多目标优化
        mo_result = run_multi_objective_optimization()
        
        # 任务2: 聚类方法对比
        clustering_results = run_clustering_comparison()
        
        # 生成最终报告
        report = generate_final_report(mo_result, clustering_results)
        
        total_time = time.time() - total_start
        
        print("\n" + "="*70)
        print("所有测试完成!")
        print("="*70)
        print(f"总运行时间: {total_time:.2f}秒 ({total_time/60:.2f}分钟)")
        print("\n生成的文件:")
        print("  - results_multi_objective_real/ (多目标优化结果)")
        print("  - results_clustering_comparison/ (聚类对比结果)")
        print("  - clustering_comparison_summary.json (对比汇总)")
        print("  - comprehensive_test_report.json (综合报告)")
        
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
