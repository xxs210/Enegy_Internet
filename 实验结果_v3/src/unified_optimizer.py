#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一优化框架 - 支持多场景联合优化和多目标优化

功能：
1. 多场景联合优化：同时优化多个气候/季节场景，寻找鲁棒配置
2. 多目标优化：使用NSGA-II优化LCC、LER、Carbon等多目标
3. 混合模式：多场景+多目标联合优化

作者：AI Assistant
日期：2026-04-24
"""

import pandas as pd
import numpy as np
import json
import time
import warnings
import random
from pathlib import Path
from typing import Dict, List, Tuple, Callable, Optional
from dataclasses import dataclass, field
from enum import Enum
import copy

# DEAP库用于多目标优化
try:
    from deap import base, creator, tools, algorithms
    DEAP_AVAILABLE = True
except ImportError:
    DEAP_AVAILABLE = False
    print("警告：DEAP库未安装，多目标优化功能将不可用")
    print("安装命令：pip install deap")

# 导入现有的求解器
import sys
sys.path.insert(0, str(Path(__file__).parent))
from bilevel_solver_v3_aging import run_optimization as run_single_optimization

warnings.filterwarnings('ignore')


class OptimizationMode(Enum):
    """优化模式枚举"""
    SINGLE_SCENARIO = "single"          # 单场景优化（原始模式）
    MULTI_SCENARIO = "multi_scenario"   # 多场景联合优化
    MULTI_OBJECTIVE = "multi_objective" # 多目标优化
    HYBRID = "hybrid"                   # 混合模式：多场景+多目标


@dataclass
class ScenarioConfig:
    """场景配置数据类"""
    name: str                           # 场景名称
    pv_csv: str                         # 光伏数据文件路径
    load_csv: str                       # 负载数据文件路径
    weights: Dict[int, float]           # 典型日权重
    scenario_weight: float = 1.0        # 场景权重（用于多场景优化）
    description: str = ""               # 场景描述
    
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "pv_csv": self.pv_csv,
            "load_csv": self.load_csv,
            "weights": self.weights,
            "scenario_weight": self.scenario_weight,
            "description": self.description
        }


@dataclass
class ObjectiveConfig:
    """目标函数配置"""
    name: str                           # 目标名称
    weight: float = 1.0                 # 权重（用于加权法）
    minimize: bool = True               # 是否最小化
    normalize_factor: float = 1.0       # 归一化因子
    
    def __post_init__(self):
        if not self.minimize:
            self.weight = -self.weight


@dataclass
class UnifiedOptimizerConfig:
    """统一优化器配置"""
    # 优化模式
    mode: OptimizationMode = OptimizationMode.SINGLE_SCENARIO
    
    # 场景配置
    scenarios: List[ScenarioConfig] = field(default_factory=list)
    
    # 目标配置（用于多目标优化）
    objectives: List[ObjectiveConfig] = field(default_factory=list)
    
    # 算法参数
    population_size: int = 30
    generations: int = 25
    
    # 多场景参数
    robustness_weight: float = 0.1      # 鲁棒性惩罚权重
    use_worst_case: bool = False        # 是否使用最坏情况优化
    
    # 多目标参数
    multi_objective_algorithm: str = "NSGA2"  # 或 "MOEAD", "WEIGHTED"
    reference_point: Optional[List[float]] = None  # 参考点用于超体积计算
    
    # 碳约束参数
    carbon_budget_daily: float = 500
    use_dynamic_lifespan: bool = True
    
    # 输出参数
    output_dir: str = "unified_optimization_results"
    save_interval: int = 5              # 每5代保存一次
    
    def validate(self):
        """验证配置有效性"""
        if self.mode in [OptimizationMode.MULTI_SCENARIO, OptimizationMode.HYBRID]:
            if len(self.scenarios) < 2:
                raise ValueError("多场景优化需要至少2个场景")
        
        if self.mode in [OptimizationMode.MULTI_OBJECTIVE, OptimizationMode.HYBRID]:
            if len(self.objectives) < 2:
                raise ValueError("多目标优化需要至少2个目标")
            if not DEAP_AVAILABLE and self.multi_objective_algorithm in ["NSGA2", "MOEAD"]:
                raise ValueError(f"算法{self.multi_objective_algorithm}需要DEAP库")


class UnifiedOptimizer:
    """统一优化器主类"""
    
    def __init__(self, config: UnifiedOptimizerConfig):
        """
        初始化统一优化器
        
        Args:
            config: 优化器配置
        """
        self.config = config
        self.config.validate()
        
        # 创建输出目录
        self.output_dir = Path(config.output_dir)
        self.output_dir.mkdir(exist_ok=True, parents=True)
        
        # 初始化统计信息
        self.generation_stats = []
        self.pareto_front = []
        self.best_solution = None
        
        # 场景结果缓存
        self.scenario_cache = {}
        
        print(f"="*70)
        print(f"统一优化框架初始化")
        print(f"="*70)
        print(f"优化模式: {self.config.mode.value}")
        print(f"场景数量: {len(self.config.scenarios)}")
        print(f"目标数量: {len(self.config.objectives)}")
        print(f"算法: {self.config.multi_objective_algorithm}")
        print(f"种群大小: {self.config.population_size}")
        print(f"迭代代数: {self.config.generations}")
        print(f"="*70)
    
    def add_scenario(self, scenario: ScenarioConfig):
        """添加场景"""
        self.config.scenarios.append(scenario)
        print(f"添加场景: {scenario.name} (权重={scenario.scenario_weight})")
    
    def add_objective(self, objective: ObjectiveConfig):
        """添加目标"""
        self.config.objectives.append(objective)
        print(f"添加目标: {objective.name} (权重={objective.weight})")
    
    def evaluate_single_scenario(self, ess_config: Dict, scenario: ScenarioConfig) -> Dict:
        """
        评估单个场景
        
        Args:
            ess_config: 储能配置
            scenario: 场景配置
            
        Returns:
            评估结果字典
        """
        # 检查缓存
        cache_key = f"{scenario.name}_{hash(str(ess_config))}"
        if cache_key in self.scenario_cache:
            return self.scenario_cache[cache_key]
        
        # 运行单场景优化（使用小种群快速评估）
        result = run_single_optimization(
            method_name=f"Eval_{scenario.name}",
            pv_csv=scenario.pv_csv,
            load_csv=scenario.load_csv,
            weights=scenario.weights,
            output_dir=str(self.output_dir / "temp"),
            population_size=30,  # 完整参数
            generations=25,     # 完整代数
            carbon_budget_daily=self.config.carbon_budget_daily,
            use_dynamic_lifespan=self.config.use_dynamic_lifespan
        )
        
        # 缓存结果
        self.scenario_cache[cache_key] = result
        return result
    
    def evaluate_multi_scenario(self, ess_config: Dict) -> Tuple[float, Dict]:
        """
        多场景联合评估
        
        Args:
            ess_config: 储能配置
            
        Returns:
            (综合适应度, 详细结果字典)
        """
        scenario_results = []
        
        for scenario in self.config.scenarios:
            result = self.evaluate_single_scenario(ess_config, scenario)
            scenario_results.append({
                "scenario": scenario.name,
                "lcc": result.get("lcc", float('inf')),
                "ler": result.get("ler", 1.0),
                "carbon": result.get("annual_carbon", float('inf')),
                "weight": scenario.scenario_weight
            })
        
        # 计算加权LCC
        weighted_lcc = sum(
            r["lcc"] * r["weight"] 
            for r in scenario_results
        )
        
        # 计算鲁棒性指标（LCC方差）
        lcc_values = [r["lcc"] for r in scenario_results]
        lcc_variance = np.var(lcc_values)
        
        # 最坏情况LCC
        worst_lcc = max(lcc_values)
        
        # 综合适应度
        if self.config.use_worst_case:
            # 最坏情况优化
            fitness = worst_lcc + self.config.robustness_weight * lcc_variance
        else:
            # 加权平均+鲁棒性惩罚
            fitness = weighted_lcc + self.config.robustness_weight * lcc_variance
        
        return fitness, {
            "scenario_results": scenario_results,
            "weighted_lcc": weighted_lcc,
            "lcc_variance": lcc_variance,
            "worst_lcc": worst_lcc,
            "fitness": fitness
        }
    
    def evaluate_multi_objective(self, ess_config: Dict, scenario: ScenarioConfig = None) -> Tuple:
        """
        多目标评估
        
        Args:
            ess_config: 储能配置
            scenario: 场景（多场景模式下使用）
            
        Returns:
            目标值元组
        """
        if scenario is None:
            # 单场景多目标
            result = self.evaluate_single_scenario(ess_config, self.config.scenarios[0])
        else:
            # 指定场景
            result = self.evaluate_single_scenario(ess_config, scenario)
        
        objectives = []
        for obj in self.config.objectives:
            if obj.name == "LCC":
                value = result.get("lcc", float('inf'))
            elif obj.name == "LER":
                value = result.get("ler", 1.0)
            elif obj.name == "Carbon":
                value = result.get("annual_carbon", float('inf'))
            elif obj.name == "Grid_Dependency":
                # 电网依赖度 = 年购电量 / 年总负荷
                grid_buy = result.get("grid_annual_buy_kwh", 0)
                total_load = result.get("total_load_kwh", 1)
                value = grid_buy / total_load if total_load > 0 else 0
            else:
                value = 0
            
            # 归一化
            value = value / obj.normalize_factor
            
            # 根据最小化/最大化调整符号
            if not obj.minimize:
                value = -value
            
            objectives.append(value)
        
        return tuple(objectives)
    
    def evaluate_hybrid(self, ess_config: Dict) -> Tuple:
        """
        混合模式评估：多场景+多目标
        
        返回每个场景的目标值，用于NSGA-II
        """
        all_objectives = []
        
        for scenario in self.config.scenarios:
            obj_values = self.evaluate_multi_objective(ess_config, scenario)
            all_objectives.extend(obj_values)
        
        # 添加场景间方差作为额外的鲁棒性目标
        if len(self.config.scenarios) > 1:
            lcc_values = []
            for scenario in self.config.scenarios:
                result = self.evaluate_single_scenario(ess_config, scenario)
                lcc_values.append(result.get("lcc", 0))
            
            # 鲁棒性目标：LCC标准差（越小越好）
            robustness = np.std(lcc_values)
            all_objectives.append(robustness)
        
        return tuple(all_objectives)
    
    def optimize(self) -> Dict:
        """
        主优化函数
        
        Returns:
            优化结果字典
        """
        start_time = time.time()
        
        mode_value = self.config.mode.value if hasattr(self.config.mode, 'value') else str(self.config.mode)
        
        if mode_value == OptimizationMode.SINGLE_SCENARIO.value or "single" in mode_value.lower():
            return self._optimize_single()
        elif mode_value == OptimizationMode.MULTI_SCENARIO.value or "multi_scenario" in mode_value.lower():
            return self._optimize_multi_scenario()
        elif mode_value == OptimizationMode.MULTI_OBJECTIVE.value or "multi_objective" in mode_value.lower():
            return self._optimize_multi_objective()
        elif mode_value == OptimizationMode.HYBRID.value or "hybrid" in mode_value.lower():
            return self._optimize_hybrid()
        else:
            raise ValueError(f"未知的优化模式: {self.config.mode}")
    
    def _optimize_single(self) -> Dict:
        """单场景优化（调用原有求解器）"""
        scenario = self.config.scenarios[0]
        return run_single_optimization(
            method_name=scenario.name,
            pv_csv=scenario.pv_csv,
            load_csv=scenario.load_csv,
            weights=scenario.weights,
            output_dir=str(self.output_dir),
            population_size=self.config.population_size,
            generations=self.config.generations,
            carbon_budget_daily=self.config.carbon_budget_daily,
            use_dynamic_lifespan=self.config.use_dynamic_lifespan
        )
    
    def _optimize_multi_scenario(self) -> Dict:
        """多场景联合优化（使用GA）"""
        print("\n" + "="*70)
        print("开始多场景联合优化")
        print("="*70)
        
        # 使用DEAP的GA
        creator.create("FitnessMin", base.Fitness, weights=(-1.0,))
        creator.create("Individual", list, fitness=creator.FitnessMin)
        
        toolbox = base.Toolbox()
        
        # 定义基因编码（储能配置）
        # [LFP_E, LFP_P, VRB_E, VRB_P, H2_E, H2_P, SC_E, SC_P, FW_E, FW_P, Grid_P]
        def init_config():
            return [
                random.uniform(0, 6000),   # LFP_E
                random.uniform(0, 800),    # LFP_P
                random.uniform(0, 2000),   # VRB_E
                random.uniform(0, 500),    # VRB_P
                random.uniform(0, 3000),   # H2_E
                random.uniform(0, 800),    # H2_P
                random.uniform(0, 500),    # SC_E
                random.uniform(0, 200),    # SC_P
                random.uniform(0, 1000),   # FW_E
                random.uniform(0, 400),    # FW_P
                random.uniform(0, 500),    # Grid_P
            ]
        
        toolbox.register("attr_config", init_config)
        toolbox.register("individual", tools.initIterate, creator.Individual, toolbox.attr_config)
        toolbox.register("population", tools.initRepeat, list, toolbox.individual)
        
        def evaluate(individual):
            ess_config = {
                "LFP_Battery": {"E": individual[0], "P": individual[1]},
                "VRB_Battery": {"E": individual[2], "P": individual[3]},
                "H2_FuelCell": {"E": individual[4], "P": individual[5]},
                "Supercapacitor": {"E": individual[6], "P": individual[7]},
                "Flywheel": {"E": individual[8], "P": individual[9]},
                "Grid": {"P": individual[10]}
            }
            fitness, _ = self.evaluate_multi_scenario(ess_config)
            return (fitness,)
        
        toolbox.register("evaluate", evaluate)
        toolbox.register("mate", tools.cxBlend, alpha=0.5)
        toolbox.register("mutate", tools.mutGaussian, mu=0, sigma=100, indpb=0.2)
        toolbox.register("select", tools.selTournament, tournsize=3)
        
        # 运行优化
        pop = toolbox.population(n=self.config.population_size)
        hof = tools.HallOfFame(1)
        stats = tools.Statistics(lambda ind: ind.fitness.values)
        stats.register("avg", np.mean)
        stats.register("std", np.std)
        stats.register("min", np.min)
        stats.register("max", np.max)
        
        pop, log = algorithms.eaSimple(
            pop, toolbox,
            cxpb=0.7, mutpb=0.3,
            ngen=self.config.generations,
            stats=stats,
            halloffame=hof,
            verbose=True
        )
        
        # 获取最优解
        best_ind = hof[0]
        best_config = {
            "LFP_Battery": {"E": best_ind[0], "P": best_ind[1]},
            "VRB_Battery": {"E": best_ind[2], "P": best_ind[3]},
            "H2_FuelCell": {"E": best_ind[4], "P": best_ind[5]},
            "Supercapacitor": {"E": best_ind[6], "P": best_ind[7]},
            "Flywheel": {"E": best_ind[8], "P": best_ind[9]},
            "Grid": {"P": best_ind[10]}
        }
        
        # 评估最优解在所有场景下的表现
        _, detailed_results = self.evaluate_multi_scenario(best_config)
        
        # 保存结果
        result = {
            "mode": "multi_scenario",
            "best_config": best_config,
            "fitness": best_ind.fitness.values[0],
            "detailed_results": detailed_results,
            "generation_log": log,
            "runtime": time.time() - start_time
        }
        
        self._save_result(result)
        return result
    
    def _optimize_multi_objective(self) -> Dict:
        """多目标优化（使用NSGA-II）"""
        if not DEAP_AVAILABLE:
            raise RuntimeError("多目标优化需要DEAP库")
        
        print("\n" + "="*70)
        print(f"开始多目标优化 ({self.config.multi_objective_algorithm})")
        print(f"目标: {[obj.name for obj in self.config.objectives]}")
        print("="*70)
        
        n_objectives = len(self.config.objectives)
        
        # 创建多目标适应度
        creator.create("FitnessMulti", base.Fitness, weights=(-1.0,) * n_objectives)
        creator.create("Individual", list, fitness=creator.FitnessMulti)
        
        toolbox = base.Toolbox()
        
        # 初始化函数
        def init_config():
            return [
                random.uniform(0, 6000), random.uniform(0, 800),
                random.uniform(0, 2000), random.uniform(0, 500),
                random.uniform(0, 3000), random.uniform(0, 800),
                random.uniform(0, 500), random.uniform(0, 200),
                random.uniform(0, 1000), random.uniform(0, 400),
                random.uniform(0, 500),
            ]
        
        toolbox.register("attr_config", init_config)
        toolbox.register("individual", tools.initIterate, creator.Individual, toolbox.attr_config)
        toolbox.register("population", tools.initRepeat, list, toolbox.individual)
        
        def evaluate(individual):
            ess_config = {
                "LFP_Battery": {"E": individual[0], "P": individual[1]},
                "VRB_Battery": {"E": individual[2], "P": individual[3]},
                "H2_FuelCell": {"E": individual[4], "P": individual[5]},
                "Supercapacitor": {"E": individual[6], "P": individual[7]},
                "Flywheel": {"E": individual[8], "P": individual[9]},
                "Grid": {"P": individual[10]}
            }
            return self.evaluate_multi_objective(ess_config)
        
        toolbox.register("evaluate", evaluate)
        toolbox.register("mate", tools.cxBlend, alpha=0.5)
        toolbox.register("mutate", tools.mutGaussian, mu=0, sigma=100, indpb=0.2)
        toolbox.register("select", tools.selNSGA2)
        
        # 运行NSGA-II
        pop = toolbox.population(n=self.config.population_size)
        
        # 使用存档保存帕累托前沿
        pareto_archive = []
        
        for gen in range(self.config.generations):
            print(f"\nGeneration {gen+1}/{self.config.generations}")
            
            #  offspring
            offspring = algorithms.varAnd(pop, toolbox, cxpb=0.7, mutpb=0.3)
            
            # 评估
            invalid_ind = [ind for ind in offspring if not ind.fitness.valid]
            fitnesses = map(toolbox.evaluate, invalid_ind)
            for ind, fit in zip(invalid_ind, fitnesses):
                ind.fitness.values = fit
            
            # 选择下一代
            pop = toolbox.select(pop + offspring, k=self.config.population_size)
            
            # 更新帕累托前沿
            pareto_front = tools.sortNondominated(pop, k=len(pop), first_front_only=True)[0]
            pareto_archive.extend(pareto_front)
            
            # 去重
            unique_configs = {}
            for ind in pareto_archive:
                key = tuple(round(x, 2) for x in ind)
                if key not in unique_configs:
                    unique_configs[key] = ind
            pareto_archive = list(unique_configs.values())
            
            print(f"  帕累托解数量: {len(pareto_front)}")
            print(f"  存档解数量: {len(pareto_archive)}")
            
            # 定期保存
            if (gen + 1) % self.config.save_interval == 0:
                self._save_checkpoint(gen + 1, pop, pareto_archive)
        
        # 最终帕累托前沿
        final_pareto = tools.sortNondominated(pop, k=len(pop), first_front_only=True)[0]
        
        # 保存结果
        result = {
            "mode": "multi_objective",
            "algorithm": self.config.multi_objective_algorithm,
            "objectives": [obj.name for obj in self.config.objectives],
            "pareto_front": self._extract_pareto_info(final_pareto),
            "pareto_archive": self._extract_pareto_info(pareto_archive),
            "runtime": time.time() - start_time
        }
        
        self._save_result(result)
        return result
    
    def _optimize_hybrid(self) -> Dict:
        """混合模式：多场景+多目标"""
        if not DEAP_AVAILABLE:
            raise RuntimeError("混合优化需要DEAP库")
        
        print("\n" + "="*70)
        print("开始混合模式优化（多场景+多目标）")
        print("="*70)
        
        n_scenarios = len(self.config.scenarios)
        n_objectives_per_scenario = len(self.config.objectives)
        n_robustness = 1  # 鲁棒性目标
        
        total_objectives = n_scenarios * n_objectives_per_scenario + n_robustness
        
        print(f"场景数: {n_scenarios}")
        print(f"每场景目标数: {n_objectives_per_scenario}")
        print(f"鲁棒性目标: {n_robustness}")
        print(f"总目标数: {total_objectives}")
        
        # 创建多目标适应度
        creator.create("FitnessHybrid", base.Fitness, weights=(-1.0,) * total_objectives)
        creator.create("IndividualHybrid", list, fitness=creator.FitnessHybrid)
        
        toolbox = base.Toolbox()
        
        def init_config():
            return [
                random.uniform(0, 6000), random.uniform(0, 800),
                random.uniform(0, 2000), random.uniform(0, 500),
                random.uniform(0, 3000), random.uniform(0, 800),
                random.uniform(0, 500), random.uniform(0, 200),
                random.uniform(0, 1000), random.uniform(0, 400),
                random.uniform(0, 500),
            ]
        
        toolbox.register("attr_config", init_config)
        toolbox.register("individual", tools.initIterate, creator.IndividualHybrid, toolbox.attr_config)
        toolbox.register("population", tools.initRepeat, list, toolbox.individual)
        toolbox.register("evaluate", lambda ind: self.evaluate_hybrid(self._ind_to_config(ind)))
        toolbox.register("mate", tools.cxBlend, alpha=0.5)
        toolbox.register("mutate", tools.mutGaussian, mu=0, sigma=100, indpb=0.2)
        toolbox.register("select", tools.selNSGA2)
        
        # 运行优化
        pop = toolbox.population(n=self.config.population_size)
        
        for gen in range(self.config.generations):
            print(f"\nGeneration {gen+1}/{self.config.generations}")
            
            offspring = algorithms.varAnd(pop, toolbox, cxpb=0.7, mutpb=0.3)
            
            invalid_ind = [ind for ind in offspring if not ind.fitness.valid]
            fitnesses = map(toolbox.evaluate, invalid_ind)
            for ind, fit in zip(invalid_ind, fitnesses):
                ind.fitness.values = fit
            
            pop = toolbox.select(pop + offspring, k=self.config.population_size)
            
            if (gen + 1) % 5 == 0:
                print(f"  种群大小: {len(pop)}")
        
        # 保存结果
        pareto_front = tools.sortNondominated(pop, k=len(pop), first_front_only=True)[0]
        
        result = {
            "mode": "hybrid",
            "scenarios": [s.name for s in self.config.scenarios],
            "objectives": [obj.name for obj in self.config.objectives],
            "pareto_front": self._extract_pareto_info(pareto_front),
            "runtime": time.time() - start_time
        }
        
        self._save_result(result)
        return result
    
    def _ind_to_config(self, individual):
        """将个体转换为配置字典"""
        return {
            "LFP_Battery": {"E": individual[0], "P": individual[1]},
            "VRB_Battery": {"E": individual[2], "P": individual[3]},
            "H2_FuelCell": {"E": individual[4], "P": individual[5]},
            "Supercapacitor": {"E": individual[6], "P": individual[7]},
            "Flywheel": {"E": individual[8], "P": individual[9]},
            "Grid": {"P": individual[10]}
        }
    
    def _extract_pareto_info(self, pareto_front):
        """提取帕累托前沿信息"""
        info = []
        for ind in pareto_front:
            info.append({
                "config": self._ind_to_config(ind),
                "objectives": list(ind.fitness.values)
            })
        return info
    
    def _save_checkpoint(self, generation, population, pareto_archive):
        """保存检查点"""
        checkpoint = {
            "generation": generation,
            "population": [list(ind) for ind in population],
            "pareto_archive": [list(ind) for ind in pareto_archive]
        }
        
        checkpoint_file = self.output_dir / f"checkpoint_gen{generation}.json"
        with open(checkpoint_file, 'w') as f:
            json.dump(checkpoint, f, indent=2)
        
        print(f"  检查点已保存: {checkpoint_file}")
    
    def _save_result(self, result):
        """保存最终结果"""
        result_file = self.output_dir / "optimization_result.json"
        with open(result_file, 'w') as f:
            json.dump(result, f, indent=2, default=str)
        
        print(f"\n结果已保存: {result_file}")


# 辅助函数
def create_default_scenarios(base_dir: str = "kaggle_test") -> List[ScenarioConfig]:
    """创建默认场景配置"""
    base_path = Path(base_dir)
    
    scenarios = [
        ScenarioConfig(
            name="Monsoon",
            pv_csv=str(base_path / "Monsoon_hierarchical/typical_pv.csv"),
            load_csv=str(base_path / "Monsoon_hierarchical/typical_load.csv"),
            weights={0: 0.4, 1: 0.4, 2: 0.2},
            scenario_weight=0.25,
            description="季风气候 - 高湿度，中等辐照"
        ),
        ScenarioConfig(
            name="Nordic",
            pv_csv=str(base_path / "Nordic_hierarchical/typical_pv.csv"),
            load_csv=str(base_path / "Nordic_hierarchical/typical_load.csv"),
            weights={0: 0.4, 1: 0.4, 2: 0.2},
            scenario_weight=0.25,
            description="北欧气候 - 低辐照，大温差"
        ),
        ScenarioConfig(
            name="Desert",
            pv_csv=str(base_path / "Desert_hierarchical/typical_pv.csv"),
            load_csv=str(base_path / "Desert_hierarchical/typical_load.csv"),
            weights={0: 0.4, 1: 0.4, 2: 0.2},
            scenario_weight=0.25,
            description="沙漠气候 - 高辐照，大温差"
        ),
        ScenarioConfig(
            name="Temperate",
            pv_csv="typical_pv_hierarchical.csv",
            load_csv="typical_load_hierarchical.csv",
            weights={0: 0.4, 1: 0.4, 2: 0.2},
            scenario_weight=0.25,
            description="温带气候 - 四季分明"
        )
    ]
    
    return scenarios


def create_default_objectives() -> List[ObjectiveConfig]:
    """创建默认目标配置"""
    return [
        ObjectiveConfig(name="LCC", weight=1.0, minimize=True, normalize_factor=1e6),
        ObjectiveConfig(name="LER", weight=1.0, minimize=True, normalize_factor=0.01),
        ObjectiveConfig(name="Carbon", weight=1.0, minimize=True, normalize_factor=100)
    ]


if __name__ == "__main__":
    # 示例用法
    print("统一优化框架")
    print("="*70)
    
    # 创建配置
    config = UnifiedOptimizerConfig(
        mode=OptimizationMode.MULTI_SCENARIO,
        population_size=20,
        generations=10,
        robustness_weight=0.1,
        output_dir="unified_optimization_results"
    )
    
    # 添加场景
    scenarios = create_default_scenarios()
    for s in scenarios:
        config.scenarios.append(s)
    
    # 创建优化器并运行
    optimizer = UnifiedOptimizer(config)
    result = optimizer.optimize()
    
    print("\n优化完成!")
    print(f"运行时间: {result.get('runtime', 0):.2f}秒")
