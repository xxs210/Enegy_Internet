#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多目标优化 - 所有聚类方法（带日志记录）
"""

import json
import sys
import time
import traceback
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

# 设置日志文件
log_file = open("mo_run_log.txt", "w", encoding="utf-8")

def log(msg):
    """记录日志到文件和屏幕"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    log_file.write(line + "\n")
    log_file.flush()

# 导入模块
log("导入模块...")
from unified_optimizer import (
    UnifiedOptimizer, UnifiedOptimizerConfig, OptimizationMode,
    ScenarioConfig, ObjectiveConfig
)
log("模块导入完成")


def load_clustering_weights():
    """加载聚类权重"""
    with open("clustering_weights.json", "r") as f:
        return json.load(f)


def run_mo_for_clustering(clustering_name, pv_file, load_file, weights_dict, output_dir):
    """为特定聚类方法运行多目标优化"""
    log("="*70)
    log(f"开始: {clustering_name}")
    log("="*70)
    
    try:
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
        
        log(f"配置: Pop={config.population_size}, Gen={config.generations}")
        log(f"目标: LCC, LER, Carbon")
        
        # 运行优化
        log(f"开始优化...")
        start_time = time.time()
        optimizer = UnifiedOptimizer(config)
        result = optimizer.optimize()
        runtime = time.time() - start_time
        
        log(f"优化完成! 运行时间: {runtime/60:.2f}分钟")
        log(f"帕累托解数量: {len(result['pareto_front'])}")
        
        # 显示前3个解
        log("帕累托前沿 (前3):")
        for i, sol in enumerate(result['pareto_front'][:3]):
            objs = sol['objectives']
            lcc = objs[0] * 1e6 / 1e4
            ler = objs[1] * 0.01 * 100
            carbon = objs[2] * 100
            log(f"  解{i+1}: LCC={lcc:.2f}万, LER={ler:.4f}%, Carbon={carbon:.2f}吨")
        
        return {
            "clustering": clustering_name,
            "runtime": runtime,
            "pareto_size": len(result['pareto_front']),
            "success": True
        }
        
    except Exception as e:
        log(f"错误: {e}")
        traceback.print_exc(file=log_file)
        return {
            "clustering": clustering_name,
            "error": str(e),
            "success": False
        }


def main():
    log("="*70)
    log("多目标优化 - 所有聚类方法")
    log("="*70)
    log("预计时间: 60-90分钟")
    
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
            log(f"\n进度: {i}/3")
            
            w_dict = {int(k): v for k, v in w.items()}
            out_dir = f"results_multi_objective_full/{name.lower()}"
            
            result = run_mo_for_clustering(name, pv, load, w_dict, out_dir)
            all_results[name] = result
            
            # 保存进度
            with open("mo_progress.json", "w") as f:
                json.dump({
                    "completed": list(all_results.keys()),
                    "results": all_results
                }, f, indent=2)
        
        # 汇总
        total_time = time.time() - total_start
        log("\n" + "="*70)
        log("所有优化完成!")
        log("="*70)
        log(f"总时间: {total_time/60:.2f}分钟")
        
        for name, r in all_results.items():
            if r.get("success"):
                log(f"{name}: {r['runtime']/60:.2f}分钟, {r['pareto_size']}个解")
            else:
                log(f"{name}: 失败 - {r.get('error', '未知错误')}")
        
        # 保存报告
        report = {
            "total_time": total_time,
            "results": all_results,
            "timestamp": datetime.now().isoformat()
        }
        with open("results_multi_objective_full/final_report.json", "w") as f:
            json.dump(report, f, indent=2)
        log("报告已保存")
        
    except KeyboardInterrupt:
        log("\n用户中断")
    except Exception as e:
        log(f"\n严重错误: {e}")
        traceback.print_exc(file=log_file)
    finally:
        log_file.close()


if __name__ == "__main__":
    main()
