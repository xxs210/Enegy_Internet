#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
聚类方法对比 - 单独运行
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from bilevel_solver_v3_aging import run_optimization


def load_clustering_weights():
    """加载聚类权重"""
    with open("clustering_weights.json", "r") as f:
        return json.load(f)


def main():
    print("="*70)
    print("聚类方法对比测试")
    print("="*70)
    
    weights = load_clustering_weights()
    
    clustering_methods = [
        ("K-means", "typical_pv_kmeans.csv", "typical_load_kmeans.csv", weights["kmeans"]),
        ("Hierarchical", "typical_pv_hierarchical.csv", "typical_load_hierarchical.csv", weights["hierarchical"]),
        ("DBSCAN", "typical_pv_dbscan.csv", "typical_load_dbscan.csv", weights["dbscan"])
    ]
    
    results = {}
    total_start = time.time()
    
    for method_name, pv_file, load_file, method_weights in clustering_methods:
        print(f"\n{'='*70}")
        print(f"运行 {method_name} 聚类优化")
        print(f"{'='*70}")
        
        print(f"  PV数据: {pv_file}")
        print(f"  负载数据: {load_file}")
        print(f"  权重: {method_weights}")
        
        start_time = time.time()
        
        try:
            # 运行优化
            result = run_optimization(
                method_name=f"Comparison_{method_name}",
                pv_csv=pv_file,
                load_csv=load_file,
                weights=method_weights,
                output_dir=f"results_clustering_only",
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
                "e_cap": result["e_cap"],
                "p_cap": result["p_cap"],
                "p_grid_max": result["p_grid_max"]
            }
            
            print(f"\n  ✓ 成功!")
            print(f"    LCC: {result['lcc']/1e6:.2f}万元")
            print(f"    LER: {result['weighted_ler']:.4f}")
            print(f"    Carbon: {result['cost_breakdown']['annual_carbon_tons']:.2f}吨")
            print(f"    运行时间: {runtime:.2f}秒")
            
        except Exception as e:
            print(f"\n  ✗ 失败: {e}")
            results[method_name] = {"error": str(e)}
    
    # 对比汇总
    print("\n" + "="*70)
    print("聚类方法对比汇总")
    print("="*70)
    
    print(f"\n{'方法':<15} {'LCC(万元)':<15} {'LER(%)':<15} {'Carbon(吨)':<15} {'时间(秒)':<15}")
    print("-"*75)
    
    for method_name, result in results.items():
        if "error" not in result:
            print(f"{method_name:<15} {result['lcc']/1e6:<15.2f} {result['ler']*100:<15.4f} "
                  f"{result['carbon']:<15.2f} {result['runtime']:<15.2f}")
    
    # 找出最优方法
    valid_results = {k: v for k, v in results.items() if "error" not in v}
    if valid_results:
        best_method = min(valid_results.items(), key=lambda x: x[1]["lcc"])
        print(f"\n最优方法: {best_method[0]} (LCC最低)")
        print(f"  LCC: {best_method[1]['lcc']/1e6:.2f}万元")
        print(f"  LER: {best_method[1]['ler']:.4f}")
    
    # 保存对比结果
    with open("clustering_comparison_only.json", "w") as f:
        json.dump(results, f, indent=2, default=str)
    
    total_time = time.time() - total_start
    
    print(f"\n对比结果已保存: clustering_comparison_only.json")
    print(f"总运行时间: {total_time:.2f}秒 ({total_time/60:.2f}分钟)")
    print("="*70)


if __name__ == "__main__":
    main()
