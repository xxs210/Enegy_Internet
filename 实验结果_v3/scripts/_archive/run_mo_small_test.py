#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多目标优化 - 小参数测试
"""

import json
import sys
import time
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

print("[", datetime.now().strftime("%H:%M:%S"), "] 开始导入...")
from unified_optimizer import (
    UnifiedOptimizer, UnifiedOptimizerConfig, OptimizationMode,
    ScenarioConfig, ObjectiveConfig
)
print("[OK] 导入完成")

# 加载权重
with open("clustering_weights.json", "r") as f:
    weights = json.load(f)

h_weights = weights["hierarchical"]
weights_dict = {int(k): v for k, v in h_weights.items()}

print("\n[", datetime.now().strftime("%H:%M:%S"), "] 创建配置...")
config = UnifiedOptimizerConfig(
    mode=OptimizationMode.MULTI_OBJECTIVE,
    population_size=10,  # 小种群
    generations=3,       # 少代数
    multi_objective_algorithm="NSGA2",
    carbon_budget_daily=500,
    use_dynamic_lifespan=True,
    output_dir="test_mo_small"
)

scenario = ScenarioConfig(
    name="Test_Hierarchical",
    pv_csv="typical_pv_hierarchical.csv",
    load_csv="typical_load_hierarchical.csv",
    weights=weights_dict,
    scenario_weight=1.0,
    description="测试"
)
config.scenarios.append(scenario)

objectives = [
    ObjectiveConfig(name="LCC", weight=1.0, minimize=True),
    ObjectiveConfig(name="LER", weight=1.0, minimize=True),
    ObjectiveConfig(name="Carbon", weight=1.0, minimize=True)
]
for obj in objectives:
    config.objectives.append(obj)

print(f"[OK] 配置: Pop={config.population_size}, Gen={config.generations}")

print("\n[", datetime.now().strftime("%H:%M:%S"), "] 创建优化器...")
optimizer = UnifiedOptimizer(config)
print("[OK] 优化器创建完成")

print("\n[", datetime.now().strftime("%H:%M:%S"), "] 开始优化...")
start = time.time()
result = optimizer.optimize()
elapsed = time.time() - start

print(f"\n[OK] 优化完成! 时间: {elapsed:.2f}秒")
print(f"帕累托解数量: {len(result['pareto_front'])}")

print("\n帕累托前沿:")
for i, sol in enumerate(result['pareto_front'][:5]):
    objs = sol['objectives']
    lcc = objs[0] * 1e6 / 1e4
    ler = objs[1] * 0.01 * 100
    carbon = objs[2] * 100
    print(f"  {i+1}. LCC={lcc:.2f}万, LER={ler:.4f}%, Carbon={carbon:.2f}吨")

print("\n测试成功!")
