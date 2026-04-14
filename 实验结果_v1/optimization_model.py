import pyomo.environ as pyo
import pandas as pd
import numpy as np

# --- 1. 系统参数定义 ---
# 根据您的文档，定义五种储能技术类型及其初始参数

# 储能技术名称映射，方便引用
ESS_TYPES = {
    "LFP_Battery": "磷酸铁锂电池",
    "VRB_Battery": "全钒液流电池",
    "H2_FuelCell": "氢燃料电池",
    "Supercapacitor": "超级电容",
    "Flywheel": "飞轮储能"
}

# 示例参数 (需要根据实际研究数据进行填充和调整)
# 这些参数将作为模型优化的输入
SYSTEM_PARAMS = {
    # 储能技术成本参数 (单位：元/kWh 或 元/kW)
    "LFP_Battery": {
        "INV_COST_PER_KWH": 850,  # 初始投资成本 元/kWh
        "INV_COST_PER_KW": 500,   # 初始投资成本 元/kW (功率部分)
        "OM_COST_PER_KWH_DAILY": 0.001, # 日运维成本 元/kWh
        "REP_COST_RATIO": 0.8,    # 更换成本占初始投资成本的比例
        "RES_VALUE_RATIO": 0.1,   # 回收残值占初始投资成本的比例
        "LIFE_SPAN_YEARS": 10,    # 寿命 (年)
        "EFFICIENCY_CHARGE": 0.9, # 充电效率
        "EFFICIENCY_DISCHARGE": 0.9, # 放电效率
        "SOC_MIN": 0.2,           # 最小荷电状态
        "SOC_MAX": 0.9,           # 最大荷电状态
        "CHARGE_RATE_MAX": 0.5,   # 最大充电倍率 (C-rate)
        "DISCHARGE_RATE_MAX": 0.5,# 最大放电倍率 (C-rate)
    },
    "VRB_Battery": {
        "INV_COST_PER_KWH": 3800,
        "INV_COST_PER_KW": 1500,
        "OM_COST_PER_KWH_DAILY": 0.002,
        "REP_COST_RATIO": 0.7,
        "RES_VALUE_RATIO": 0.15,
        "LIFE_SPAN_YEARS": 15,
        "EFFICIENCY_CHARGE": 0.8,
        "EFFICIENCY_DISCHARGE": 0.8,
        "SOC_MIN": 0.1,
        "SOC_MAX": 0.95,
        "CHARGE_RATE_MAX": 0.2,
        "DISCHARGE_RATE_MAX": 0.2,
    },
    "H2_FuelCell": { # 氢燃料电池通常按功率和储氢罐容量计算成本，这里简化为等效电量成本
        "INV_COST_PER_KWH": 5000, # 等效电量成本 元/kWh (代表储氢部分)
        "INV_COST_PER_KW": 3000,  # 初始投资成本 元/kW (燃料电池部分)
        "OM_COST_PER_KWH_DAILY": 0.005,
        "REP_COST_RATIO": 0.6,
        "RES_VALUE_RATIO": 0.05,
        "LIFE_SPAN_YEARS": 20,
        "EFFICIENCY_CHARGE": 0.6, # 电解水制氢效率
        "EFFICIENCY_DISCHARGE": 0.5, # 燃料电池发电效率
        "SOC_MIN": 0.05,
        "SOC_MAX": 0.98,
        "CHARGE_RATE_MAX": 0.1,
        "DISCHARGE_RATE_MAX": 0.1,
    },
    "Supercapacitor": {
        "INV_COST_PER_KWH": 10000, # 能量密度低，单位能量成本高
        "INV_COST_PER_KW": 2000,  # 功率密度高，单位功率成本相对较低
        "OM_COST_PER_KWH_DAILY": 0.0005,
        "REP_COST_RATIO": 0.9,
        "RES_VALUE_RATIO": 0.02,
        "LIFE_SPAN_YEARS": 20,
        "EFFICIENCY_CHARGE": 0.95,
        "EFFICIENCY_DISCHARGE": 0.95,
        "SOC_MIN": 0.01,
        "SOC_MAX": 0.99,
        "CHARGE_RATE_MAX": 10,    # 极高充放电倍率
        "DISCHARGE_RATE_MAX": 10,
    },
    "Flywheel": {
        "INV_COST_PER_KWH": 8000, # 能量密度相对低，成本较高
        "INV_COST_PER_KW": 2500,  # 功率密度高
        "OM_COST_PER_KWH_DAILY": 0.001,
        "REP_COST_RATIO": 0.75,
        "RES_VALUE_RATIO": 0.08,
        "LIFE_SPAN_YEARS": 20,
        "EFFICIENCY_CHARGE": 0.9,
        "EFFICIENCY_DISCHARGE": 0.9,
        "SOC_MIN": 0.1,
        "SOC_MAX": 0.9,
        "CHARGE_RATE_MAX": 5,
        "DISCHARGE_RATE_MAX": 5,
    }
}

# 微电网总寿命 (年)
MICROGRID_LIFE_SPAN_YEARS = 20
# 典型日数量 (从 k-means.py 的输出中获取)
NUM_TYPICAL_DAYS = 3
# 典型日权重 (假设每个典型日代表的天数比例，需要根据实际聚类结果计算)
# 例如，如果3个簇分别包含总天数的 30%, 40%, 30%
TYPICAL_DAY_WEIGHTS = {0: 0.3, 1: 0.4, 2: 0.3} # 权重和应为1
# 时间步长 (小时)
TIME_STEP_HOURS = 0.25 # 15分钟

# 惩罚成本 (可以根据实际情况调整)
COST_PER_SHORTAGE = 1000  # 每kWh失电的惩罚成本 (元)
COST_PER_CURTAILMENT = 0.1 # 每kWh弃光的惩罚成本 (元)

# 载入典型日数据
try:
    typical_pv_data = pd.read_csv("typical_pv_data.csv")
    typical_load_data = pd.read_csv("typical_load_data.csv")
except FileNotFoundError:
    print("错误：typical_pv_data.csv 或 typical_load_data.csv 未找到。请确保 data_processor.py 已运行并生成此文件。")
    exit()

# 光伏出力和负载数据
P_PV_typical = typical_pv_data.values
P_LOAD_typical = typical_load_data.values

# --- 2. Pyomo 模型定义 ---
model = pyo.ConcreteModel()

# --- 2.1 集合定义 ---
model.ESS_TYPES = pyo.Set(initialize=ESS_TYPES.keys()) # 储能技术类型
model.TIME_POINTS = pyo.RangeSet(0, 95)                 # 一天96个时间点 (15分钟间隔)
model.TYPICAL_DAYS = pyo.RangeSet(0, NUM_TYPICAL_DAYS - 1) # 典型日场景

# --- 2.2 决策变量 ---
# 储能容量 (kWh) - 连续变量，非负
model.E_CAP = pyo.Var(model.ESS_TYPES, within=pyo.NonNegativeReals)
# 储能额定功率 (kW) - 连续变量，非负
model.P_CAP = pyo.Var(model.ESS_TYPES, within=pyo.NonNegativeReals)

# 内层优化变量 (针对每个典型日和时间点)
# 储能充放电功率 (kW)
# P_ES_charge[ess_type, typical_day, time_point]
model.P_ES_charge = pyo.Var(model.ESS_TYPES, model.TYPICAL_DAYS, model.TIME_POINTS, within=pyo.NonNegativeReals)
model.P_ES_discharge = pyo.Var(model.ESS_TYPES, model.TYPICAL_DAYS, model.TIME_POINTS, within=pyo.NonNegativeReals)

# 储能荷电状态 (SOC) (kWh)
# SOC[ess_type, typical_day, time_point]
model.SOC = pyo.Var(model.ESS_TYPES, model.TYPICAL_DAYS, model.TIME_POINTS, within=pyo.NonNegativeReals)

# 0-1变量，表示某个ESS在某个时间点是否充电或放电 (避免同时充放电)
model.U_charge = pyo.Var(model.ESS_TYPES, model.TYPICAL_DAYS, model.TIME_POINTS, within=pyo.Binary)
model.U_discharge = pyo.Var(model.ESS_TYPES, model.TYPICAL_DAYS, model.TIME_POINTS, within=pyo.Binary)

# 弃光功率 (kW)
model.P_curtailment = pyo.Var(model.TYPICAL_DAYS, model.TIME_POINTS, within=pyo.NonNegativeReals)
# 失电功率 (kW)
model.P_shortage = pyo.Var(model.TYPICAL_DAYS, model.TIME_POINTS, within=pyo.NonNegativeReals)

# --- 2.3 目标函数框架 (外层：经济性，内层：可靠性/运行成本) ---

# --- 外层目标：全寿命周期总成本 (C_LCC) ---
def total_lcc_rule(model):
    total_inv_cost = sum(
        SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * model.E_CAP[ess] +
        SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * model.P_CAP[ess]
        for ess in model.ESS_TYPES
    )

    total_om_cost_daily = sum(
        SYSTEM_PARAMS[ess]["OM_COST_PER_KWH_DAILY"] * model.E_CAP[ess]
        for ess in model.ESS_TYPES
    )
    total_om_cost = total_om_cost_daily * 365 * MICROGRID_LIFE_SPAN_YEARS

    # 简化更换成本和残值，实际模型中需要考虑寿命周期内的多次更换
    total_rep_cost = sum(
        SYSTEM_PARAMS[ess]["REP_COST_RATIO"] * (
            SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * model.E_CAP[ess] +
            SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * model.P_CAP[ess]
        )
        for ess in model.ESS_TYPES
    )
    total_res_value = sum(
        SYSTEM_PARAMS[ess]["RES_VALUE_RATIO"] * (
            SYSTEM_PARAMS[ess]["INV_COST_PER_KWH"] * model.E_CAP[ess] +
            SYSTEM_PARAMS[ess]["INV_COST_PER_KW"] * model.P_CAP[ess]
        )
        for ess in model.ESS_TYPES
    )

    # 运行成本 (内层优化结果的加权和) - 这是一个双层优化的衔接点
    # 这里暂时作为占位符，在实际双层优化中，会从内层获取
    # total_running_cost = sum(TYPICAL_DAY_WEIGHTS[td] * INNER_MODEL_RUNNING_COST[td] for td in model.TYPICAL_DAYS)
    # total_running_cost = sum(TYPICAL_DAY_WEIGHTS[td] * solve_inner_model(model, td, initial_e_cap, initial_p_cap)[0] for td in model.TYPICAL_DAYS)
    total_running_cost = 0 # Placeholder for now, will be updated by outer loop

    return total_inv_cost + total_om_cost + total_rep_cost - total_res_value + total_running_cost

# model.objective_LCC = pyo.Objective(rule=total_lcc_rule, sense=pyo.minimize)

# --- 内层目标：最小化运行成本或失电率 (LER) ---
def inner_objective_rule(model, td):
    # 内层优化目标：最小化每个典型日的运行成本（失电惩罚 + 弃光惩罚）
    # 这里的成本是日成本
    return sum(
        model.P_shortage[td, tp] * COST_PER_SHORTAGE * TIME_STEP_HOURS + \
        model.P_curtailment[td, tp] * COST_PER_CURTAILMENT * TIME_STEP_HOURS
        for tp in model.TIME_POINTS
    )

model.objective_inner = pyo.Objective(model.TYPICAL_DAYS, rule=inner_objective_rule, sense=pyo.minimize)


# --- 2.4 约束条件框架 ---

# 储能容量约束
def ess_capacity_constraint_rule(model, ess):
    # 这里的E_CAP是决策变量，本身就代表了容量，此约束更适用于上限/下限
    # 暂时只限制为非负，具体上限和下限需要从外部设定
    return model.E_CAP[ess] >= 0
model.ess_capacity_constraint = pyo.Constraint(model.ESS_TYPES, rule=ess_capacity_constraint_rule)

def ess_power_constraint_rule(model, ess):
    return model.P_CAP[ess] >= 0
model.ess_power_constraint = pyo.Constraint(model.ESS_TYPES, rule=ess_power_constraint_rule)

# 充放电功率约束 (针对内层优化变量)
def charge_power_limit_rule(model, ess, td, tp):
    return model.P_ES_charge[ess, td, tp] <= model.P_CAP[ess] * model.U_charge[ess, td, tp]
model.charge_power_limit = pyo.Constraint(model.ESS_TYPES, model.TYPICAL_DAYS, model.TIME_POINTS, rule=charge_power_limit_rule)

def discharge_power_limit_rule(model, ess, td, tp):
    return model.P_ES_discharge[ess, td, tp] <= model.P_CAP[ess] * model.U_discharge[ess, td, tp]
model.discharge_power_limit = pyo.Constraint(model.ESS_TYPES, model.TYPICAL_DAYS, model.TIME_POINTS, rule=discharge_power_limit_rule)

# 避免同时充放电
def no_simultaneous_charge_discharge_rule(model, ess, td, tp):
    return model.U_charge[ess, td, tp] + model.U_discharge[ess, td, tp] <= 1
model.no_simultaneous_charge_discharge = pyo.Constraint(model.ESS_TYPES, model.TYPICAL_DAYS, model.TIME_POINTS, rule=no_simultaneous_charge_discharge_rule)

# SOC 更新方程 (能量平衡)
def soc_update_rule(model, ess, td, tp):
    # 初始SOC通常在模型的外部设定，或作为变量的边界
    # 这里假设SOC的更新是基于上一个时间点
    # For tp=0, need to handle initial SOC or wrap around from tp=95
    if tp == 0:
        # 简化处理：假设初始SOC为额定容量的某个比例，或者与一天结束时SOC相同
        # 实际应考虑日初SOC或循环约束
        return model.SOC[ess, td, tp] == model.E_CAP[ess] * (SYSTEM_PARAMS[ess]["SOC_MIN"] + SYSTEM_PARAMS[ess]["SOC_MAX"]) / 2
    else:
        return model.SOC[ess, td, tp] == (
            model.SOC[ess, td, tp-1]
            + model.P_ES_charge[ess, td, tp] * SYSTEM_PARAMS[ess]["EFFICIENCY_CHARGE"] * TIME_STEP_HOURS
            - model.P_ES_discharge[ess, td, tp] / SYSTEM_PARAMS[ess]["EFFICIENCY_DISCHARGE"] * TIME_STEP_HOURS
        )
model.soc_update = pyo.Constraint(model.ESS_TYPES, model.TYPICAL_DAYS, model.TIME_POINTS, rule=soc_update_rule)

# SOC 边界约束
def soc_min_rule(model, ess, td, tp):
    return model.SOC[ess, td, tp] >= model.E_CAP[ess] * SYSTEM_PARAMS[ess]["SOC_MIN"]
model.soc_min = pyo.Constraint(model.ESS_TYPES, model.TYPICAL_DAYS, model.TIME_POINTS, rule=soc_min_rule)

def soc_max_rule(model, ess, td, tp):
    return model.SOC[ess, td, tp] <= model.E_CAP[ess] * SYSTEM_PARAMS[ess]["SOC_MAX"]
model.soc_max = pyo.Constraint(model.ESS_TYPES, model.TYPICAL_DAYS, model.TIME_POINTS, rule=soc_max_rule)

# 微电网功率平衡 (光伏发电 + 储能放电 + 外部电网购电 = 负载 + 储能充电 + 弃光)
# 这里简化为：光伏出力 + 储能净出力 = 负载 + 弃光 + 失电
def power_balance_rule(model, td, tp):
    # 总储能净出力
    total_ess_net_power = sum(
        model.P_ES_discharge[ess, td, tp] - model.P_ES_charge[ess, td, tp]
        for ess in model.ESS_TYPES
    )
    # 假设光伏出力和负载数据已准备好
    P_pv_current = P_PV_typical[td, tp]
    P_load_current = P_LOAD_typical[td, tp]

    return P_pv_current + total_ess_net_power + model.P_shortage[td, tp] == P_load_current + model.P_curtailment[td, tp]

model.power_balance = pyo.Constraint(model.TYPICAL_DAYS, model.TIME_POINTS, rule=power_balance_rule)

# LER 作为一个单独的目标函数
def calculate_ler(model, td):
    total_shortage_energy = sum(
        model.P_shortage[td, tp] * TIME_STEP_HOURS
        for tp in model.TIME_POINTS
    )
    total_load_energy = sum(
        P_LOAD_typical[td, tp] * TIME_STEP_HOURS
        for tp in model.TIME_POINTS
    )
    # 避免除以零
    if total_load_energy == 0:
        return 0
    return total_shortage_energy / total_load_energy

# --- 求解内层模型函数 ---
def solve_inner_model(outer_model, td_index, e_cap_values, p_cap_values):
    inner_model = pyo.ConcreteModel()
    inner_model.ESS_TYPES = pyo.Set(initialize=outer_model.ESS_TYPES.data())
    inner_model.TIME_POINTS = pyo.RangeSet(0, 95)

    inner_model.P_ES_charge = pyo.Var(inner_model.ESS_TYPES, inner_model.TIME_POINTS, within=pyo.NonNegativeReals)
    inner_model.P_ES_discharge = pyo.Var(inner_model.ESS_TYPES, inner_model.TIME_POINTS, within=pyo.NonNegativeReals)
    inner_model.SOC = pyo.Var(inner_model.ESS_TYPES, inner_model.TIME_POINTS, within=pyo.NonNegativeReals)
    inner_model.U_charge = pyo.Var(inner_model.ESS_TYPES, inner_model.TIME_POINTS, within=pyo.UnitInterval)
    inner_model.U_discharge = pyo.Var(inner_model.ESS_TYPES, inner_model.TIME_POINTS, within=pyo.UnitInterval)
    inner_model.P_curtailment = pyo.Var(inner_model.TIME_POINTS, within=pyo.NonNegativeReals)
    inner_model.P_shortage = pyo.Var(inner_model.TIME_POINTS, within=pyo.NonNegativeReals)

    inner_model.E_CAP_PARAM = pyo.Param(inner_model.ESS_TYPES, initialize=e_cap_values, mutable=True)
    inner_model.P_CAP_PARAM = pyo.Param(inner_model.ESS_TYPES, initialize=p_cap_values, mutable=True)

    def inner_obj_rule(m):
        return sum(
            m.P_shortage[tp] * COST_PER_SHORTAGE * TIME_STEP_HOURS +
            m.P_curtailment[tp] * COST_PER_CURTAILMENT * TIME_STEP_HOURS
            for tp in m.TIME_POINTS
        )
    inner_model.objective = pyo.Objective(rule=inner_obj_rule, sense=pyo.minimize)

    def charge_power_limit_inner(m, ess, tp):
        return m.P_ES_charge[ess, tp] <= m.P_CAP_PARAM[ess] * m.U_charge[ess, tp]
    inner_model.charge_power_limit = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=charge_power_limit_inner)

    def discharge_power_limit_inner(m, ess, tp):
        return m.P_ES_discharge[ess, tp] <= m.P_CAP_PARAM[ess] * m.U_discharge[ess, tp]
    inner_model.discharge_power_limit = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=discharge_power_limit_inner)

    def charge_rate_limit_inner(m, ess, tp):
        return m.P_ES_charge[ess, tp] <= m.E_CAP_PARAM[ess] * SYSTEM_PARAMS[ess]["CHARGE_RATE_MAX"] * m.U_charge[ess, tp]
    inner_model.charge_rate_limit = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=charge_rate_limit_inner)

    def discharge_rate_limit_inner(m, ess, tp):
        return m.P_ES_discharge[ess, tp] <= m.E_CAP_PARAM[ess] * SYSTEM_PARAMS[ess]["DISCHARGE_RATE_MAX"] * m.U_discharge[ess, tp]
    inner_model.discharge_rate_limit = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=discharge_rate_limit_inner)

    def no_simultaneous_charge_discharge_inner(m, ess, tp):
        return m.U_charge[ess, tp] + m.U_discharge[ess, tp] <= 1
    inner_model.no_simultaneous_charge_discharge = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=no_simultaneous_charge_discharge_inner)

    def soc_update_inner(m, ess, tp):
        if tp == 0:
            return m.SOC[ess, tp] == m.E_CAP_PARAM[ess] * (SYSTEM_PARAMS[ess]["SOC_MIN"] + SYSTEM_PARAMS[ess]["SOC_MAX"]) / 2
        else:
            return m.SOC[ess, tp] == (
                m.SOC[ess, tp-1]
                + m.P_ES_charge[ess, tp] * SYSTEM_PARAMS[ess]["EFFICIENCY_CHARGE"] * TIME_STEP_HOURS
                - m.P_ES_discharge[ess, tp] / SYSTEM_PARAMS[ess]["EFFICIENCY_DISCHARGE"] * TIME_STEP_HOURS
            )
    inner_model.soc_update = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=soc_update_inner)

    def soc_min_inner(m, ess, tp):
        return m.SOC[ess, tp] >= m.E_CAP_PARAM[ess] * SYSTEM_PARAMS[ess]["SOC_MIN"]
    inner_model.soc_min = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=soc_min_inner)

    def soc_max_inner(m, ess, tp):
        return m.SOC[ess, tp] <= m.E_CAP_PARAM[ess] * SYSTEM_PARAMS[ess]["SOC_MAX"]
    inner_model.soc_max = pyo.Constraint(inner_model.ESS_TYPES, inner_model.TIME_POINTS, rule=soc_max_inner)

    def power_balance_inner(m, tp):
        total_ess_net_power = sum(
            m.P_ES_discharge[ess, tp] - m.P_ES_charge[ess, tp]
            for ess in m.ESS_TYPES
        )
        P_pv_current = max(0.0, P_PV_typical[td_index, tp])
        return P_pv_current + total_ess_net_power + m.P_shortage[tp] == P_LOAD_typical[td_index, tp] + m.P_curtailment[tp]
    inner_model.power_balance = pyo.Constraint(inner_model.TIME_POINTS, rule=power_balance_inner)

    solver = pyo.SolverFactory("glpk")
    if not solver.available():
        print("错误：GLPK 求解器不可用。请确保已安装 GLPK 并添加到系统环境变量。")
        exit()

    solver.options['tmlim'] = 30
    solver.options['mipgap'] = 0.02

    try:
        results = solver.solve(inner_model, tee=False)
    except Exception as e:
        return 1e10, 1.0

    if (results.solver.status == pyo.SolverStatus.ok) and (
        results.solver.termination_condition == pyo.TerminationCondition.optimal or
        results.solver.termination_condition == pyo.TerminationCondition.feasible
    ):
        inner_cost = max(0.0, pyo.value(inner_model.objective))
        total_shortage_energy = sum(
            max(0.0, pyo.value(inner_model.P_shortage[tp])) * TIME_STEP_HOURS
            for tp in inner_model.TIME_POINTS
        )
        total_load_energy = sum(
            P_LOAD_typical[td_index, tp] * TIME_STEP_HOURS
            for tp in inner_model.TIME_POINTS
        )
        ler = max(0.0, total_shortage_energy / total_load_energy) if total_load_energy > 0 else 0.0
    else:
        inner_cost = 1e10
        ler = 1.0

    return inner_cost, ler


# --- 打印模型概览 (用于调试) ---
print("\n--- Pyomo 模型框架已定义 ---")
print(f"储能类型: {list(model.ESS_TYPES)}")
print(f"时间点数量: {len(model.TIME_POINTS)}")
print(f"典型日数量: {len(model.TYPICAL_DAYS)}")
# model.pprint() # 如果模型很大，可能会输出很多内容

# 注意：这是一个模型框架，实际的双层优化需要将内层模型嵌入到外层求解过程中
# 或者使用特定的双层优化算法进行迭代求解。
# 目标函数和部分约束 (如LER <= 0) 在此框架中暂时未完全激活，
# 需要在实际的求解逻辑中进行管理。
