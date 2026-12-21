#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多目标优化 - 单聚类方法运行
使用方法: python run_mo_single_clustering.py <clustering_name>
示例: python run_mo_single_clustering.py Hierarchical
"""

import json
import sys
import time
import argparse
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))


def load_clustering_weights():
    """加载聚类权重"""
    with open("clustering_weights.json", "r") as f:
        return json.load(f)


def run_mo(clustering_name, use_full_params=False):
    """运行单聚类方法的多目标优化"""
    
    # 聚类方法配置
    clustering_configs = {
        "K-means": {
            "pv": "typical_pv_kmeans.csv",
            "load": "typical_load_kmeans.csv",
            "key": "kmeans"
        },
        "Hierarchical": {
            "pv": "typical_pv_hierarchical.csv",
            "load": "typical_load_hierarchical.csv",
            "key": "hierarchical"
        },
        "DBSCAN": {
            "pv": "typical_pv_dbscan.csv",
            "load": "typical_load_dbscan.csv",
            "key": "dbscan"
        }
    }
    
    if clustering_name not in clustering_configs:
        print(f"错误: 未知的聚类方法 '{clustering_name}'")
        print(f"可选: {list(clustering_configs.keys())}")
        return False
    
    config_info = clustering_configs[clustering_name]
    
    print("="*70)
    print(f"多目标优化: {clustering_name}")
    print("="*70)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 加载权重
    weights = load_clustering_weights()
    method_weights = {int(k): v for k, v in weights[config_info["key"]].items()}
    
    # 设置参数
    if use_full_params:
        outer_pop, outer_gen = 30, 20
        inner_pop, inner_gen = 30, 25
        param_desc = "完整参数"
    else:
        outer_pop, outer_gen = 20, 15
        inner_pop, inner_gen = 15, 10
        param_desc = "中等参数"
    
    print(f"\n参数设置: {param_desc}")
    print(f"  外层NSGA-II: Pop={outer_pop}, Gen={outer_gen}")
    print(f"  内层GA: Pop={inner_pop}, Gen={inner_gen}")
    print(f"  预计时间: 20-40分钟")
    
    # 修改 unified_optimizer.py 参数
    print("\n修改优化器参数...")
    with open("unified_optimizer.py", "r", encoding="utf-8") as f:
        content = f.read()
    
    # 备份
    with open("unified_optimizer.py.bak", "w", encoding="utf-8") as f:
        f.write(content)
    
    # 修改参数
    content = content.replace(
        "population_size=5,  # 小种群快速优化",
        f"population_size={inner_pop},  # 修改参数"
    )
    content = content.replace(
        "generations=3,      # 少代数",
        f"generations={inner_gen},     # 修改代数"
    )
    
    with open("unified_optimizer.py", "w", encoding="utf-8") as f:
        f.write(content)
    print("[OK] 参数修改完成")
    
    try:
        # 导入模块
        print("\n导入优化模块...")
        from unified_optimizer import (
            UnifiedOptimizer, UnifiedOptimizerConfig, OptimizationMode,
            ScenarioConfig, ObjectiveConfig
        )
        print("[OK] 模块导入完成")
        
        # 创建配置
        print("\n创建优化配置...")
        config = UnifiedOptimizerConfig(
            mode=OptimizationMode.MULTI_OBJECTIVE,
            population_size=outer_pop,
            generations=outer_gen,
            multi_objective_algorithm="NSGA2",
            carbon_budget_daily=500,
            use_dynamic_lifespan=True,
            output_dir=f"results_mo_{clustering_name.lower()}"
        )
        
        scenario = ScenarioConfig(
            name=f"MO_{clustering_name}",
            pv_csv=config_info["pv"],
            load_csv=config_info["load"],
            weights=method_weights,
            scenario_weight=1.0,
            description=f"多目标优化 - {clustering_name}"
        )
        config.scenarios.append(scenario)
        
        objectives = [
            ObjectiveConfig(name="LCC", weight=1.0, minimize=True),
            ObjectiveConfig(name="LER", weight=1.0, minimize=True),
            ObjectiveConfig(name="Carbon", weight=1.0, minimize=True)
        ]
        for obj in objectives:
            config.objectives.append(obj)
        
        print(f"[OK] 配置完成")
        print(f"  数据: {config_info['pv']}, {config_info['load']}")
        print(f"  权重: {method_weights}")
        
        # 运行优化
        print("\n" + "="*70)
        print("开始优化...")
        print("="*70)
        
        start_time = time.time()
        optimizer = UnifiedOptimizer(config)
        result = optimizer.optimize()
        runtime = time.time() - start_time
        
        print("\n" + "="*70)
        print("优化完成!")
        print("="*70)
        print(f"运行时间: {runtime:.2f}秒 ({runtime/60:.2f}分钟)")
        print(f"帕累托解数量: {len(result['pareto_front'])}")
        
        # 显示帕累托前沿
        print("\n帕累托前沿 (前5个解):")
        print("-"*70)
        print(f"{'解':<5} {'LCC(万元)':<15} {'LER(%)':<15} {'Carbon(吨)':<15}")
        print("-"*70)
        
        for i, sol in enumerate(result['pareto_front'][:5]):
            objs = sol['objectives']
            lcc = objs[0] * 1e6 / 1e4
            ler = objs[1] * 0.01 * 100
            carbon = objs[2] * 100
            print(f"{i+1:<5} {lcc:<15.2f} {ler:<15.4f} {carbon:<15.2f}")
        
        # 保存结果
        output_data = {
            "clustering": clustering_name,
            "params": {
                "outer_pop": outer_pop,
                "outer_gen": outer_gen,
                "inner_pop": inner_pop,
                "inner_gen": inner_gen
            },
            "runtime": runtime,
            "pareto_size": len(result['pareto_front']),
            "pareto_front": [
                {
                    "lcc": sol['objectives'][0] * 1e6,
                    "ler": sol['objectives'][1] * 0.01,
                    "carbon": sol['objectives'][2] * 100
                }
                for sol in result['pareto_front'][:10]
            ],
            "timestamp": datetime.now().isoformat()
        }
        
        output_file = f"results_mo_{clustering_name.lower()}/mo_result.json"
        with open(output_file, "w") as f:
            json.dump(output_data, f, indent=2)
        
        print(f"\n[OK] 结果已保存: {output_file}")
        print(f"结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        return True
        
    except KeyboardInterrupt:
        print("\n[!] 用户中断")
        return False
    except Exception as e:
        print(f"\n[!] 错误: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # 恢复原文件
        print("\n恢复原文件...")
        with open("unified_optimizer.py.bak", "r", encoding="utf-8") as f:
            original = f.read()
        with open("unified_optimizer.py", "w", encoding="utf-8") as f:
            f.write(original)
        print("[OK] 已恢复")


def main():
    parser = argparse.ArgumentParser(description='运行单聚类方法的多目标优化')
    parser.add_argument('clustering', type=str, 
                       choices=['K-means', 'Hierarchical', 'DBSCAN'],
                       help='聚类方法名称')
    parser.add_argument('--full', action='store_true',
                       help='使用完整参数 (Pop=30, Gen=25)')
    
    args = parser.parse_args()
    
    success = run_mo(args.clustering, use_full_params=args.full)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
