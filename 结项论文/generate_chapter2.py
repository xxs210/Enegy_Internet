"""
生成第2章：交直流混合微电网系统建模
完整数学模型，每节都包含准确的数学公式
"""
import sys
sys.path.insert(0, 'D:/能源互联网综合实验/结项论文')

from docx import Document
from docx.shared import Pt, Cm, Inches, Emu, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from omml_builder import insert_equation


def set_line_spacing(paragraph, spacing=1.2):
    pPr = paragraph._p.get_or_add_pPr()
    spacing_elem = pPr.find(qn('w:spacing'))
    if spacing_elem is None:
        spacing_elem = OxmlElement('w:spacing')
        pPr.append(spacing_elem)
    spacing_elem.set(qn('w:line'), str(int(spacing * 240)))
    spacing_elem.set(qn('w:lineRule'), 'auto')

def set_first_line_indent(paragraph, chars=2):
    pPr = paragraph._p.get_or_add_pPr()
    ind = pPr.find(qn('w:ind'))
    if ind is None:
        ind = OxmlElement('w:ind')
        pPr.append(ind)
    ind.set(qn('w:firstLine'), '480')

def set_paragraph_spacing(paragraph, before=0, after=0):
    pPr = paragraph._p.get_or_add_pPr()
    spacing_elem = pPr.find(qn('w:spacing'))
    if spacing_elem is None:
        spacing_elem = OxmlElement('w:spacing')
        pPr.append(spacing_elem)
    if before > 0:
        spacing_elem.set(qn('w:before'), str(int(before * 240)))
    if after > 0:
        spacing_elem.set(qn('w:after'), str(int(after * 240)))

def add_heading1(doc, text):
    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    set_paragraph_spacing(para, before=2, after=1)
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = para.add_run(text)
    run.font.name = '黑体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.size = Pt(16)
    return para

def add_heading2(doc, text):
    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    set_paragraph_spacing(para, before=1, after=0.5)
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = para.add_run(text)
    run.font.name = '黑体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.size = Pt(14)
    return para

def add_heading3(doc, text):
    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    set_paragraph_spacing(para, before=0.5, after=0)
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = para.add_run(text)
    run.font.name = '黑体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.size = Pt(12)
    return para

def add_body(doc, text):
    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    set_first_line_indent(para, 2)
    para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = para.add_run(text)
    run.font.name = '宋体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    run.font.size = Pt(12)
    return para

def add_equation_para(doc, latex_str, eq_num=None):
    """Add centered equation paragraph with optional right-aligned number"""
    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Add a tab stop for equation number on the right
    if eq_num:
        # Add equation number on the right
        insert_equation(para, latex_str)
        run = para.add_run(f'    ({eq_num})')
        run.font.size = Pt(12)
    else:
        insert_equation(para, latex_str)
    return para


def create_chapter2():
    doc = Document()

    # Page margins
    for section in doc.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.18)
        section.right_margin = Cm(3.18)

    # ===== Chapter 2 =====
    add_heading1(doc, '2 交直流混合微电网系统建模')

    # === 2.1 ===
    add_heading2(doc, '2.1 系统拓扑结构')

    add_body(doc,
        '本研究构建的交直流混合微电网系统位于黑龙江省大庆地区，包含光伏发电系统、'
        '五种储能设备和交流负载。系统采用交直流混合母线架构：直流母线侧接入光伏阵列和'
        '能量型储能设备（LFP锂电池、VRB钒液流电池、H2氢燃料电池），交流母线侧接入功率型'
        '储能设备（SC超级电容、FW飞轮储能）和交流负载，两条母线通过双向DC/AC变换器实现'
        '功率交换。'
    )

    add_body(doc,
        '采用交直流混合架构的设计依据在于：光伏组件输出的是直流电，能量型储能设备也以'
        '直流形式存储能量，将其直接接入直流母线可以减少DC/AC-DC/DC多级变换环节的功率损耗；'
        '而功率型储能设备（SC、FW）响应速度快、适合提供短时功率支撑，将其部署在交流侧'
        '靠近负载端，可以更有效地应对负载突变和频率波动。能量型储能负责小时至日级别的能量'
        '时移，功率型储能负责秒至分钟级别的功率品质调节，形成多时间尺度协同的储能体系。'
    )

    add_body(doc,
        '系统在时间维度上以Δt = 0.25h（15分钟）为基本步长进行离散化建模，每日包含'
        'N_T = 96个时间点，项目评价周期T_proj = 20年。全年365天的光伏出力数据通过聚类'
        '方法缩减为n_td个典型日进行表征，每个典型日td具有权重w_td，满足∑w_td = 1，'
        '代表该典型日在全年中所占的天数比例。'
    )

    # === 2.2 ===
    add_heading2(doc, '2.2 储能设备模型')

    add_body(doc,
        '系统配置五种储能设备，按照其技术特性和在微电网中的功能定位，可分为能量型储能'
        '和功率型储能两大类。每种储能设备通过一组关键参数进行数学描述，包括容量投资成本、'
        '功率投资成本、充放电效率、荷电状态工作区间、充放电倍率约束和日历寿命等。'
    )

    add_body(doc,
        '荷电状态（State of Charge, SOC）是描述储能设备当前存储能量水平的核心状态变量。'
        '对每种储能设备ess和每个时间点t，SOC满足以下动态更新方程：'
    )

    add_equation_para(doc,
        r'\text{SOC}(ess,t) = \text{SOC}(ess,t-1) + \eta_c(ess) \cdot P_c(ess,t) \cdot \Delta t - \frac{P_d(ess,t)}{\eta_d(ess)} \cdot \Delta t',
        '2-1')

    add_body(doc,
        '其中：η_c(ess)和η_d(ess)分别为充电效率和放电效率；P_c(ess,t)和'
        'P_d(ess,t)分别为充电功率和放电功率（kW）；Δt为时间步长（0.25h）。初始SOC取'
        '各储能SOC工作区间的中点值，给予优化器在充放电方向上的最大灵活性：'
    )

    add_equation_para(doc,
        r'\text{SOC}(ess,0) = E(ess) \cdot \frac{\text{SOC}_{\min}(ess) + \text{SOC}_{\max}(ess)}{2}',
        '2-2')

    add_body(doc,
        'SOC的运行上下限约束为：'
    )

    add_equation_para(doc,
        r'E(ess) \cdot \text{SOC}_{\min}(ess) \leq \text{SOC}(ess,t) \leq E(ess) \cdot \text{SOC}_{\max}(ess)',
        '2-3')

    add_body(doc,
        '充放电功率受到两个独立约束的限制。首先，充放电功率不能超过储能设备的额定功率'
        'P(ess)，这是由电力电子变流器的容量决定的：'
    )

    add_equation_para(doc,
        r'P_c(ess,t) \leq P(ess), \quad P_d(ess,t) \leq P(ess) \quad \forall ess, t',
        '2-4')

    add_body(doc,
        '其次，充放电功率受到C-rate（充放电倍率）的物理约束，防止出现"小容量大功率"的'
        '物理不可能配置。C-rate定义为充放电功率与容量的比值，不同储能技术的C-rate限值'
        '由其电化学或物理特性决定：'
    )

    add_equation_para(doc,
        r'P_c(ess,t) \leq E(ess) \cdot CR_{\max}(ess) \quad \forall ess, t',
        '2-5')

    add_equation_para(doc,
        r'P_d(ess,t) \leq E(ess) \cdot DR_{\max}(ess) \quad \forall ess, t',
        '2-6')

    add_body(doc,
        '五种储能设备的关键技术参数汇总于表2-1。其中，能量型储能（LFP/VRB/H2）的单位'
        '容量成本较低但C-rate较小，适合长时间尺度的能量吞吐；功率型储能（SC/FW）的C-rate'
        '极高（分别为10和5），适合短时大功率支撑，但单位容量成本昂贵。LFP锂电池以850元/kWh'
        '的单位容量成本在所有储能中具有显著的成本优势，这使其在实际优化结果中通常占据绝对'
        '主导地位。H2氢燃料电池的往返效率仅30%（η_c×η_d = 0.6×0.5 = 0.3），'
        '意味着存储1kWh光伏电力仅能释放0.3kWh，是导致其在实际优化中几乎不被选中的技术性原因。'
    )

    # [Table 2-1 would go here]
    add_body(doc,
        '表2-1 五种储能设备关键技术参数（此处插入参数表）')

    # === 2.3 ===
    add_heading2(doc, '2.3 光伏出力与负载模型')

    add_body(doc,
        '光伏出力数据来源于黑龙江省大庆地区全年实测光伏发电数据，采样间隔为15分钟，'
        '全年共35040个数据点。原始数据中存在的传感器故障、夜间非零出力和孤立零出力日'
        '等数据质量问题，将在第3章详细讨论其清洗策略。'
    )

    add_body(doc,
        '负载模型采用合成生成方式。由于缺乏实测负载数据，负载曲线基于光伏装机容量按'
        '比例设定，以模拟典型日负荷模式。负载功率满足以下关系：'
    )

    add_equation_para(doc,
        r'P_{load}(t) = P_{pv,peak} \cdot k_{load} \cdot S(t)',
        '2-7')

    add_body(doc,
        '其中：P_{pv,peak}为光伏峰值功率；k_load为负载比例系数，取0.7；S(t)为归一化'
        '日负荷形状曲线，模拟了人类作息规律（白天用电高峰、夜间低谷、傍晚二次高峰）。'
        '负载曲线施加±5%的随机扰动以模拟实际用电的不确定性。'
    )

    # === 2.4 ===
    add_heading2(doc, '2.4 全寿命周期成本模型')

    add_body(doc,
        '全寿命周期成本（Life Cycle Cost, LCC）是本优化问题的核心目标函数，涵盖了微电网'
        '系统从初始投资到退役回收的全部经济成本。LCC由六项成本组成，其基本结构为：'
    )

    add_equation_para(doc,
        r'C_{LCC} = C_{INV} + C_{OM} + C_{REP} - C_{RES} + C_{RUN} + C_{LER}',
        '2-8')

    add_heading3(doc, '2.4.1 初始投资成本 C_INV')

    add_body(doc,
        '初始投资成本包括储能设备的容量成本（与安装的储能容量E成正比）和功率成本（与'
        '配置的功率P成正比），以及电网接入的通道建设成本：'
    )

    add_equation_para(doc,
        r'C_{INV} = \sum_{ess}\left[C_{inv}^E(ess) \cdot E(ess) + C_{inv}^P(ess) \cdot P(ess)\right] + C_{inv}^{grid} \cdot P_{grid,\max}',
        '2-9')

    add_body(doc,
        '其中C_inv^E(ess)为各储能的单位容量投资成本（元/kWh），C_inv^P(ess)为单位功率'
        '投资成本（元/kW），C_inv^grid = 800元/kW为电网接入通道的单位投资成本，'
        'P_grid,max为电网最大交互功率（kW）。将容量和功率分开决策的意义在于：能量型储能'
        '（如VRB）通常容量成本高、功率成本低，而功率型储能（如SC）恰好相反，分开决策允许'
        '优化器在能量维度和功率维度上独立寻优。'
    )

    add_heading3(doc, '2.4.2 运维成本 C_OM')

    add_body(doc,
        '运维成本涵盖项目周期内储能设备和电网接入设备的日常维护费用：'
    )

    add_equation_para(doc,
        r'C_{OM} = \sum_{ess} C_{om}^{daily}(ess) \cdot E(ess) \cdot 365 \cdot T_{proj} + C_{om}^{grid} \cdot T_{proj}',
        '2-10')

    add_body(doc,
        '其中C_om^daily(ess)为各储能的日运维成本系数（元/kWh/天），T_proj = 20年为项目'
        '评价周期，C_om^grid = 10000元/年为电网通道的年运维费。'
    )

    add_heading3(doc, '2.4.3 更换成本 C_REP')

    add_body(doc,
        '当储能设备的日历寿命短于项目周期时，需要在寿命到期后进行更换。更换成本按初始'
        '投资的一定比例计算（考虑到部分基础设施如基础、变流器等可复用）：'
    )

    add_equation_para(doc,
        r'C_{REP} = \sum_{ess} C_{rep}^{ratio}(ess) \cdot \left[C_{inv}^E(ess) \cdot E(ess) + C_{inv}^P(ess) \cdot P(ess)\right] \cdot \max\left(0, \lceil\frac{T_{proj}}{L_{cal}(ess)}\rceil - 1\right)',
        '2-11')

    add_body(doc,
        '其中C_rep^ratio(ess)为更换成本比例（如LFP取0.8，表示更换费用为新装投资的80%），'
        'L_cal(ess)为日历寿命（年）。例如，LFP的L_cal = 10年，更换次数 = ceil(20/10)-1'
        '= 1次，在第10年更换一次。VRB的L_cal = 15年，更换1次。H2/SC/FW的L_cal = 20年，'
        '无需更换。'
    )

    add_heading3(doc, '2.4.4 残值回收 C_RES')

    add_body(doc,
        '项目周期结束时，储能设备仍具有一定剩余价值。残值回收按初始投资的一定比例估算：'
    )

    add_equation_para(doc,
        r'C_{RES} = \sum_{ess} C_{res}^{ratio}(ess) \cdot \left[C_{inv}^E(ess) \cdot E(ess) + C_{inv}^P(ess) \cdot P(ess)\right]',
        '2-12')

    add_body(doc,
        '残值比例C_res^ratio因储能技术而异：LFP退役电池可梯次利用（估值10%），VRB'
        '电解液中钒元素回收价值较高（估值15%），SC碳材料几乎无回收价值（估值2%）。'
    )

    add_heading3(doc, '2.4.5 运行成本 C_RUN')

    add_body(doc,
        '运行成本由内层线性规划求解得到，反映系统在给定容量配置下的最优运行经济性。'
        '各典型日的日运行成本经加权求和后，通过乘以全年天数和项目年数外推至20年周期：'
    )

    add_equation_para(doc,
        r'C_{RUN} = \sum_{td=1}^{n_{td}} w_{td} \cdot C_{run}^{daily}(td) \cdot 365 \cdot T_{proj}',
        '2-13')

    add_body(doc,
        '其中C_run^daily(td)为典型日td的日运行成本，由内层LP在给定外层容量决策下求解'
        '最优调度得到，其具体构成将在第4章详细阐述。'
    )

    add_heading3(doc, '2.4.6 可靠性惩罚 C_LER')

    add_body(doc,
        '供电可靠性采用失电率（Loss of Energy Expectation, LER）指标衡量。LER定义为'
        '系统未能满足的负荷电量与总负荷需求之比，按典型日权重加权计算：'
    )

    add_equation_para(doc,
        r'\overline{LER} = \sum_{td} w_{td} \cdot \frac{\sum_t P_{short}(td,t) \cdot \Delta t}{\sum_t P_{load}(td,t) \cdot \Delta t}',
        '2-14')

    add_body(doc,
        '其中P_short(td,t)为典型日td在时刻t的失电功率（kW），属于内层LP的松弛变量——'
        '当所有供电资源（储能放电+电网购电）已用尽时，LP通过"购买"失电来满足功率平衡'
        '方程，其代价为高昂的失电惩罚成本。'
    )

    add_body(doc,
        '本研究采用惩罚函数法处理LER约束。惩罚函数法的基本思路是将约束违反转化为目标'
        '函数中的经济代价，使外层启发式算法在进化过程中自然"规避"不可行解。惩罚函数'
        '采用分段线性形式：'
    )

    add_equation_para(doc,
        r'C_{LER} = \begin{cases} 0 & \text{if } \overline{LER} \leq \varepsilon \\ P_{base} + P_{slope} \times (\overline{LER} - \varepsilon) & \text{if } \overline{LER} > \varepsilon \end{cases}',
        '2-15')

    add_body(doc,
        '其中ε = 1%为LER允许上限，P_base = 1×10^6元为惩罚基数（100万元），P_slope = '
        '5×10^6元/LER为边际惩罚斜率（LER每超过1%额外增加50万元）。这组参数通过LFP容量'
        '扫描法进行了系统校准（详见第4章4.4节），确保不可行解（LER > 1%）的惩罚后LCC'
        '始终大于所有可行解的LCC，从而使GA稳定收敛到LER ≤ 1%的可行区域。'
    )

    add_body(doc,
        '选择惩罚函数法而非硬约束的原因在于：遗传算法本质上是无约束优化器，若直接拒绝'
        '不可行解，GA将在可行域外浪费大量评估且缺乏搜索方向引导。惩罚函数将约束违反转化'
        '为目标函数中的连续梯度信号，使GA可以沿"降低LER→降低惩罚→降低LCC"的路径逐步'
        '逼近可行域，收敛效率远高于硬约束方法。'
    )

    # === 2.5 ===
    add_heading2(doc, '2.5 电网交互与碳排放模型')

    add_heading3(doc, '2.5.1 分时电价机制')

    add_body(doc,
        '系统通过电网通道与主网进行功率交换。购电价格采用分时电价（Time-of-Use, TOU）'
        '机制，参照黑龙江省一般工商业分时电价设置五个时段：谷时段（23:00-07:00）0.35'
        '元/kWh、平时段（07:00-10:00, 15:00-18:00）0.70元/kWh、峰时段（10:00-15:00）'
        '1.20元/kWh、尖峰时段（18:00-21:00）1.50元/kWh、谷时段（21:00-23:00）0.35'
        '元/kWh。售电价格固定为0.30元/kWh，低于谷时购电价，从机制设计上消除了"谷时购电、'
        '峰时售电"的套利空间，保证储能行为由真实的供需平衡驱动而非电价套利。'
    )

    add_body(doc,
        '电网交互的功率交换受到通道容量的约束：'
    )

    add_equation_para(doc,
        r'0 \leq P_{grid,buy}(t) \leq P_{grid,\max}, \quad 0 \leq P_{grid,sell}(t) \leq P_{grid,\max} \quad \forall t',
        '2-16')

    add_heading3(doc, '2.5.2 碳排放约束与碳税')

    add_body(doc,
        '系统的碳排放仅来自电网购电（光伏发电和储能充放电视为零碳排放）。日碳排放量'
        '按电网购电量乘以碳排放因子计算：'
    )

    add_equation_para(doc,
        r'E_{carbon} = EF \cdot \sum_{t=0}^{95} P_{grid,buy}(t) \cdot \Delta t',
        '2-17')

    add_body(doc,
        '其中EF = 0.785 kgCO2/kWh为碳排放因子，取自国家发改委《中国区域电网基准线排放'
        '因子》中东北区域电网的数值。'
    )

    add_body(doc,
        '碳排放的经济成本通过碳税机制内化到目标函数中。根据中国碳市场约50元/吨CO2的'
        '碳价水平，碳税税率设为c_tax = 0.05元/kgCO2，即每购电1kWh产生约0.039元的碳税'
        '附加成本：'
    )

    add_equation_para(doc,
        r'C_{carbon} = E_{carbon} \cdot c_{tax} = EF \cdot c_{tax} \cdot \sum_{t} P_{grid,buy}(t) \cdot \Delta t',
        '2-18')

    add_body(doc,
        '此外，本研究引入碳预算（Carbon Budget, CB）作为硬约束，限制系统每日从电网购电'
        '产生的碳排放上限：'
    )

    add_equation_para(doc,
        r'E_{carbon} \leq CB_{\max} \quad \forall td',
        '2-19')

    add_body(doc,
        '碳预算设置了四个研究档次：无约束（CB = ∞）、宽松档（CB = 800 kgCO2/天）、'
        '中等档（CB = 500 kgCO2/天）和严格档（CB = 300 kgCO2/天）。碳预算越严格，系统'
        '越倾向于使用储能和本地光伏供电而非购买网电，从而驱动系统从"经济最优"向"低碳'
        '经济最优"转变。碳税始终生效（无论碳预算约束是否存在），反映碳排放的持续性外部成本。'
    )

    add_heading3(doc, '2.5.3 考虑电网交互的功率平衡方程')

    add_body(doc,
        '引入电网交互后，每个时刻的功率平衡方程扩展为：'
    )

    add_equation_para(doc,
        r'P_{pv}(t) + \sum_{ess}\left[P_d(ess,t) - P_c(ess,t)\right] + P_{grid,buy}(t) - P_{grid,sell}(t) + P_{short}(t) = P_{load}(t) + P_{curt}(t)',
        '2-20')

    add_body(doc,
        '该方程是内层LP的核心约束，其物理含义为：在每个时刻t，系统内部发电量（光伏+储能'
        '净放电）+外部购电量 - 售电量 + 失电量 = 负载消耗量 + 弃光电量。左边为所有'
        '可能的电力来源，右边为所有可能的电力去向，方程保证了每个15分钟时间步长内的能量'
        '守恒。其中P_short(t)和P_curt(t)为松弛变量——当供电能力不足时通过P_short补充'
        '（但有高昂惩罚），当光伏出力过剩且储能已满时通过P_curt消纳多余电力。松弛变量的'
        '引入保证了LP在任何极端场景下均有可行解。'
    )

    add_body(doc,
        '本章建立的系统模型构成了双层优化框架的数学基础。第3章将讨论如何将全年光伏数据'
        '压缩为典型日场景，第4章将详细阐述外层启发式算法和内层线性规划的求解方法。'
    )

    # Save
    output_path = 'D:/能源互联网综合实验/结项论文/第2章_系统建模.docx'
    doc.save(output_path)
    print(f'第2章已保存至: {output_path}')
    print(f'段落数: {len(doc.paragraphs)}')
    # Word count
    total = sum(len(p.text) for p in doc.paragraphs)
    print(f'总字数: {total}')


if __name__ == '__main__':
    create_chapter2()
