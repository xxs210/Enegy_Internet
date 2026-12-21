# 交直流混合微电网储能容量优化配置

双层优化框架（外层启发式 + 内层LP），对5种储能（LFP/VRB/H2/SC/FW）进行容量和功率最优配置。黑龙江大庆地区。

## 网络与镜像

- **GitHub 在此网络被封锁**（HTTPS/SSH/WebFetch 均不可达）
- 克隆/拉取 GitHub 仓库统一使用 kkgithub.com 镜像：
  ```
  git clone https://kkgithub.com/org/repo.git
  ```
- 安装 skill 也用同样方式

## 语言

- 默认用简体中文回复

## 项目结构速查

```
中期改进/     ← 【当前活跃】灵敏度分析+多目标Pareto前沿
  src/
    cb_carbon_tax_scan.py          ← CB+碳税灵敏度扫描 (PSO)
    weighted_pareto.py             ← 加权和+PSO Pareto前沿 (并行)
    nsga2_multiobj.py              ← NSGA-II多目标 (尝试, 收敛不佳)
    solvers_pso_de.py              ← 修改版 PSO (每代保存best_genes)
    fig_cb_sensitivity.py          ← CB灵敏度出图 (10张)
    fig_weighted_pareto.py         ← Pareto前沿出图 (5张)
    fig_dispatch_evolution.py      ← 调度演化出图 (4张)
    fig_pareto.py                  ← NSGA-II Pareto出图 (7张)
  figures/                   ← 26张 300dpi PNG (CB/Pareto/调度)
  04_运行日志/
    cb_sensitivity_results.json    ← CB扫描12点 × 30代 × 11维
    weighted_pareto_results.json   ← 21权重 × 15代 × 11维, 7个Pareto解
    nsga2_pareto_results.json      ← NSGA-II 50代 × 50个体
  00_工作计划.md
  02_NSGA-II问题分析.md

实验重新设计/   ← 基线实验 (5阶段递进，已完成)
  src/                          ← 原始求解器代码
  04_运行日志/                  ← 阶段1-5运行结果
  00_参数溯源手册.md ~ 04_系统建模.md

实验结果_v3/   ← v3系统实验 + 典型日数据 (K-means)
```

## 已安装 Skills

- `pptx` — 创建/编辑 .pptx 文件
- `neat-freak` — 会话结束后知识同步
- `nature-figure` — 投稿级科学图表 (matplotlib)
- `nature-writing` — Nature风格学术写作

## 关键技术参数

- 时间步长：Δt = 0.25h（15分钟），每日96点
- 项目周期：T_proj = 20年
- TOU电价：谷0.35 / 平0.70 / 峰1.20 / 尖峰1.50 元/kWh
- 售电价：0.30 元/kWh（低于谷时购电，防止套利）
- 碳排放因子：0.785 kgCO2/kWh
- LER 惩罚（经2026-05-15从头校准）：LER ≤ 1% 时不罚；超过则 `C_LER = 1e6 + 5e6 × (LER − 0.01)`。1e6 通过 LFP 容量扫描确定下界（详见 `实验重新设计/03_调试推演记录.md`）
- 内层LP惩罚：失电10元/kWh / 弃光0.1元/kWh / 循环0.01元/kWh

## 深入文档指针

| 需要了解 | 去看 |
|---------|------|
| **当前活跃实验（中期改进）** | |
| 工作计划与完整方案 | 中期改进/00_工作计划.md |
| CB灵敏度分析结果 | 中期改进/04_运行日志/cb_sensitivity_results.json |
| 加权Pareto前沿结果 | 中期改进/04_运行日志/weighted_pareto_results.json |
| NSGA-II问题诊断 | 中期改进/02_NSGA-II问题分析.md |
| 图表目录 | 中期改进/figures/ (26张) |
| **基线实验（参考）** | |
| 实验逻辑与阶段递进 | 实验重新设计/01_实验逻辑总览.md |
| 全部数学模型 | 实验重新设计/02_数学模型完整推导.md |
| 每个参数的值+来源 | 实验重新设计/00_参数溯源手册.md |
| 参数整定全过程 | 实验重新设计/03_调试推演记录.md |
| **历史实验（参考）** | |
| 完整项目结构 | README.md |
| v1-v3设计思路与演进 | 项目回顾.md |
| 常见概念问答 | 对话问答总结.md |
