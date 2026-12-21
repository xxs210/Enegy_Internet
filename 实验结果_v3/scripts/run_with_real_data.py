#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
使用真实数据运行统一优化框架

数据来源：实验结果_v3 文件夹中的 hierarchical 聚类结果
"""

import json
import sys
from pathlib import Path

# 导入统一优化框架
from unified_optimizer import (
    UnifiedOptimizer, UnifiedOptimizerConfig, OptimizationMode,
    ScenarioConfig, ObjectiveConfig
)


def load_clustering_weights():
    """加载聚类权重"""
    with open("clustering_weights.json", "r") as f:
        return json.load(f)


def create_real_data_scenarios():
    """创建基于真实数据的场景配置"""
    weights = load_clustering_weights()
    
    scenarios = []
    
    # 使用 hierarchical 聚类数据（3个典型日）
    hierarchical_weights = weights["hierarchical"]
    
    # 场景1: 基于 hierarchical 聚类的真实数据
    scenario = ScenarioConfig(
        name="Real_Data_Hierarchical",
        pv_csv="typical_pv_hierarchical.csv",
        load_csv="typical_load_hierarchical.csv",
        weights={
            0: hierarchical_weights["0"],
            1: hierarchical_weights["1"],
            2: hierarchical_weights["2"]
        },
        scenario_weight=1.0,  # 单场景权重为1
        description="基于真实数据的层次聚类典型日"
    )
    scenarios.append(scenario)
    
    return scenarios


def run_single_scenario_real_data():
    """使用真实数据运行单场景优化"""
    print("="*70)
    print("使用真实数据运行单场景优化")
    print("="*70)
    print("\n数据来源:")
    print("  - PV数据: typical_pv_hierarchical.csv")
    print("  - 负载数据: typical_load_hierarchical.csv")
    print("  - 权重配置: clustering_weights.json")
    
    # 创建配置
    config = UnifiedOptimizerConfig(
        mode=OptimizationMode.SINGLE_SCENARIO,
        population_size=20,
        generations=15,
        carbon_budget_daily=500,
        use_dynamic_lifespan=True,
        output_dir="results_real_data_single"
    )
    
    # 添加真实数据场景
    scenarios = create_real_data_scenarios()
    for s in scenarios:
        config.scenarios.append(s)
    
    print(f"\n场景配置:")
    for s in config.scenarios:
        print(f"  - {s.name}")
        print(f"    权重: {s.weights}")
        print(f"    描述: {s.description}")
    
    # 运行优化
    print("\n开始优化...")
    optimizer = UnifiedOptimizer(config)
    result = optimizer.optimize()
    
    # 输出结果
    print("\n" + "="*70)
    print("优化结果")
    print("="*70)
    print(f"运行时间: {result['runtime']:.2f}秒")
    print(f"最优适应度: {result['fitness']:.2f}")
    print(f"LCC: {result.get('lcc', 0)/1e6:.2f}万元")
    print(f"LER: {result.get('ler', 0):.4f}")
    
    print("\n最优储能配置:")
    for ess_type, cfg in result['best_config'].items():
        if ess_type == "Grid":
            print(f"  {ess_type}: P={cfg['P']:.2f}kW")
        else:
            print(f"  {ess_type}: E={cfg['E']:.2f}kWh, P={cfg['P']:.2f}kW")
    
    print(f"\n结果已保存到: {config.output_dir}/")
    
    return result


def run_multi_objective_real_data():
    """使用真实数据运行多目标优化"""
    print("\n" + "="*70)
    print("使用真实数据运行多目标优化 (NSGA-II)")
    print("="*70)
    
    # 创建配置
    config = UnifiedOptimizerConfig(
        mode=OptimizationMode.MULTI_OBJECTIVE,
        population_size=25,
        generations=20,
        multi_objective_algorithm="NSGA2",
        carbon_budget_daily=500,
        use_dynamic_lifespan=True,
        output_dir="results_real_data_mo"
    )
    
    # 添加场景
    scenarios = create_real_data_scenarios()
    for s in scenarios:
        config.scenarios.append(s)
    
    # 添加目标
    objectives = [
        ObjectiveConfig(name="LCC", weight=1.0, minimize=True),
        ObjectiveConfig(name="LER", weight=1.0, minimize=True),
        ObjectiveConfig(name="Carbon", weight=1.0, minimize=True)
    ]
    for obj in objectives:
        config.objectives.append(obj)
    
    print("\n目标配置:")
    for obj in config.objectives:
        print(f"  - {obj.name}: 权重={obj.weight}, 最小化={obj.minimize}")
    
    # 运行优化
    print("\n开始优化...")
    optimizer = UnifiedOptimizer(config)
    result = optimizer.optimize()
    
    # 输出结果
    print("\n" + "="*70)
    print("优化结果")
    print("="*70)
    print(f"运行时间: {result['runtime']:.2f}秒")
    print(f"帕累托解数量: {len(result['pareto_front'])}")
    
    print("\n帕累托前沿（前5个解）:")
    for i, sol in enumerate(result['pareto_front'][:5]):
        objs = sol['objectives']
        print(f"\n解 {i+1}:")
        print(f"  LCC={objs[0]*1e6:.2f}万元")
        print(f"  LER={objs[1]*0.01:.4f}")
        print(f"  Carbon={objs[2]*100:.2f}吨")
    
    print(f"\n结果已保存到: {config.output_dir}/")
    
    return result


def run_comparison_real_data():
    """使用真实数据对比不同聚类方法"""
    print("\n" + "="*70)
    print("对比不同聚类方法的效果")
    print("="*70)
    
    weights = load_clustering_weights()
    results = {}
    
    clustering_methods = [
        ("K-means", "typical_pv_kmeans.csv", "typical_load_kmeans.csv", weights["kmeans"]),
        ("Hierarchical", "typical_pv_hierarchical.csv", "typical_load_hierarchical.csv", weights["hierarchical"]),
        ("DBSCAN", "typical_pv_dbscan.csv", "typical_load_dbscan.csv", weights["dbscan"])
    ]
    
    for method_name, pv_file, load_file, method_weights in clustering_methods:
        print(f"\n{'='*70}")
        print(f"运行 {method_name} 聚类优化")
        print(f"{'='*70}")
        
        # 创建配置
        config = UnifiedOptimizerConfig(
            mode=OptimizationMode.SINGLE_SCENARIO,
            population_size=15,
            generations=10,
            carbon_budget_daily=500,
            use_dynamic_lifespan=True,
            output_dir=f"results_real_data_{method_name.lower()}"
        )
        
        # 创建场景
        scenario = ScenarioConfig(
            name=f"Real_Data_{method_name}",
            pv_csv=pv_file,
            load_csv=load_file,
            weights={int(k): v for k, v in method_weights.items()},
            scenario_weight=1.0,
            description=f"基于真实数据的{method_name}聚类"
        )
        config.scenarios.append(scenario)
        
        print(f"  PV数据: {pv_file}")
        print(f"  负载数据: {load_file}")
        print(f"  权重: {method_weights}")
        
        # 运行优化
        optimizer = UnifiedOptimizer(config)
        result = optimizer.optimize()
        results[method_name] = result
        
        print(f"\n  LCC: {result.get('lcc', 0)/1e6:.2f}万元")
        print(f"  LER: {result.get('ler', 0):.4f}")
        print(f"  运行时间: {result['runtime']:.2f}秒")
    
    # 对比结果
    print("\n" + "="*70)
    print("对比结果汇总")
    print("="*70)
    
    print("\n{:<15} {:<15} {:<15} {:<15}".format("聚类方法", "LCC(万元)", "LER", "运行时间(秒)"))
    print("-"*60)
    for method_name, result in results.items():
        lcc = result.get('lcc', 0) / 1e6
        ler = result.get('ler', 0)
        runtime = result['runtime']
        print(f"{method_name:<15} {lcc:<15.2f} {ler:<15.4f} {runtime:<15.2f}")
    
    # 找出最优方法
    best_method = min(results.items(), key=lambda x: x[1].get('lcc', float('inf')))
    print(f"\n最优方法: {best_method[0]}")
    print(f"  LCC: {best_method[1].get('lcc', 0)/1e6:.2f}万元")
    
    # 保存对比结果
    comparison = {
        method: {
            "lcc": result.get('lcc', 0),
            "ler": result.get('ler', 0),
            "runtime": result['runtime']
        }
        for method, result in results.items()
    }
    
    with open("clustering_comparison_real_data.json", "w") as f:
        json.dump(comparison, f, indent=2)
    
    print(f"\n对比结果已保存: clustering_comparison_real_data.json")
    
    return results


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='使用真实数据运行统一优化框架')
    parser.add_argument(
        '--mode',
        type=str,
        choices=['single', 'multi_objective', 'comparison', 'all'],
        default='all',
        help='运行模式'
    )
    parser.add_argument(
        '--population',
        type=int,
        default=20,
        help='种群大小'
    )
    parser.add_argument(
        '--generations',
        type=int,
        default=15,
        help='迭代代数'
    )
    
    args = parser.parse_args()
    
    print("="*70)
    print("统一优化框架 - 使用真实数据")
    print("="*70)
    print(f"运行模式: {args.mode}")
    print(f"种群大小: {args.population}")
    print(f"迭代代数: {args.generations}")
    print("="*70)
    
    # 检查数据文件是否存在
    required_files = [
        "typical_pv_hierarchical.csv",
        "typical_load_hierarchical.csv",
        "clustering_weights.json"
    ]
    
    for f in required_files:
        if not Path(f).exists():
            print(f"\n错误: 找不到数据文件 {f}")
            print("请确保在实验结果_v3目录下运行此脚本")
            sys.exit(1)
    
    print("\n[OK] 所有数据文件已找到")
    
    try:
        if args.mode == 'single' or args.mode == 'all':
            run_single_scenario_real_data()
        
        if args.mode == 'multi_objective' or args.mode == 'all':
            run_multi_objective_real_data()
        
        if args.mode == 'comparison':
            run_comparison_real_data()
        
        print("\n" + "="*70)
        print("所有任务完成!")
        print("="*70)
        
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
