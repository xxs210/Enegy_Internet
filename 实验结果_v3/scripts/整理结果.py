#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
整理所有产出结果，生成清晰的汇总报告
"""

import json
import shutil
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(".")
OUTPUT_DIR = BASE_DIR / "00_最终汇总报告"
OUTPUT_DIR.mkdir(exist_ok=True)

# 创建子目录
for subdir in ["单目标优化", "多目标优化", "联合优化", "日志文件", "对比分析"]:
    (OUTPUT_DIR / subdir).mkdir(exist_ok=True)

print("="*80)
print("开始整理所有产出结果...")
print("="*80)

# 1. 收集所有结果
def load_json(path):
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

results = {
    "单目标优化": {},
    "多目标优化": {},
    "联合优化": {}
}

for method in ["hierarchical", "k-means", "dbscan"]:
    # 单目标
    r = load_json(BASE_DIR / f"results_ga_{method}" / "result.json")
    if r:
        results["单目标优化"][method] = r
    
    # 多目标
    r = load_json(BASE_DIR / f"results_mo_{method}" / "mo_result.json")
    if r:
        results["多目标优化"][method] = r
    
    # 联合优化
    r = load_json(BASE_DIR / f"results_joint_{method}" / "joint_result.json")
    if r:
        results["联合优化"][method] = r

# 2. 生成汇总报告
report_lines = []
report_lines.append("="*80)
report_lines.append("微电网储能优化 - 最终汇总报告")
report_lines.append(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
report_lines.append("="*80)

# 单目标优化
report_lines.append("\n" + "="*80)
report_lines.append("一、单目标优化（GA - 最小化LCC）")
report_lines.append("="*80)

for method, data in results["单目标优化"].items():
    report_lines.append(f"\n【{method.upper()}】")
    report_lines.append(f"  LCC: {data['lcc']/1e4:.2f}万元")
    report_lines.append(f"  LER: {data['ler']:.6f}")
    report_lines.append(f"  运行时间: {data['runtime']:.1f}秒")
    report_lines.append(f"  种群大小: {data.get('population_size', 'N/A')}")
    report_lines.append(f"  代数: {data.get('generations', 'N/A')}")
    report_lines.append("  最优配置:")
    for ess, cfg in data['ess_config'].items():
        if cfg['energy_capacity_kwh'] > 0.1:
            report_lines.append(f"    {ess}: E={cfg['energy_capacity_kwh']:.1f}kWh, P={cfg['power_capacity_kw']:.1f}kW")
    report_lines.append(f"    Grid: P={data['grid_capacity_kw']:.1f}kW")

# 多目标优化
report_lines.append("\n" + "="*80)
report_lines.append("二、多目标优化（NSGA-II - LCC + LER）")
report_lines.append("="*80)

for method, data in results["多目标优化"].items():
    report_lines.append(f"\n【{method.upper()}】")
    psize = data.get('pareto_size', data.get('pareto_front_size', 0))
    report_lines.append(f"  帕累托前沿大小: {psize}")
    solutions = data.get('solutions', data.get('pareto_solutions', []))
    if solutions:
        best = min(solutions, key=lambda x: x['lcc'])
        report_lines.append(f"  最优LCC: {best['lcc']/1e4:.2f}万元")
        report_lines.append(f"  对应LER: {best['ler']:.6f}")
    report_lines.append(f"  运行时间: {data['runtime']:.1f}秒")
    report_lines.append("  最优配置:")
    if solutions:
        best = min(solutions, key=lambda x: x['lcc'])
        for ess, cfg in best.get('ess_config', best.get('ess_config', {})).items():
            if isinstance(cfg, dict) and cfg.get('energy_capacity_kwh', 0) > 0.1:
                report_lines.append(f"    {ess}: E={cfg['energy_capacity_kwh']:.1f}kWh, P={cfg['power_capacity_kw']:.1f}kW")
            elif isinstance(cfg, dict) and cfg.get('E', 0) > 0.1:
                report_lines.append(f"    {ess}: E={cfg['E']:.1f}kWh, P={cfg['P']:.1f}kW")
        grid = best.get('grid_capacity_kw', best.get('grid', 0))
        report_lines.append(f"    Grid: P={grid:.1f}kW")

# 联合优化
report_lines.append("\n" + "="*80)
report_lines.append("三、联合优化（Bilevel - 多场景联合）")
report_lines.append("="*80)

for method, data in results["联合优化"].items():
    report_lines.append(f"\n【{method.upper()}】")
    report_lines.append(f"  LCC: {data['best_lcc']/1e4:.2f}万元")
    report_lines.append(f"  运行时间: {data['runtime']:.1f}秒")
    report_lines.append("  最优配置:")
    for ess, cfg in data['best_config'].items():
        if cfg['E'] > 0.1:
            report_lines.append(f"    {ess}: E={cfg['E']:.1f}kWh, P={cfg['P']:.1f}kW")
    report_lines.append(f"    Grid: P={data['grid_capacity_kw']:.1f}kW")

# 对比汇总表
report_lines.append("\n" + "="*80)
report_lines.append("四、三种优化方法对比汇总表")
report_lines.append("="*80)

report_lines.append(f"\n{'聚类方法':<15} {'单目标LCC(万)':<15} {'多目标LCC(万)':<15} {'联合优化LCC(万)':<15} {'单目标时间':<12} {'多目标时间':<12} {'联合时间':<12}")
report_lines.append("-"*96)

for method in ["hierarchical", "k-means", "dbscan"]:
    s = results["单目标优化"].get(method, {})
    m = results["多目标优化"].get(method, {})
    j = results["联合优化"].get(method, {})
    
    s_lcc = s.get('lcc', 0) / 1e4
    solutions = m.get('solutions', m.get('pareto_solutions', []))
    m_lcc = min([sol['lcc'] for sol in solutions], default=0) / 1e4
    j_lcc = j.get('best_lcc', 0) / 1e4
    
    s_time = s.get('runtime', 0)
    m_time = m.get('runtime', 0)
    j_time = j.get('runtime', 0)
    
    report_lines.append(f"{method.upper():<15} {s_lcc:<15.2f} {m_lcc:<15.2f} {j_lcc:<15.2f} {s_time:<12.1f} {m_time:<12.1f} {j_time:<12.1f}")

# 分析说明
report_lines.append("\n" + "="*80)
report_lines.append("五、结果分析")
report_lines.append("="*80)

report_lines.append("""
1. 单目标优化（GA）:
   - 目标: 仅最小化LCC
   - 特点: LCC最低，但可能忽略其他指标
   - 适用: 成本敏感场景

2. 多目标优化（NSGA-II）:
   - 目标: 同时优化LCC和LER
   - 特点: 提供帕累托前沿，可权衡选择
   - 适用: 需要平衡成本和可靠性

3. 联合优化（Bilevel）:
   - 目标: 多场景联合优化
   - 特点: 配置更鲁棒，适应不同场景
   - 适用: 场景变化大的情况

4. 聚类方法对比:
   - K-means: 通常LCC最低，适合均匀分布数据
   - Hierarchical: 层次结构清晰，适合有层次的数据
   - DBSCAN: 能发现任意形状簇，适合密度不均数据
""")

report_lines.append("="*80)
report_lines.append("报告生成完成！")
report_lines.append("="*80)

# 保存报告
report_text = "\n".join(report_lines)
with open(OUTPUT_DIR / "汇总报告.txt", "w", encoding="utf-8") as f:
    f.write(report_text)

print(report_text)

# 3. 复制结果文件到对应目录
print("\n" + "="*80)
print("整理文件到对应目录...")
print("="*80)

for method in ["hierarchical", "k-means", "dbscan"]:
    # 单目标
    src = BASE_DIR / f"results_ga_{method}" / "result.json"
    if src.exists():
        dst = OUTPUT_DIR / "单目标优化" / f"{method}_result.json"
        shutil.copy2(src, dst)
        print(f"  [OK] 单目标 {method} 结果已复制")
    
    # 多目标
    src = BASE_DIR / f"results_mo_{method}" / "mo_result.json"
    if src.exists():
        dst = OUTPUT_DIR / "多目标优化" / f"{method}_result.json"
        shutil.copy2(src, dst)
        print(f"  [OK] 多目标 {method} 结果已复制")
    
    # 联合优化
    src = BASE_DIR / f"results_joint_{method}" / "joint_result.json"
    if src.exists():
        dst = OUTPUT_DIR / "联合优化" / f"{method}_result.json"
        shutil.copy2(src, dst)
        print(f"  [OK] 联合优化 {method} 结果已复制")
    
    # 日志文件
    for log_src in [
        BASE_DIR / f"results_ga_{method}" / "optimization_log.txt",
        BASE_DIR / f"results_mo_{method}" / "mo_log.txt",
        BASE_DIR / f"results_joint_{method}" / "joint_log.txt"
    ]:
        if log_src.exists():
            dst = OUTPUT_DIR / "日志文件" / log_src.name
            shutil.copy2(log_src, dst)

# 4. 生成JSON汇总
summary_json = {
    "生成时间": datetime.now().isoformat(),
    "单目标优化": {},
    "多目标优化": {},
    "联合优化": {}
}

for method in ["hierarchical", "k-means", "dbscan"]:
    s = results["单目标优化"].get(method, {})
    m = results["多目标优化"].get(method, {})
    j = results["联合优化"].get(method, {})
    
    summary_json["单目标优化"][method] = {
        "LCC_万元": round(s.get('lcc', 0) / 1e4, 2),
        "LER": s.get('ler', 0),
        "运行时间_秒": round(s.get('runtime', 0), 1)
    }
    
    solutions = m.get('solutions', m.get('pareto_solutions', []))
    m_lcc = min([sol['lcc'] for sol in solutions], default=0)
    summary_json["多目标优化"][method] = {
        "帕累托解数": m.get('pareto_size', m.get('pareto_front_size', 0)),
        "最优LCC_万元": round(m_lcc / 1e4, 2),
        "运行时间_秒": round(m.get('runtime', 0), 1)
    }
    
    summary_json["联合优化"][method] = {
        "LCC_万元": round(j.get('best_lcc', 0) / 1e4, 2),
        "运行时间_秒": round(j.get('runtime', 0), 1)
    }

with open(OUTPUT_DIR / "汇总数据.json", "w", encoding="utf-8") as f:
    json.dump(summary_json, f, indent=2, ensure_ascii=False)

print(f"\n{'='*80}")
print("整理完成！")
print(f"所有结果已整理到: {OUTPUT_DIR}")
print("="*80)
print("\n目录结构:")
print("  00_最终汇总报告/")
print("    ├── 汇总报告.txt          (详细文字报告)")
print("    ├── 汇总数据.json         (结构化数据)")
print("    ├── 单目标优化/           (三种聚类方法的单目标结果)")
print("    ├── 多目标优化/           (三种聚类方法的多目标结果)")
print("    ├── 联合优化/             (三种聚类方法的联合优化结果)")
print("    ├── 日志文件/             (所有运行日志)")
print("    └── 对比分析/             (对比图表和分析)")
