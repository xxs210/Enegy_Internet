#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一优化框架结果可视化工具

支持：
1. 多场景结果对比图
2. 帕累托前沿可视化
3. 储能配置雷达图
4. 收敛曲线绘制
"""

import json
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from typing import List, Dict, Optional
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


def plot_multi_scenario_comparison(result_file: str, output_dir: str = "visualization"):
    """
    绘制多场景优化结果对比图
    
    Args:
        result_file: 结果JSON文件路径
        output_dir: 输出目录
    """
    # 加载结果
    with open(result_file, 'r') as f:
        result = json.load(f)
    
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True, parents=True)
    
    # 提取场景结果
    scenario_results = result['detailed_results']['scenario_results']
    scenarios = [sr['scenario'] for sr in scenario_results]
    lccs = [sr['lcc'] for sr in scenario_results]
    lers = [sr['ler'] for sr in scenario_results]
    carbons = [sr['carbon'] for sr in scenario_results]
    
    # 创建子图
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('多场景联合优化结果对比', fontsize=16, fontweight='bold')
    
    # 1. LCC对比柱状图
    ax1 = axes[0, 0]
    colors = plt.cm.Set3(np.linspace(0, 1, len(scenarios)))
    bars = ax1.bar(scenarios, lccs, color=colors, edgecolor='black', linewidth=1.5)
    ax1.axhline(y=result['detailed_results']['weighted_lcc'], 
                color='red', linestyle='--', linewidth=2, label='加权平均')
    ax1.set_ylabel('LCC (万元)', fontsize=12)
    ax1.set_title('各场景生命周期成本对比', fontsize=13)
    ax1.legend()
    ax1.grid(axis='y', alpha=0.3)
    
    # 在柱子上添加数值
    for bar, lcc in zip(bars, lccs):
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height,
                f'{lcc:.1f}',
                ha='center', va='bottom', fontsize=10)
    
    # 2. LER对比柱状图
    ax2 = axes[0, 1]
    bars2 = ax2.bar(scenarios, lers, color=colors, edgecolor='black', linewidth=1.5)
    ax2.set_ylabel('LER (%)', fontsize=12)
    ax2.set_title('各场景失电率对比', fontsize=13)
    ax2.grid(axis='y', alpha=0.3)
    
    for bar, ler in zip(bars2, lers):
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                f'{ler:.2%}',
                ha='center', va='bottom', fontsize=10)
    
    # 3. 碳排放对比
    ax3 = axes[1, 0]
    bars3 = ax3.bar(scenarios, carbons, color=colors, edgecolor='black', linewidth=1.5)
    ax3.set_ylabel('年碳排放 (吨)', fontsize=12)
    ax3.set_title('各场景碳排放对比', fontsize=13)
    ax3.grid(axis='y', alpha=0.3)
    
    for bar, carbon in zip(bars3, carbons):
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width()/2., height,
                f'{carbon:.1f}',
                ha='center', va='bottom', fontsize=10)
    
    # 4. 鲁棒性指标
    ax4 = axes[1, 1]
    robustness_metrics = [
        result['detailed_results']['lcc_variance'],
        np.var(lers),
        np.var(carbons)
    ]
    metric_names = ['LCC方差', 'LER方差', '碳排放方差']
    colors_robust = ['#FF6B6B', '#4ECDC4', '#45B7D1']
    
    bars4 = ax4.bar(metric_names, robustness_metrics, color=colors_robust, 
                    edgecolor='black', linewidth=1.5)
    ax4.set_ylabel('方差', fontsize=12)
    ax4.set_title('鲁棒性指标（越小越好）', fontsize=13)
    ax4.grid(axis='y', alpha=0.3)
    
    for bar, metric in zip(bars4, robustness_metrics):
        height = bar.get_height()
        ax4.text(bar.get_x() + bar.get_width()/2., height,
                f'{metric:.2e}',
                ha='center', va='bottom', fontsize=10)
    
    plt.tight_layout()
    output_file = output_path / 'multi_scenario_comparison.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"多场景对比图已保存: {output_file}")
    plt.close()


def plot_pareto_front(result_file: str, output_dir: str = "visualization"):
    """
    绘制帕累托前沿（2D和3D）
    
    Args:
        result_file: 结果JSON文件路径
        output_dir: 输出目录
    """
    with open(result_file, 'r') as f:
        result = json.load(f)
    
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True, parents=True)
    
    pareto_front = result['pareto_front']
    
    # 提取目标值
    objectives = result.get('objectives', ['LCC', 'LER', 'Carbon'])
    n_objectives = len(objectives)
    
    # 反归一化
    normalize_factors = {
        'LCC': 1e6,
        'LER': 0.01,
        'Carbon': 100
    }
    
    obj_values = []
    for sol in pareto_front:
        values = []
        for i, obj in enumerate(objectives):
            factor = normalize_factors.get(obj, 1.0)
            values.append(sol['objectives'][i] * factor)
        obj_values.append(values)
    
    obj_values = np.array(obj_values)
    
    if n_objectives == 2:
        # 2D帕累托前沿
        fig, ax = plt.subplots(figsize=(10, 8))
        scatter = ax.scatter(obj_values[:, 0], obj_values[:, 1], 
                           c=range(len(obj_values)), cmap='viridis', 
                           s=100, edgecolors='black', linewidth=1.5)
        
        # 添加颜色条
        cbar = plt.colorbar(scatter)
        cbar.set_label('解的索引', fontsize=11)
        
        ax.set_xlabel(f'{objectives[0]}', fontsize=12)
        ax.set_ylabel(f'{objectives[1]}', fontsize=12)
        ax.set_title('帕累托前沿', fontsize=14, fontweight='bold')
        ax.grid(True, alpha=0.3)
        
        # 标记极值点
        min_idx = np.argmin(obj_values[:, 0])
        ax.annotate('最小LCC', (obj_values[min_idx, 0], obj_values[min_idx, 1]),
                   xytext=(10, 10), textcoords='offset points',
                   bbox=dict(boxstyle='round,pad=0.5', facecolor='yellow', alpha=0.7),
                   arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))
        
        plt.tight_layout()
        output_file = output_path / 'pareto_front_2d.png'
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"2D帕累托前沿已保存: {output_file}")
        plt.close()
        
    elif n_objectives == 3:
        # 3D帕累托前沿
        fig = plt.figure(figsize=(12, 9))
        ax = fig.add_subplot(111, projection='3d')
        
        scatter = ax.scatter(obj_values[:, 0], obj_values[:, 1], obj_values[:, 2],
                           c=range(len(obj_values)), cmap='plasma',
                           s=80, edgecolors='black', linewidth=1)
        
        ax.set_xlabel(f'{objectives[0]}', fontsize=11)
        ax.set_ylabel(f'{objectives[1]}', fontsize=11)
        ax.set_zlabel(f'{objectives[2]}', fontsize=11)
        ax.set_title('三维帕累托前沿', fontsize=14, fontweight='bold')
        
        # 添加颜色条
        cbar = plt.colorbar(scatter, ax=ax, shrink=0.8)
        cbar.set_label('解的索引', fontsize=10)
        
        plt.tight_layout()
        output_file = output_path / 'pareto_front_3d.png'
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"3D帕累托前沿已保存: {output_file}")
        plt.close()
        
        # 2D投影图
        fig, axes = plt.subplots(1, 3, figsize=(18, 5))
        
        # LCC vs LER
        axes[0].scatter(obj_values[:, 0], obj_values[:, 1], 
                       c=obj_values[:, 2], cmap='coolwarm', s=80, edgecolors='black')
        axes[0].set_xlabel(objectives[0], fontsize=11)
        axes[0].set_ylabel(objectives[1], fontsize=11)
        axes[0].set_title(f'{objectives[0]} vs {objectives[1]}', fontsize=12)
        axes[0].grid(True, alpha=0.3)
        
        # LCC vs Carbon
        axes[1].scatter(obj_values[:, 0], obj_values[:, 2],
                       c=obj_values[:, 1], cmap='coolwarm', s=80, edgecolors='black')
        axes[1].set_xlabel(objectives[0], fontsize=11)
        axes[1].set_ylabel(objectives[2], fontsize=11)
        axes[1].set_title(f'{objectives[0]} vs {objectives[2]}', fontsize=12)
        axes[1].grid(True, alpha=0.3)
        
        # LER vs Carbon
        axes[2].scatter(obj_values[:, 1], obj_values[:, 2],
                       c=obj_values[:, 0], cmap='coolwarm', s=80, edgecolors='black')
        axes[2].set_xlabel(objectives[1], fontsize=11)
        axes[2].set_ylabel(objectives[2], fontsize=11)
        axes[2].set_title(f'{objectives[1]} vs {objectives[2]}', fontsize=12)
        axes[2].grid(True, alpha=0.3)
        
        plt.tight_layout()
        output_file = output_path / 'pareto_front_projections.png'
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"帕累托投影图已保存: {output_file}")
        plt.close()


def plot_ess_radar(config: Dict, output_dir: str = "visualization", 
                   title: str = "储能配置雷达图"):
    """
    绘制储能配置雷达图
    
    Args:
        config: 储能配置字典
        output_dir: 输出目录
        title: 图表标题
    """
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True, parents=True)
    
    # 提取储能配置
    ess_types = ['LFP_Battery', 'VRB_Battery', 'H2_FuelCell', 'Supercapacitor', 'Flywheel']
    ess_labels = ['LFP', 'VRB', 'H2-FC', 'SC', 'FW']
    
    energy_values = []
    power_values = []
    
    for ess in ess_types:
        if ess in config:
            energy_values.append(config[ess].get('E', 0))
            power_values.append(config[ess].get('P', 0))
        else:
            energy_values.append(0)
            power_values.append(0)
    
    # 归一化
    max_e = max(energy_values) if max(energy_values) > 0 else 1
    max_p = max(power_values) if max(power_values) > 0 else 1
    
    energy_norm = [e / max_e * 100 for e in energy_values]
    power_norm = [p / max_p * 100 for p in power_values]
    
    # 创建雷达图
    angles = np.linspace(0, 2 * np.pi, len(ess_labels), endpoint=False).tolist()
    angles += angles[:1]  # 闭合
    
    energy_norm += energy_norm[:1]
    power_norm += power_norm[:1]
    
    fig, ax = plt.subplots(figsize=(10, 10), subplot_kw=dict(projection='polar'))
    
    # 绘制容量
    ax.plot(angles, energy_norm, 'o-', linewidth=2, label='容量 (kWh)', color='#3498db')
    ax.fill(angles, energy_norm, alpha=0.25, color='#3498db')
    
    # 绘制功率
    ax.plot(angles, power_norm, 's-', linewidth=2, label='功率 (kW)', color='#e74c3c')
    ax.fill(angles, power_norm, alpha=0.25, color='#e74c3c')
    
    # 设置标签
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(ess_labels, fontsize=12)
    ax.set_ylim(0, 100)
    ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), fontsize=11)
    ax.grid(True)
    
    # 添加实际数值标注
    for angle, e, p in zip(angles[:-1], energy_values, power_values):
        ax.annotate(f'E={e:.0f}\nP={p:.0f}', 
                   xy=(angle, 50), 
                   ha='center', va='center',
                   fontsize=9, 
                   bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.7))
    
    plt.tight_layout()
    output_file = output_path / 'ess_radar_chart.png'
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    print(f"储能雷达图已保存: {output_file}")
    plt.close()


def plot_convergence_curve(log_file: Optional[str] = None, 
                          result_file: Optional[str] = None,
                          output_dir: str = "visualization"):
    """
    绘制收敛曲线
    
    Args:
        log_file: 日志文件路径（如果有）
        result_file: 结果文件路径
        output_dir: 输出目录
    """
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True, parents=True)
    
    # 尝试从结果文件提取收敛信息
    if result_file and Path(result_file).exists():
        with open(result_file, 'r') as f:
            result = json.load(f)
        
        if 'generation_log' in result:
            log = result['generation_log']
            
            fig, axes = plt.subplots(2, 2, figsize=(14, 10))
            fig.suptitle('优化收敛曲线', fontsize=16, fontweight='bold')
            
            # 提取数据
            gen = [entry['gen'] for entry in log]
            avg = [entry['avg'] for entry in log]
            std = [entry['std'] for entry in log]
            min_val = [entry['min'] for entry in log]
            max_val = [entry['max'] for entry in log]
            
            # 1. 平均适应度
            axes[0, 0].plot(gen, avg, 'b-', linewidth=2, label='平均值')
            axes[0, 0].fill_between(gen, 
                                   [a - s for a, s in zip(avg, std)],
                                   [a + s for a, s in zip(avg, std)],
                                   alpha=0.3, label='±1标准差')
            axes[0, 0].set_xlabel('代数', fontsize=11)
            axes[0, 0].set_ylabel('适应度', fontsize=11)
            axes[0, 0].set_title('平均适应度收敛', fontsize=12)
            axes[0, 0].legend()
            axes[0, 0].grid(True, alpha=0.3)
            
            # 2. 最优/最差适应度
            axes[0, 1].plot(gen, min_val, 'g-', linewidth=2, label='最优值')
            axes[0, 1].plot(gen, max_val, 'r-', linewidth=2, label='最差值')
            axes[0, 1].set_xlabel('代数', fontsize=11)
            axes[0, 1].set_ylabel('适应度', fontsize=11)
            axes[0, 1].set_title('最优/最差适应度', fontsize=12)
            axes[0, 1].legend()
            axes[0, 1].grid(True, alpha=0.3)
            
            # 3. 标准差（多样性）
            axes[1, 0].plot(gen, std, 'purple', linewidth=2)
            axes[1, 0].set_xlabel('代数', fontsize=11)
            axes[1, 0].set_ylabel('标准差', fontsize=11)
            axes[1, 0].set_title('种群多样性（标准差）', fontsize=12)
            axes[1, 0].grid(True, alpha=0.3)
            
            # 4. 改进率
            if len(min_val) > 1:
                improvement = [0] + [(min_val[i] - min_val[i-1]) / min_val[i-1] * 100 
                                    for i in range(1, len(min_val))]
                axes[1, 1].bar(gen, improvement, color='steelblue', edgecolor='black')
                axes[1, 1].axhline(y=0, color='red', linestyle='--', linewidth=1)
                axes[1, 1].set_xlabel('代数', fontsize=11)
                axes[1, 1].set_ylabel('改进率 (%)', fontsize=11)
                axes[1, 1].set_title('每代改进率', fontsize=12)
                axes[1, 1].grid(True, alpha=0.3, axis='y')
            
            plt.tight_layout()
            output_file = output_path / 'convergence_curve.png'
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            print(f"收敛曲线已保存: {output_file}")
            plt.close()


def create_comparison_dashboard(result_files: List[str], 
                                labels: List[str],
                                output_dir: str = "visualization"):
    """
    创建对比仪表盘
    
    Args:
        result_files: 多个结果文件路径
        labels: 对应的标签
        output_dir: 输出目录
    """
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True, parents=True)
    
    # 加载所有结果
    results = []
    for rf in result_files:
        with open(rf, 'r') as f:
            results.append(json.load(f))
    
    fig = plt.figure(figsize=(16, 12))
    fig.suptitle('优化方法对比仪表盘', fontsize=18, fontweight='bold')
    
    # 创建网格布局
    gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
    
    # 提取数据
    modes = labels
    lccs = []
    lers = []
    runtimes = []
    
    for r in results:
        if 'detailed_results' in r:
            lccs.append(r['detailed_results']['weighted_lcc'])
        elif 'lcc' in r:
            lccs.append(r['lcc'])
        else:
            lccs.append(0)
        
        lers.append(r.get('ler', 0))
        runtimes.append(r.get('runtime', 0))
    
    # 1. LCC对比
    ax1 = fig.add_subplot(gs[0, 0])
    colors = plt.cm.Set2(np.linspace(0, 1, len(modes)))
    bars = ax1.bar(modes, lccs, color=colors, edgecolor='black', linewidth=1.5)
    ax1.set_ylabel('LCC (万元)', fontsize=11)
    ax1.set_title('生命周期成本对比', fontsize=12, fontweight='bold')
    ax1.grid(axis='y', alpha=0.3)
    for bar, lcc in zip(bars, lccs):
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height,
                f'{lcc:.1f}', ha='center', va='bottom', fontsize=9)
    
    # 2. LER对比
    ax2 = fig.add_subplot(gs[0, 1])
    bars2 = ax2.bar(modes, lers, color=colors, edgecolor='black', linewidth=1.5)
    ax2.set_ylabel('LER (%)', fontsize=11)
    ax2.set_title('失电率对比', fontsize=12, fontweight='bold')
    ax2.grid(axis='y', alpha=0.3)
    
    # 3. 运行时间对比
    ax3 = fig.add_subplot(gs[0, 2])
    bars3 = ax3.bar(modes, runtimes, color=colors, edgecolor='black', linewidth=1.5)
    ax3.set_ylabel('运行时间 (秒)', fontsize=11)
    ax3.set_title('计算效率对比', fontsize=12, fontweight='bold')
    ax3.grid(axis='y', alpha=0.3)
    for bar, rt in zip(bars3, runtimes):
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width()/2., height,
                f'{rt:.0f}s', ha='center', va='bottom', fontsize=9)
    
    # 4. 综合评分雷达图
    ax4 = fig.add_subplot(gs[1, :2], projection='polar')
    
    # 归一化指标（越小越好，所以取倒数或负值）
    metrics = ['经济性\n(LCC)', '可靠性\n(LER)', '效率\n(时间)']
    
    # 计算得分（归一化到0-100，越高越好）
    max_lcc = max(lccs) if max(lccs) > 0 else 1
    max_ler = max(lers) if max(lers) > 0 else 1
    max_time = max(runtimes) if max(runtimes) > 0 else 1
    
    angles = np.linspace(0, 2 * np.pi, len(metrics), endpoint=False).tolist()
    angles += angles[:1]
    
    for i, (mode, color) in enumerate(zip(modes, colors)):
        scores = [
            (1 - lccs[i] / max_lcc) * 100,  # LCC得分
            (1 - lers[i] / max_ler) * 100,  # LER得分
            (1 - runtimes[i] / max_time) * 100  # 时间得分
        ]
        scores += scores[:1]
        
        ax4.plot(angles, scores, 'o-', linewidth=2, label=mode, color=color)
        ax4.fill(angles, scores, alpha=0.15, color=color)
    
    ax4.set_xticks(angles[:-1])
    ax4.set_xticklabels(metrics, fontsize=10)
    ax4.set_ylim(0, 100)
    ax4.set_title('综合性能评分', fontsize=12, fontweight='bold', pad=20)
    ax4.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))
    ax4.grid(True)
    
    # 5. 推荐方案
    ax5 = fig.add_subplot(gs[1:, 2])
    ax5.axis('off')
    
    # 找出最优方案
    best_idx = np.argmin(lccs)
    best_mode = modes[best_idx]
    
    recommendation_text = f"""
    优化建议
    
    最优方案: {best_mode}
    
    LCC: {lccs[best_idx]:.2f}万元
    LER: {lers[best_idx]:.4f}
    运行时间: {runtimes[best_idx]:.0f}秒
    
    推荐理由:
    • 生命周期成本最低
    • 供电可靠性良好
    • 计算效率可接受
    
    适用场景:
    """
    
    if 'multi_scenario' in best_mode.lower():
        recommendation_text += "• 多气候带/季节性运行\n"
    elif 'multi_objective' in best_mode.lower():
        recommendation_text += "• 需要多目标权衡\n"
    else:
        recommendation_text += "• 单一确定性场景\n"
    
    ax5.text(0.1, 0.9, recommendation_text, 
            transform=ax5.transAxes, fontsize=11,
            verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    # 6. 详细数据表
    ax6 = fig.add_subplot(gs[2, :2])
    ax6.axis('tight')
    ax6.axis('off')
    
    table_data = []
    for i, mode in enumerate(modes):
        table_data.append([
            mode,
            f"{lccs[i]:.2f}",
            f"{lers[i]:.4f}",
            f"{runtimes[i]:.0f}s"
        ])
    
    table = ax6.table(cellText=table_data,
                     colLabels=['优化方法', 'LCC(万元)', 'LER', '运行时间'],
                     cellLoc='center',
                     loc='center',
                     colWidths=[0.3, 0.2, 0.2, 0.2])
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 2)
    
    # 高亮最优行
    for i in range(len(table_data[0])):
        table[(best_idx + 1, i)].set_facecolor('#90EE90')
    
    plt.savefig(output_path / 'comparison_dashboard.png', 
               dpi=300, bbox_inches='tight')
    print(f"对比仪表盘已保存: {output_path / 'comparison_dashboard.png'}")
    plt.close()


def main():
    """主函数 - 示例用法"""
    import argparse
    
    parser = argparse.ArgumentParser(description='统一优化框架可视化工具')
    parser.add_argument('--result', type=str, help='结果JSON文件路径')
    parser.add_argument('--mode', type=str, 
                       choices=['multi_scenario', 'multi_objective', 'convergence', 'all'],
                       default='all',
                       help='可视化模式')
    parser.add_argument('--output', type=str, default='visualization',
                       help='输出目录')
    
    args = parser.parse_args()
    
    print("="*70)
    print("统一优化框架 - 可视化工具")
    print("="*70)
    
    if args.result and Path(args.result).exists():
        print(f"加载结果文件: {args.result}")
        
        if args.mode in ['multi_scenario', 'all']:
            plot_multi_scenario_comparison(args.result, args.output)
        
        if args.mode in ['multi_objective', 'all']:
            plot_pareto_front(args.result, args.output)
        
        if args.mode in ['convergence', 'all']:
            plot_convergence_curve(result_file=args.result, output_dir=args.output)
        
        print("\n可视化完成!")
    else:
        print("请提供有效的结果文件路径")
        print("示例: python visualize_results.py --result results_multi_scenario/optimization_result.json")


if __name__ == "__main__":
    main()
