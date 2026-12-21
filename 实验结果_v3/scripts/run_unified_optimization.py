#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一优化框架运行脚本

提供多种优化模式的快速运行示例
"""

import json
import argparse
import sys
from pathlib import Path

# 导入统一优化框架
from unified_optimizer import (
    UnifiedOptimizer, UnifiedOptimizerConfig, OptimizationMode,
    ScenarioConfig, ObjectiveConfig, create_default_scenarios, create_default_objectives
)


def run_multi_scenario_example():
    """运行多场景联合优化示例"""
    print("="*70)
    print("示例1: 多场景联合优化")
    print("="*70)
    
    # 创建配置
    config = UnifiedOptimizerConfig(
        mode=OptimizationMode.MULTI_SCENARIO,
        population_size=20,
        generations=15,
        robustness_weight=0.1,      # 鲁棒性惩罚权重
        use_worst_case=False,       # 不使用最坏情况优化
        carbon_budget_daily=500,
        use_dynamic_lifespan=True,
        output_dir="results_multi_scenario"
    )
    
    # 添加场景
    scenarios = create_default_scenarios()
    for s in scenarios:
        config.scenarios.append(s)
    
    print("\n场景配置:")
    for s in config.scenarios:
        print(f"  - {s.name}: 权重={s.scenario_weight}, {s.description}")
    
    # 运行优化
    optimizer = UnifiedOptimizer(config)
    result = optimizer.optimize()
    
    print("\n" + "="*70)
    print("优化结果")
    print("="*70)
    print(f"运行时间: {result['runtime']:.2f}秒")
    print(f"最优适应度: {result['fitness']:.2f}")
    print(f"加权LCC: {result['detailed_results']['weighted_lcc']:.2f}万元")
    print(f"LCC方差: {result['detailed_results']['lcc_variance']:.2f}")
    print(f"最坏情况LCC: {result['detailed_results']['worst_lcc']:.2f}万元")
    
    print("\n各场景表现:")
    for sr in result['detailed_results']['scenario_results']:
        print(f"  {sr['scenario']}: LCC={sr['lcc']:.2f}, LER={sr['ler']:.4f}, "
              f"Carbon={sr['carbon']:.2f}")
    
    print("\n最优配置:")
    for ess_type, config in result['best_config'].items():
        if ess_type == "Grid":
            print(f"  {ess_type}: P={config['P']:.2f}kW")
        else:
            print(f"  {ess_type}: E={config['E']:.2f}kWh, P={config['P']:.2f}kW")
    
    return result


def run_multi_objective_example():
    """运行多目标优化示例"""
    print("\n" + "="*70)
    print("示例2: 多目标优化 (NSGA-II)")
    print("="*70)
    
    # 创建配置
    config = UnifiedOptimizerConfig(
        mode=OptimizationMode.MULTI_OBJECTIVE,
        population_size=30,
        generations=20,
        multi_objective_algorithm="NSGA2",
        carbon_budget_daily=500,
        use_dynamic_lifespan=True,
        output_dir="results_multi_objective"
    )
    
    # 添加场景（多目标优化使用第一个场景）
    scenarios = create_default_scenarios()
    config.scenarios.append(scenarios[0])  # 使用Temperate场景
    
    # 添加目标
    objectives = create_default_objectives()
    for obj in objectives:
        config.objectives.append(obj)
    
    print("\n目标配置:")
    for obj in config.objectives:
        print(f"  - {obj.name}: 权重={obj.weight}, 最小化={obj.minimize}")
    
    # 运行优化
    optimizer = UnifiedOptimizer(config)
    result = optimizer.optimize()
    
    print("\n" + "="*70)
    print("优化结果")
    print("="*70)
    print(f"运行时间: {result['runtime']:.2f}秒")
    print(f"帕累托解数量: {len(result['pareto_front'])}")
    
    print("\n帕累托前沿（前5个解）:")
    for i, sol in enumerate(result['pareto_front'][:5]):
        print(f"\n解 {i+1}:")
        objs = sol['objectives']
        print(f"  LCC={objs[0]*1e6:.2f}万元, LER={objs[1]*0.01:.4f}, "
              f"Carbon={objs[2]*100:.2f}吨")
    
    return result


def run_hybrid_example():
    """运行混合模式优化示例"""
    print("\n" + "="*70)
    print("示例3: 混合模式（多场景+多目标）")
    print("="*70)
    
    # 创建配置
    config = UnifiedOptimizerConfig(
        mode=OptimizationMode.HYBRID,
        population_size=25,
        generations=15,
        multi_objective_algorithm="NSGA2",
        carbon_budget_daily=500,
        use_dynamic_lifespan=True,
        output_dir="results_hybrid"
    )
    
    # 添加场景（选择2个代表性场景）
    scenarios = create_default_scenarios()
    config.scenarios.append(scenarios[1])  # Nordic
    config.scenarios.append(scenarios[2])  # Desert
    
    # 添加目标
    objectives = create_default_objectives()
    for obj in objectives:
        config.objectives.append(obj)
    
    print("\n场景配置:")
    for s in config.scenarios:
        print(f"  - {s.name}: 权重={s.scenario_weight}")
    
    print("\n目标配置:")
    for obj in config.objectives:
        print(f"  - {obj.name}")
    
    print("\n总目标数: 场景数×每场景目标数 + 鲁棒性目标 = "
          f"{len(config.scenarios)}×{len(config.objectives)} + 1 = "
          f"{len(config.scenarios) * len(config.objectives) + 1}")
    
    # 运行优化
    optimizer = UnifiedOptimizer(config)
    result = optimizer.optimize()
    
    print("\n" + "="*70)
    print("优化结果")
    print("="*70)
    print(f"运行时间: {result['runtime']:.2f}秒")
    print(f"帕累托解数量: {len(result['pareto_front'])}")
    
    return result


def run_seasonal_scenarios():
    """运行季节性场景优化"""
    print("\n" + "="*70)
    print("示例4: 季节性场景联合优化")
    print("="*70)
    
    # 从配置文件加载
    with open("scenarios_config.json", "r") as f:
        config_data = json.load(f)
    
    # 创建配置
    config = UnifiedOptimizerConfig(
        mode=OptimizationMode.MULTI_SCENARIO,
        population_size=20,
        generations=15,
        robustness_weight=0.15,
        output_dir="results_seasonal"
    )
    
    # 添加季节性场景
    for s_data in config_data["seasonal_scenarios"]:
        scenario = ScenarioConfig(
            name=s_data["name"],
            pv_csv=f"seasonal_data/{s_data['season']}_pv.csv",
            load_csv=f"seasonal_data/{s_data['season']}_load.csv",
            weights={0: 0.4, 1: 0.4, 2: 0.2},
            scenario_weight=s_data["scenario_weight"],
            description=s_data["description"]
        )
        config.scenarios.append(scenario)
    
    print("\n季节性场景:")
    for s in config.scenarios:
        print(f"  - {s.name}: 权重={s.scenario_weight}")
    
    # 运行优化
    optimizer = UnifiedOptimizer(config)
    result = optimizer.optimize()
    
    return result


def compare_optimization_modes():
    """对比不同优化模式"""
    print("\n" + "="*70)
    print("对比实验：单场景 vs 多场景 vs 多目标")
    print("="*70)
    
    results = {}
    
    # 1. 单场景优化（基准）
    print("\n1. 单场景优化（Temperate）")
    config1 = UnifiedOptimizerConfig(
        mode=OptimizationMode.SINGLE_SCENARIO,
        population_size=20,
        generations=10,
        output_dir="results_compare_single"
    )
    scenarios = create_default_scenarios()
    config1.scenarios.append(scenarios[3])  # Temperate
    
    optimizer1 = UnifiedOptimizer(config1)
    results['single'] = optimizer1.optimize()
    
    # 2. 多场景优化
    print("\n2. 多场景优化（4个气候带）")
    config2 = UnifiedOptimizerConfig(
        mode=OptimizationMode.MULTI_SCENARIO,
        population_size=20,
        generations=10,
        robustness_weight=0.1,
        output_dir="results_compare_multi"
    )
    for s in scenarios:
        config2.scenarios.append(s)
    
    optimizer2 = UnifiedOptimizer(config2)
    results['multi_scenario'] = optimizer2.optimize()
    
    # 3. 多目标优化
    print("\n3. 多目标优化（Temperate场景）")
    config3 = UnifiedOptimizerConfig(
        mode=OptimizationMode.MULTI_OBJECTIVE,
        population_size=20,
        generations=10,
        output_dir="results_compare_mo"
    )
    config3.scenarios.append(scenarios[3])
    for obj in create_default_objectives():
        config3.objectives.append(obj)
    
    optimizer3 = UnifiedOptimizer(config3)
    results['multi_objective'] = optimizer3.optimize()
    
    # 对比结果
    print("\n" + "="*70)
    print("对比结果汇总")
    print("="*70)
    
    print("\n单场景优化:")
    print(f"  LCC: {results['single'].get('lcc', 0):.2f}万元")
    print(f"  LER: {results['single'].get('ler', 0):.4f}")
    
    print("\n多场景优化:")
    print(f"  加权LCC: {results['multi_scenario']['detailed_results']['weighted_lcc']:.2f}万元")
    print(f"  LCC方差: {results['multi_scenario']['detailed_results']['lcc_variance']:.2f}")
    print(f"  最坏LCC: {results['multi_scenario']['detailed_results']['worst_lcc']:.2f}万元")
    
    print("\n多目标优化:")
    print(f"  帕累托解数量: {len(results['multi_objective']['pareto_front'])}")
    
    # 保存对比结果
    with open("optimization_comparison.json", "w") as f:
        json.dump({
            "single_scenario": {
                "lcc": results['single'].get('lcc', 0),
                "ler": results['single'].get('ler', 0)
            },
            "multi_scenario": {
                "weighted_lcc": results['multi_scenario']['detailed_results']['weighted_lcc'],
                "lcc_variance": results['multi_scenario']['detailed_results']['lcc_variance'],
                "worst_lcc": results['multi_scenario']['detailed_results']['worst_lcc']
            },
            "multi_objective": {
                "pareto_size": len(results['multi_objective']['pareto_front'])
            }
        }, f, indent=2)
    
    print("\n对比结果已保存: optimization_comparison.json")
    
    return results


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='统一优化框架运行脚本')
    parser.add_argument(
        '--mode', 
        type=str, 
        choices=['multi_scenario', 'multi_objective', 'hybrid', 'seasonal', 'compare', 'all'],
        default='all',
        help='优化模式选择'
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
    print("统一优化框架 - 运行脚本")
    print("="*70)
    print(f"优化模式: {args.mode}")
    print(f"种群大小: {args.population}")
    print(f"迭代代数: {args.generations}")
    print("="*70)
    
    try:
        if args.mode == 'multi_scenario' or args.mode == 'all':
            run_multi_scenario_example()
        
        if args.mode == 'multi_objective' or args.mode == 'all':
            run_multi_objective_example()
        
        if args.mode == 'hybrid' or args.mode == 'all':
            run_hybrid_example()
        
        if args.mode == 'seasonal':
            run_seasonal_scenarios()
        
        if args.mode == 'compare':
            compare_optimization_modes()
        
        print("\n" + "="*70)
        print("所有优化任务完成!")
        print("="*70)
        
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
