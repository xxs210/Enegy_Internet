# 交直流混合微电网储能容量优化配置 — PPT 大纲（模型构建版）

> 重点：每个设计决策的 WHY，以及代码层面如何体现

---

## 第1页 · 封面

- 标题：交直流混合微电网储能容量优化配置
- 副标题：模型构建、求解策略与全寿命周期成本最小化
- 标签：11维决策空间 | 5种储能 | 双层耦合 | MILP→LP松弛 | 3算法交叉验证

---

## 第2页 · 目录（10项）

| 序号 | 内容 |
|------|------|
| 01 | 问题定义：为什么这是一个双层问题 |
| 02 | 系统架构：交直流混合如何在代码中建模 |
| 03 | 外层模型：启发式搜索的11维决策空间 |
| 04 | 内层模型：LP的变量、约束与目标函数 |
| 05 | 双层耦合：外层→内层的数据流与闭包设计 |
| 06 | 关键工程决策1：MILP→LP松弛 |
| 07 | 关键工程决策2：LER惩罚函数校准 |
| 08 | 关键工程决策3：LP模板缓存机制 |
| 09 | 数据预处理：从365天到典型日 |
| 10 | 模型演进：v1→v2→v3各阶段的模型变化 |
| 11 | 碳约束与老化：两个扩展维度的建模 |
| 12 | 多算法交叉验证：为什么需要三种算法 |
| 13 | 跨区域压力测试：模型泛化能力验证 |
| 14 | 核心结果与模型启示 |

---

## 第3页 · 问题定义：为什么这是一个双层问题

### 3.1 问题的本质

> 每种储能该配多大容量(E)、多大功率(P)，才能在 LER≤1% 的前提下，实现 20 年 LCC 最低？

这个问题天然是两个层次的嵌套：

| 层次 | 问题 | 时间跨度 | 决策粒度 |
|------|------|---------|---------|
| **容量配置** | "装多少" | 20年（规划） | 一次性决策 |
| **运行调度** | "怎么用" | 24小时（运行） | 每15分钟 |

### 3.2 为什么不能放在一层求解

如果单层同时优化：**20年 × 365天 × 96个时间点 ≈ 70万个时间步**，每个时间步有充放电功率、SOC、购售电等变量，总变量数超过百万。这在计算上不可行。

更关键的是——外层LCC关于容量是非凸非光滑的（投资成本分段、LER约束不光滑），内层在给定容量后却是严格的线性规划。**同一套数学工具无法高效处理两种不同性质的问题。**

### 3.3 为什么外层用启发式、内层用精确求解

**外层为什么必须用启发式（GA/PSO/DE）**：

```python
# LCC 关于容量的关系复杂，传统梯度方法无法处理：
total_lcc = (total_inv_cost + total_om_cost + total_rep_cost
             - total_res_value + total_running_cost_lifetime)

# LER 约束不光滑，使用惩罚函数法：
if total_weighted_ler > 0.01:
    total_lcc += 1e8 + 5e7 * (total_weighted_ler - 0.01)
```

- 投资成本是容量×单价，看似线性，但更换次数是寿命的函数，寿命又依赖于运行结果——形成嵌套非线性
- LER 惩罚是分段函数（超过1%触发，否则为0），不可导
- 11维搜索空间（5E+5P+1Grid），有多个局部最优

**内层为什么可以用线性规划**：

给定外层配置的 E 和 P 后：
- 充放电功率 ≤ min(P_rated, E × C-rate) → 线性不等式
- SOC 更新：SOC(t) = SOC(t-1) + η·Pc·Δt − Pd/η·Δt → 线性等式
- 功率平衡：Ppv + Σ(Pd−Pc) + P_buy − P_sell + P_shortage = P_load + P_curtailment → 线性等式
- 目标函数：购电成本 + 惩罚项 − 售电收入 → 线性函数

**所有约束和目标在给定容量后全部是线性的。**

---

## 第4页 · 系统架构：交直流混合如何在代码中建模

### 4.1 物理架构 → 代码映射

直流侧（能量型储能）vs 交流侧（功率型储能）的区别，在代码中**不是通过拓扑约束**体现的，而是通过 **参数差异** 体现：

```python
# bilevel_solver_v3.py:27-58 — 13个参数定义了每种储能的物理特性
SYSTEM_PARAMS = {
    "LFP_Battery": {      # ← 直流侧 | 能量型
        "INV_COST_PER_KWH": 850,      # 单位能量成本最低 → 主力
        "CHARGE_RATE_MAX": 0.5,       # C-rate=0.5，2小时充满
        "DISCHARGE_RATE_MAX": 0.5,    # 覆盖光伏波动时间尺度
        "EFFICIENCY_CHARGE": 0.9,     # 效率较高
        "LIFE_SPAN_YEARS": 10,        # 日历寿命10年
    },
    "Supercapacitor": {   # ← 交流侧 | 功率型
        "INV_COST_PER_KWH": 10000,    # 单位能量成本极高 → 不适合大容量
        "CHARGE_RATE_MAX": 10,        # C-rate=10，6分钟充满
        "DISCHARGE_RATE_MAX": 10,     # 极高功率密度
        "EFFICIENCY_CHARGE": 0.95,    # 效率极高
        "LIFE_SPAN_YEARS": 20,        # 几乎不老化
    },
}
```

### 4.2 交直流差异的关键参数对比

| 参数 | LFP（DC侧能量型） | SC（AC侧功率型） | 模型中的效果 |
|------|-------------------|-------------------|-------------|
| INV_COST_PER_KWH | 850 | 10000 | LFP倾向大E，SC倾向小E |
| CHARGE_RATE_MAX | 0.5 | 10 | SC可用极小E实现大P |
| EFFICIENCY | 0.9 | 0.95 | SC充放电损耗更小 |
| LIFE_SPAN | 10年 | 20年 | SC更换成本更低 |
| SOC_MIN/MAX | 0.2-0.9 | 0.01-0.99 | SC可用容量比例更大 |

### 4.3 为什么不在约束中区分 AC/DC 母线

功率平衡约束是**聚合等式**，不区分母线：

```python
# bilevel_solver_v3.py:193-202
def power_balance_inner(model, tp):
    total_ess_net_power = sum(
        model.P_ES_discharge[ess, tp] - model.P_ES_charge[ess, tp]
        for ess in model.ESS_TYPES   # ← 5种储能聚合在一起，不区分DC/AC
    )
    return (P_pv_current + total_ess_net_power
            + model.P_grid_buy[tp] - model.P_grid_sell[tp]
            + model.P_shortage[tp]
            == P_LOAD_typical[td_index, tp] + model.P_curtailment[tp])
```

**为什么没有 DC/AC 母线分离约束？**
- 转换效率损失已经隐含在各储能的 η_charge/η_discharge 中
- 引入母线分离需要新增变量（DC/AC 变换器功率流），增加模型复杂度
- 在当前 15min 分辨率下，变换器动态（<1s）可以忽略
- **这是模型的简化假设，也是未来改进方向之一（见第14页）**

**实际体现**：交直流差异通过参数让优化器"自然选择"
- LFP 低单位成本 + 中等 C-rate → 优化器倾向配大 E
- SC 极高单位成本 + 极高 C-rate → 优化器倾向配极小 E 甚至 0
- 结果：所有场景 LFP 容量占比 > 99%，SC/FW 几乎不配置

---

## 第5页 · 外层模型：11维搜索空间与进化策略

### 5.1 基因型 → 表现型映射

```python
# bilevel_solver_v3.py:286-302
# 11个基因：5个E容量 + 5个P功率 + 1个电网容量
for i, ess_type in enumerate(ESS_TYPE_LIST):
    toolbox.register(f"attr_e_cap_{i}", random.uniform,
                     0, ESS_SEARCH_RANGES[ess_type]["E_MAX"])  # 基因 0-4
for i, ess_type in enumerate(ESS_TYPE_LIST):
    toolbox.register(f"attr_p_cap_{i}", random.uniform,
                     0, ESS_SEARCH_RANGES[ess_type]["P_MAX"])  # 基因 5-9
toolbox.register("attr_p_grid_max", random.uniform,
                 0, GRID_SEARCH_RANGE["P_GRID_MAX"])           # 基因 10
```

### 5.2 搜索范围的设计依据

| 储能 | E_MAX | P_MAX | 设计依据 |
|------|-------|-------|---------|
| LFP | 6000 kWh | 800 kW | 约1个标准集装箱电池容量 |
| VRB | 2000 kWh | 500 kW | 钒液流电池能量密度较低 |
| H2 | 3000 kWh | 800 kW | 储氢+燃料电池系统 |
| SC | 500 kWh | 200 kW | 超级电容能量密度极低 |
| FW | 1000 kWh | 400 kW | 飞轮机械储能 |
| Grid | — | 500 kW | 并网点容量约束，超过需升级变压器 |

### 5.3 C-rate 合理性修正（基因→表现型的约束）

```python
# bilevel_solver_v3.py:310-314
# 防止优化器选择"小容量+大功率"的物理不可能配置
for ess_type in ESS_TYPE_LIST:
    max_rate = max(SYSTEM_PARAMS[ess_type]["CHARGE_RATE_MAX"],
                   SYSTEM_PARAMS[ess_type]["DISCHARGE_RATE_MAX"])
    if e_cap_values[ess_type] > 0 and p_cap_values[ess_type] > e_cap_values[ess_type] * max_rate:
        p_cap_values[ess_type] = e_cap_values[ess_type] * max_rate
```

这个修正确保了比如 1kWh 的 SC 最多输出 10kW（C-rate=10），而不是 200kW。没有这个修正，GA 可以生成物理上不可能的个体。

### 5.4 遗传算子参数选择

| 参数 | 值 | 为什么 |
|------|-----|--------|
| 种群大小 | 30 | 平衡多样性与计算量（每次评估需解3次LP） |
| 迭代代数 | 25 | 经验收敛所需代数（适应度曲线在此后进入平台期） |
| 交叉概率 | 0.7 | Blend交叉(α=0.5)，充分混合亲本基因 |
| 变异概率 | 0.3 | 高于常规(0.1-0.2)以维持种群多样性 |
| 精英保留 | 2 | 保证单调不退化，防止最优解在选择中丢失 |
| 锦标赛大小 | 3 | 适中的选择压力，避免过早收敛 |

---

## 第6页 · 内层模型：LP的完整数学结构

### 6.1 完整变量表

| 变量 | 类型 | 维度 | 含义 |
|------|------|------|------|
| P_charge | 连续≥0 | 5ESS × 96T | 每种储能每个时刻充电功率 |
| P_discharge | 连续≥0 | 5ESS × 96T | 放电功率 |
| SOC | 连续≥0 | 5ESS × 96T | 荷电状态（kWh） |
| P_curtailment | 连续≥0 | 96T | 弃光功率 |
| P_shortage | 连续≥0 | 96T | 失电功率（松弛变量） |
| P_grid_buy | 连续≥0 | 96T | 从电网购电 |
| P_grid_sell | 连续≥0 | 96T | 向电网售电 |

**总计：5×3×96 + 4×96 = 1824 个连续变量**

### 6.2 完整约束表

| # | 约束名 | 数学表达式 | 类型 | 数量 |
|---|--------|-----------|------|------|
| C1 | 充电功率上限 | Pc(ess,t) ≤ P_rated(ess) | ≤ | 5×96=480 |
| C2 | 放电功率上限 | Pd(ess,t) ≤ P_rated(ess) | ≤ | 5×96=480 |
| C3 | 充电C-rate | Pc(ess,t) ≤ E(ess) × CR_max | ≤ | 5×96=480 |
| C4 | 放电C-rate | Pd(ess,t) ≤ E(ess) × DR_max | ≤ | 5×96=480 |
| C5 | SOC更新 | SOC(t)=SOC(t-1)+ηc·Pc·Δt−Pd/ηd·Δt | = | 5×96=480 |
| C6 | SOC下界 | SOC(ess,t) ≥ E(ess)·SOC_min | ≥ | 5×96=480 |
| C7 | SOC上界 | SOC(ess,t) ≤ E(ess)·SOC_max | ≤ | 5×96=480 |
| C8 | 购电上限 | P_buy(t) ≤ P_grid_max | ≤ | 96 |
| C9 | 售电上限 | P_sell(t) ≤ P_grid_max | ≤ | 96 |
| C10 | 功率平衡 | Ppv+Σ(Pd−Pc)+P_buy−P_sell+P_short = P_load+P_curt | = | 96 |

**总计约 3648 个约束（不含碳预算时）**

### 6.3 目标函数：5项成本的线性组合

```python
# bilevel_solver_v3.py:125-147
def inner_obj_rule(model):
    # ① 失电惩罚：1000元/kWh — 保证优先满足负载
    shortage_cost = Σ P_shortage(t) × 1000 × 0.25h

    # ② 弃光惩罚：0.1元/kWh — 鼓励消纳光伏
    curtailment_cost = Σ P_curtailment(t) × 0.1 × 0.25h

    # ③ 购电成本：TOU分时电价
    grid_buy_cost = Σ P_buy(t) × TOU_Price(t) × 0.25h

    # ④ 售电收入（负号=减少总成本）
    grid_sell_revenue = Σ P_sell(t) × 0.30 × 0.25h

    # ⑤ 循环老化惩罚：0.01元/kWh吞吐量
    cycling_penalty = Σ (Pc+Pd) × 0.01 × 0.25h

    return shortage + curtailment + buy - sell + cycling
```

**惩罚系数的层级设计**：失电 1000 >> 购电 0.35~1.50 >> 循环 0.01 >> 弃光 0.1

这确保了优化器的优先级链：先保负载 → 再省电费 → 再减老化 → 最后消纳光伏。

### 6.4 TOU电价的数学模型

```python
# bilevel_solver_v3.py:83-103
# 6时段分时电价，15分钟插值到96点
TOU_PRICES[h] = {
    0.35  if 23≤h or h<7,      # 谷时 23:00-07:00 (8h)
    0.70  if 7≤h<10,            # 平时 07:00-10:00 (3h)
    1.20  if 10≤h<15,           # 峰时 10:00-15:00 (5h)
    0.70  if 15≤h<18,           # 平时 15:00-18:00 (3h)
    1.50  if 18≤h<21,           # 尖峰 18:00-21:00 (3h)
    0.35  if 21≤h<23,           # 谷时 21:00-23:00 (2h)
}
GRID_SELL_PRICE = 0.30  # 固定售电价，低于谷时购电0.35 → 防止套利
```

**为什么售电价 0.30 < 谷时购电 0.35？**
- 早期版本售电价 0.40 → 优化器发现"谷时大量购电、峰时高价售出"套利 → LCC为负数
- 降至 0.30 → 任何时刻"买来再卖"都亏本 → 售电只能来自多余光伏 → 模型符合物理实际

---

## 第7页 · 双层耦合：外层→内层的数据流

### 7.1 耦合机制

```
外层GA生成个体(11维基因)
  → decode: [E_LFP,..., P_LFP,..., P_grid]
  → C-rate修正
  → 对每个典型日 td_index:
      内层LP求解 solve_inner_model(td_index, E_dict, P_dict, P_grid)
        → 返回: 日运行成本, LER, 购售电量
  → 加权聚合: Σ w_td × inner_cost_td
  → 计算 LCC = INV + OM + REP − RES + Σ(w×inner)×365×20
  → 加 LER 惩罚 (if LER>1%)
  → 返回适应度值 (LCC,)
外层GA根据适应度选择/交叉/变异
```

### 7.2 代码中的关键闭合循环

```python
# bilevel_solver_v3.py:305-356 — evaluate_individual
def evaluate_individual(individual):
    # 步1: 基因解码
    e_cap_values = {ess: individual[i] for i, ess in enumerate(ESS_TYPE_LIST)}
    p_cap_values = {ess: individual[i+5] for i, ess in enumerate(ESS_TYPE_LIST)}

    # 步2: 计算固定成本（外层直接计算，不需要LP）
    total_inv_cost = Σ (INV_COST_PER_KWH×E + INV_COST_PER_KW×P)
    total_om_cost = Σ (OM_COST×E × 365 × 20年)

    # 步3: 对每个典型日调用内层LP（这是计算瓶颈）
    for td_index in range(num_typical_days):
        inner_cost, ler, _, _, _ = solve_inner_model(
            td_index, e_cap_values, p_cap_values, p_grid_max,
            P_PV_typical, P_LOAD_typical
        )
        total_running_cost += weights[td_index] * inner_cost
        total_weighted_ler += weights[td_index] * ler

    # 步4: 聚合为20年LCC
    total_lcc = (total_inv_cost + total_om_cost + total_rep_cost
                 - total_res_value + total_running_cost * 365 * 20)

    # 步5: LER惩罚
    if total_weighted_ler > 0.01:
        total_lcc += 1e8 + 5e7 * (total_weighted_ler - 0.01)

    return (total_lcc,)
```

### 7.3 求解器的"容错"设计

```python
# bilevel_solver_v3.py:205-244
solver.options['tmlim'] = 10  # 单次LP超时10秒

# 同时接受 optimal 和 feasible:
if (results.solver.termination_condition == optimal or
    results.solver.termination_condition == feasible):
    # 使用结果
else:
    inner_cost = 1e10  # 不可行 → 极大惩罚，GA自然淘汰该个体
    ler = 1.0
```

**为什么接受 feasible 而不坚持 optimal？**
- GA 只需评估个体优劣，近似可行解已足够
- 单次GA评估30个体×3典型日=90次LP，等待全部optimal会极大拖慢进化

---

## 第8页 · 关键工程决策1：MILP→LP松弛

### 8.1 问题：为什么最初是MILP

v1 引入了 0-1 变量约束"同一时刻不能既充电又放电"：

```
y_charge(ess,t) + y_discharge(ess,t) ≤ 1   (y ∈ {0,1})
P_charge(ess,t) ≤ y_charge(ess,t) × M
P_discharge(ess,t) ≤ y_discharge(ess,t) × M
```

这是 MILP，GLPK 求解 5-10秒/次，GA需300次评估 → 25-50分钟/代

### 8.2 松弛：去掉0-1变量

将 y ∈ {0,1} 松弛为 y ∈ [0,1]，MILP → LP。

### 8.3 为什么松弛不破坏正确性

**关键物理事实：充放电效率均 < 100%**

如果优化器同时充放电 1kW：
- 充电 1kW → SOC +0.9kW（ηc=0.9）
- 放电 1kW → SOC −1.11kW（1/ηd=1/0.9=1.11）
- 净效果：SOC 减少 0.21kW，购电成本增加，没有任何好处

**目标函数（最小化成本）会自动规避"同时充放电"。**

### 8.4 什么情况会失效

如果某储能的充放电效率 = 100%（理想储能），优化器可能同时充放电来满足功率平衡而不产生净成本。但实际储能效率都 < 100%，所以松弛始终安全。**如果代码中错误地将效率设为1.0，松弛会静默失效。**

### 8.5 效果

实测 LP 松弛结果与 MILP 差异 < 1%，单次求解速度从 5-10秒 → 0.05-0.3秒，GA整体加速 10倍以上。

---

## 第9页 · 关键工程决策2：LER惩罚函数的校准

### 9.1 惩罚函数形式

```
LCC_penalized = LCC                         if LER ≤ 1%
              = LCC + 1e8 + 5e7×(LER−0.01)  if LER > 1%
```

**为什么用惩罚函数而不是硬约束？**
- GA 的变异和交叉会产生违反 LER 约束的个体
- 如果用硬约束直接淘汰，种群可能损失大量遗传多样性
- 惩罚函数让"轻微违反约束"的个体仍有机会参与进化

### 9.2 惩罚系数校准的失败教训

**第一版惩罚基数 = 1e6 (100万元)**：

```
零储能方案：LER=60%，LCC = 0（无投资）+ 1e6（惩罚）= 100万元
装LFP方案：LER=1%，LCC = 296万元（投资）+ 0（无惩罚）= 296万元
→ GA选择：零储能！因为 100万 < 296万
```

**修正后惩罚基数 = 1e8 (1亿元)**：

```
零储能方案：LER=60%，LCC = 0 + 1e8 + 5e7×0.59 ≈ 1.3亿元
装LFP方案：LER=1%，LCC = 296万元
→ GA选择：装LFP！因为 296万 << 1.3亿
```

### 9.3 校准原则

**惩罚的"价格"必须远大于"解决问题"的成本。**

如果避免 1% LER 需要 100 万储能投资，那么违反 1% LER 的惩罚必须 >> 100 万。1e8（1亿）远大于投资成本，确保了 LER 约束的严肃性。

---

## 第10页 · 关键工程决策3：LP模板缓存机制

### 10.1 问题

Phase 2（碳约束）切换到 scipy highs 求解器。GA 每次迭代评估 30 个体，每个体对 3 个典型日求解 LP，需 90 次 LP。如果每次都从头构建 scipy 稀疏矩阵（A_ub, A_eq, c），开销巨大。

### 10.2 缓存策略

```python
# bilevel_solver_v3_carbon.py:109-222（伪代码还原）
_LP_TEMPLATE_CACHE = {}

def solve_inner_model(td_index, e_cap, p_cap, p_grid, ...):
    # 识别活跃储能（容量>0.01 且 功率>0.01）
    active_ess = [ess for ess in ESS_TYPE_LIST
                  if e_cap[ess] > 0.01 and p_cap[ess] > 0.01]
    cache_key = (tuple(active_ess), has_carbon_budget)

    # 模板不存在时才构建
    if cache_key not in _LP_TEMPLATE_CACHE:
        _LP_TEMPLATE_CACHE[cache_key] = _build_lp_template(
            active_ess, N_T=96, dt=0.25, has_carbon_budget=has_cb
        )

    tpl = _LP_TEMPLATE_CACHE[cache_key]

    # 热替换：只更新b_ub/b_eq的数值，A/c不变
    for i, key in enumerate(tpl['ub_b_map']):
        if key[0] == 'p_cap':      b_ub[i] = p_cap[key[1]]
        if key[0] == 'e_cap_cr':   b_ub[i] = e_cap[a] * C_RATE_MAX
        if key[0] == 'carbon_budget': b_ub[i] = carbon_budget_daily

    result = linprog(c, A_ub=tpl['A_ub'], b_ub=b_ub, ...)
```

### 10.3 为什么缓存键用"活跃储能组合"

不同个体可能激活不同的储能类型。比如：
- 个体A：E_SC=500kWh, P_SC=200kW → SC参与LP → 变量维度大
- 个体B：E_SC=0.001kWh, P_SC=0 → SC不参与LP → 变量维度小

缓存键区分这两种情况，各自缓存各自的模板。

### 10.4 效果

单次LP从约0.3秒（从头构建+求解）降至 < 0.05秒（仅热替换+求解），对 GA 3600次LP（40个体×30代×3典型日）总体运行时间影响显著。

---

## 第11页 · 数据预处理：从365天到典型日

### 11.1 为什么需要场景削减

365天 × 96时间点 → 如果每次都评估365天，GA需解 30×25×365=273,750 次LP，不可行。

→ 压缩为 3-4 个典型日，每个带权重，代表全年中有多少天和它类似。

### 11.2 Z-score 清洗 vs 3σ

| 方法 | 操作 | 结果 |
|------|------|------|
| v1: 3σ | 日总出力偏离 > 3σ → 删整天 | 阴雨天全部删除 |
| v2+: Z-score | 逐时间点检测 \|Z\|>4 | 只修传感器异常，保留极端天气 |

**为什么这个差异至关重要？**
- 优化器只能优化它"见过"的场景
- 没见过极端天气 → 配的储能刚好够晴天 → 极端天气即断电
- Z-score 保留的极端天气日虽权重低，但约束了优化的下界

### 11.3 三种聚类方法的模型选择逻辑

| 方法 | 数学原理 | 隐式假设 | 权重效果 |
|------|---------|---------|---------|
| K-means | min ΣΣ‖x−μ‖² | 球形簇、大小相似 | 均衡 → 保守 |
| 层次(Ward) | min Δ(A,B) 合并 | 层次结构 | 可能极度集中 |
| DBSCAN | 密度可达 | 任意形状簇 | 极端倾斜 |

**核心洞察：权重分布是连接数据预处理和优化结果的隐性变量。**
- K-means 权重均衡 → 优化器必须同时照顾所有场景 → 高 LCC
- DBSCAN 权重极端倾斜 → 优化器几乎忽略极端天气 → 低 LCC 但高风险

---

## 第12页 · 模型演进：v1→v2→v3

### 12.1 各阶段模型层面的变化

| 阶段 | 模型变化 | 新增变量 | 新增约束 | LCC(最优) |
|------|---------|---------|---------|----------|
| v1 | 基础双层 | 1800 LP变量 | 3200约束 | 523.86万 |
| v2 | 数据方法对比 | 不变 | 不变 | 467万（层次） |
| v3 P1 | +电网交互 | +P_buy/sell (192) | +C8,C9 (192) | 338万 |
| v3 P2 | +碳约束 | 不变 | +碳预算(1) | 613万(KM,CB=800) |
| v3 P3 | +动态寿命 | +AGING_COEFF系数 | 不变(LP)，外层重写 | 615万(KM,动态) |
| v3 P4 | +算法对比 | 不变 | 不变 | 412.91万(PSO+Hier) |

### 12.2 关键变化在代码中的体现

**v2→v3 P1**：`solve_inner_model` 新增 P_grid_buy/sell 变量和约束

**P1→P2**：Pyomo/GLPK → scipy highs + 模板缓存，碳税内化到目标函数 c[idx_buy(t)] += 0.785×0.25×0.05

**P2→P3**：外层 `compute_dynamic_lifespan()` + 内层 c[idx_charge] += AGING_COEFF × dt

**P3→P4**：`evaluate_individual` → `evaluate_solution`（求解器与评估解耦，PSO和DE共用同一个评估函数）

---

## 第13页 · 多算法交叉验证与泛化能力

### 13.1 为什么需要三种算法

启发式算法都是随机搜索，有随机性就有局部最优风险。三种算法有不同的搜索偏好：

| 算法 | 搜索机制 | 收敛特性 |
|------|---------|---------|
| GA | 种群+交叉→基因重组 | 收敛快、稳定 |
| PSO | 个体/全局最优引导 | 全局搜索最强 |
| DE | 差分向量驱动 | 收敛慢、易早熟 |

如果三个算法结果接近 → 都找到了全局最优。如果差异大 → 某些算法陷入局部最优 → 需要调参。

### 13.2 结果

GA 最优 415.85万，PSO 最优 412.91万（全局最优），DE 最优 557.28万。

GA和PSO结果接近（差0.7%），说明这确实是全局最优附近。DE差距大（+35%），说明DE参数(F=0.8, CR=0.9)可能不适合本问题。

### 13.3 跨区域压力测试：模型的泛化能力

在4种气候区域上运行相同的双层优化框架，所有场景 LER = 0%。

**为什么这很重要？** 说明模型不是"对大庆过拟合"，而是确实能在不同辐照条件下找到满足可靠性约束的最优配置。Desert 场景 LCC 跨度极大（142-755万）→ 高辐照场景对聚类方法选择极度敏感 → 这是模型的一个局限。

---

## 第14页 · 模型的局限与改进方向

### 14.1 当前模型的简化假设

| 简化假设 | 潜在影响 | 改进方向 |
|---------|---------|---------|
| 不区分AC/DC母线的独立约束 | 变换器损耗未精确建模 | 引入DC/AC变换器变量和效率约束 |
| 15分钟时间分辨率 | SC/FW的秒级优势无法体现 | 提升到1分钟分辨率 |
| 确定性典型日 | 未刻画光伏出力不确定性 | 随机规划/场景树/鲁棒优化 |
| LER总是0% | 多目标退化为单目标 | 放宽电网容量约束，展现真帕累托前沿 |
| 氢储能简化建模 | 电解槽+储氢+燃料电池三子系统未分离 | 三阶段氢储能模型 |
| 单微网独立优化 | 未考虑多微网互联 | 多微网博弈/市场均衡模型 |

### 14.2 每个改进的优先级

**高优先级**：放宽电网约束展示帕累托前沿（只需改参数，效果立竿见影）

**中优先级**：1分钟分辨率（能揭示SC/FW的价值，可能改变储能选型结论）

**长线研究**：随机规划 + 鲁棒优化 + 多微网互联

---

## 关键数据速查卡（备用页）

| 指标 | 值 |
|------|-----|
| 全局最优 LCC | 412.91 万元 |
| 最优配置 | LFP: 1235kWh / 141kW, Grid: 276kW, 其他≈0 |
| 日均综合成本 | ~570 元/天 |
| LP变量规模 | 1824 连续变量 × 3典型日 |
| LP约束规模 | ~3648 约束 |
| 外层搜索空间 | 11维连续 |
| 聚类方法 | K-means / Hierarchical(Ward) / DBSCAN |
| 外层算法 | GA / PSO / DE |
| 跨区域场景 | 大庆 / Desert / Nordic / Monsoon |
| 实验 Phase | 电网交互 → 碳排放 → 动态寿命 → 算法对比 |

---

> **配合源码**：`实验结果_v3/src/bilevel_solver_v3.py` (106-356行是内层+外层的核心)
> **配合数据**：`实验结果_v3/06_数据/phase1-4_comparison.json`
> **配合图表**：`实验结果_v3/05_图表/` 21张图
