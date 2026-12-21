#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
最终测试结果可视化
"""

import json
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


def create_clustering_comparison_chart():
    """创建聚类方法对比图"""
    # 数据
    methods = ['K-means', 'Hierarchical', 'DBSCAN']
    lcc = [556.09, 415.85, 669.03]  # 万元
    carbon = [119.0, 119.3, 2.6]  # 吨
    runtime = [1246.8, 1093.0, 2105.1]  # 秒
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('聚类方法对比分析', fontsize=16, fontweight='bold')
    
    colors = ['#3498db', '#2ecc71', '#e74c3c']
    
    # 1. LCC对比
    ax1 = axes[0, 0]
    bars1 = ax1.bar(methods, lcc, color=colors, edgecolor='black', linewidth=1.5)
    ax1.set_ylabel('LCC (万元)', fontsize=12)
    ax1.set_title('生命周期成本对比', fontsize=13, fontweight='bold')
    ax1.grid(axis='y', alpha=0.3)
    
    # 标注最优
    min_idx = np.argmin(lcc)
    bars1[min_idx].set_edgecolor('gold')
    bars1[min_idx].set_linewidth(3)
    
    for bar, val in zip(bars1, lcc):
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height,
                f'{val:.2f}', ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    # 2. 碳排放对比
    ax2 = axes[0, 1]
    bars2 = ax2.bar(methods, carbon, color=colors, edgecolor='black', linewidth=1.5)
    ax2.set_ylabel('年碳排放 (吨)', fontsize=12)
    ax2.set_title('碳排放对比', fontsize=13, fontweight='bold')
    ax2.grid(axis='y', alpha=0.3)
    
    for bar, val in zip(bars2, carbon):
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                f'{val:.1f}', ha='center', va='bottom', fontsize=11)
    
    # 3. 运行时间对比
    ax3 = axes[1, 0]
    bars3 = ax3.bar(methods, runtime, color=colors, edgecolor='black', linewidth=1.5)
    ax3.set_ylabel('运行时间 (秒)', fontsize=12)
    ax3.set_title('计算效率对比', fontsize=13, fontweight='bold')
    ax3.grid(axis='y', alpha=0.3)
    
    for bar, val in zip(bars3, runtime):
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width()/2., height,
                f'{val:.0f}s', ha='center', va='bottom', fontsize=10)
    
    # 4. 综合评分雷达图
    ax4 = axes[1, 1]
    
    # 归一化评分（越高越好）
    max_lcc = max(lcc)
    max_carbon = max(carbon) if max(carbon) > 0 else 1
    max_time = max(runtime)
    
    scores = []
    for i in range(len(methods)):
        score_lcc = (1 - lcc[i] / max_lcc) * 100
        score_carbon = (1 - carbon[i] / max_carbon) * 100
        score_time = (1 - runtime[i] / max_time) * 100
        scores.append([score_lcc, score_carbon, score_time])
    
    metrics = ['经济性\n(LCC)', '环保性\n(Carbon)', '效率\n(Time)']
    angles = np.linspace(0, 2 * np.pi, len(metrics), endpoint=False).tolist()
    angles += angles[:1]
    
    ax4 = plt.subplot(2, 2, 4, projection='polar')
    
    for i, (method, color) in enumerate(zip(methods, colors)):
        score = scores[i] + scores[i][:1]
        ax4.plot(angles, score, 'o-', linewidth=2, label=method, color=color)
        ax4.fill(angles, score, alpha=0.15, color=color)
    
    ax4.set_xticks(angles[:-1])
    ax4.set_xticklabels(metrics, fontsize=10)
    ax4.set_ylim(0, 100)
    ax4.set_title('综合性能评分', fontsize=13, fontweight='bold', pad=20)
    ax4.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))
    ax4.grid(True)
    
    plt.tight_layout()
    plt.savefig('final_clustering_comparison.png', dpi=300, bbox_inches='tight')
    print("聚类对比图已保存: final_clustering_comparison.png")
    plt.close()


def create_ess_config_comparison():
    """创建储能配置对比图"""
    methods = ['K-means', 'Hierarchical', 'DBSCAN']
    
    # 储能配置数据
    ess_data = {
        'LFP_E': [1200.89, 1235.44, 2996.42],
        'LFP_P': [600.44, 140.91, 251.65],
        'VRB_E': [84.71, 11.56, 2.31],
        'VRB_P': [16.94, 2.31, 0.46],
        'H2_E': [116.15, 0.00, 8.45],
        'H2_P': [11.62, 0.41, 0.84],
    }
    
    fig, axes = plt.subplots(2, 3, figsize=(16, 10))
    fig.suptitle('不同聚类方法的最优储能配置对比', fontsize=16, fontweight='bold')
    
    colors = ['#3498db', '#2ecc71', '#e74c3c']
    
    positions = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2)]
    titles = ['LFP容量(kWh)', 'LFP功率(kW)', 'VRB容量(kWh)', 
              'VRB功率(kW)', 'H2容量(kWh)', 'H2功率(kW)']
    keys = ['LFP_E', 'LFP_P', 'VRB_E', 'VRB_P', 'H2_E', 'H2_P']
    
    for (row, col), title, key in zip(positions, titles, keys):
        ax = axes[row, col]
        bars = ax.bar(methods, ess_data[key], color=colors, edgecolor='black', linewidth=1.5)
        ax.set_ylabel(title.split('(')[0], fontsize=11)
        ax.set_title(title, fontsize=12, fontweight='bold')
        ax.grid(axis='y', alpha=0.3)
        
        for bar, val in zip(bars, ess_data[key]):
            height = bar.get_height()
            if height > 0:
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{val:.1f}', ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    plt.savefig('final_ess_config_comparison.png', dpi=300, bbox_inches='tight')
    print("储能配置对比图已保存: final_ess_config_comparison.png")
    plt.close()


def create_summary_table():
    """创建汇总表格图"""
    fig, ax = plt.subplots(figsize=(14, 8))
    ax.axis('tight')
    ax.axis('off')
    
    # 数据
    methods = ['K-means', 'Hierarchical', 'DBSCAN', '多目标优化\n(NSGA-II)']
    lcc = ['556.09', '415.85', '669.03', '1514.53']
    ler = ['0.0000%', '0.0000%', '0.0000%', '0.0000%']
    carbon = ['119.0', '119.3', '2.6', '0.0']
    runtime = ['1246.8s', '1093.0s', '2105.1s', '25.1s']
    typical_days = ['3', '3', '4', '3']
    
    table_data = list(zip(methods, typical_days, lcc, ler, carbon, runtime))
    
    table = ax.table(
        cellText=table_data,
        colLabels=['方法', '典型日数', 'LCC(万元)', 'LER', '碳排放(吨)', '运行时间'],
        cellLoc='center',
        loc='center',
        colWidths=[0.2, 0.15, 0.15, 0.15, 0.15, 0.2]
    )
    
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1, 3)
    
    # 高亮最优行（Hierarchical）
    for i in range(6):
        table[(2, i)].set_facecolor('#90EE90')
        table[(2, i)].set_text_props(fontweight='bold')
    
    # 设置表头样式
    for i in range(6):
        table[(0, i)].set_facecolor('#4472C4')
        table[(0, i)].set_text_props(color='white', fontweight='bold')
    
    plt.title('综合测试结果汇总', fontsize=16, fontweight='bold', pad=20)
    plt.savefig('final_summary_table.png', dpi=300, bbox_inches='tight')
    print("汇总表格已保存: final_summary_table.png")
    plt.close()


def main():
    print("="*70)
    print("生成最终测试结果可视化")
    print("="*70)
    
    create_clustering_comparison_chart()
    create_ess_config_comparison()
    create_summary_table()
    
    print("\n" + "="*70)
    print("所有图表生成完成!")
    print("="*70)
    print("\n生成的文件:")
    print("  1. final_clustering_comparison.png - 聚类方法对比")
    print("  2. final_ess_config_comparison.png - 储能配置对比")
    print("  3. final_summary_table.png - 汇总表格")


if __name__ == "__main__":
    main()
