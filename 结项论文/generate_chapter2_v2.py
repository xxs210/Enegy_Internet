"""
生成第2章 v2：交直流混合微电网系统建模
所有正文符号用内嵌 OMML 公式渲染
"""
import sys
sys.path.insert(0, 'D:/能源互联网综合实验/结项论文')
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from omml_builder import insert_equation, add_body_with_inline, insert_inline_equation

def set_line_spacing(paragraph, spacing=1.2):
    pPr = paragraph._p.get_or_add_pPr()
    s = pPr.find(qn('w:spacing'))
    if s is None: s = OxmlElement('w:spacing'); pPr.append(s)
    s.set(qn('w:line'), str(int(spacing * 240))); s.set(qn('w:lineRule'), 'auto')

def set_first_line_indent(paragraph, chars=2):
    pPr = paragraph._p.get_or_add_pPr()
    ind = pPr.find(qn('w:ind'))
    if ind is None: ind = OxmlElement('w:ind'); pPr.append(ind)
    ind.set(qn('w:firstLine'), '480')

def set_paragraph_spacing(paragraph, before=0, after=0):
    pPr = paragraph._p.get_or_add_pPr()
    s = pPr.find(qn('w:spacing'))
    if s is None: s = OxmlElement('w:spacing'); pPr.append(s)
    if before > 0: s.set(qn('w:before'), str(int(before * 240)))
    if after > 0: s.set(qn('w:after'), str(int(after * 240)))

def add_heading1(doc, text):
    para = doc.add_paragraph(); set_line_spacing(para, 1.2)
    set_paragraph_spacing(para, before=2, after=1)
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = para.add_run(text)
    run.font.name = '黑体'; run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.size = Pt(16); return para

def add_heading2(doc, text):
    para = doc.add_paragraph(); set_line_spacing(para, 1.2)
    set_paragraph_spacing(para, before=1, after=0.5)
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = para.add_run(text)
    run.font.name = '黑体'; run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.size = Pt(14); return para

def add_heading3(doc, text):
    para = doc.add_paragraph(); set_line_spacing(para, 1.2)
    set_paragraph_spacing(para, before=0.5, after=0)
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = para.add_run(text)
    run.font.name = '黑体'; run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.size = Pt(12); return para

def add_equation_para(doc, latex_str, eq_num=None):
    para = doc.add_paragraph(); set_line_spacing(para, 1.2)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    insert_equation(para, latex_str)
    if eq_num:
        run = para.add_run(f'    ({eq_num})'); run.font.size = Pt(12)
    return para

# Shorthand
M = lambda s: (s, True)  # inline math segment
T = lambda s: s           # text segment (plain)

def create_chapter2():
    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2.54); section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.18); section.right_margin = Cm(3.18)

    add_heading1(doc, '2 交直流混合微电网系统建模')

    # ===== 2.1 =====
    add_heading2(doc, '2.1 系统拓扑结构')

    add_body_with_inline(doc, [
        '本研究构建的交直流混合微电网系统位于黑龙江省大庆地区，包含光伏发电系统、五种储能设备和交流负载。系统采用交直流混合母线架构：直流母线侧接入光伏阵列和能量型储能设备（LFP锂电池、VRB钒液流电池、H2氢燃料电池），交流母线侧接入功率型储能设备（SC超级电容、FW飞轮储能）和交流负载，两条母线通过双向DC/AC变换器实现功率交换。',
    ])

    add_body_with_inline(doc, [
        '采用交直流混合架构的设计依据在于：光伏组件输出直流电，能量型储能也以直流形式存储能量，直接接入直流母线可减少DC/AC-DC/DC多级变换的功率损耗；功率型储能（SC、FW）响应速度快、适合短时功率支撑，部署在交流侧靠近负载端，可更有效地应对负载突变和频率波动。能量型储能负责小时至日级别的能量时移，功率型储能负责秒至分钟级别的功率品质调节，形成多时间尺度协同的储能体系。',
    ])

    add_body_with_inline(doc, [
        '系统在时间维度上以 ', M(r'\Delta t = 0.25\,\text{h}'), '（15分钟）为基本步长进行离散化建模，每日包含 ',
        M(r'N_T = 96'), ' 个时间点，项目评价周期 ', M(r'T_{proj} = 20'), ' 年。全年365天的光伏出力数据通过聚类方法缩减为 ',
        M(r'n_{td}'), ' 个典型日进行表征，每个典型日 ', M(r'td'), ' 具有权重 ', M(r'w_{td}'), '，满足 ',
        M(r'\sum_{td} w_{td} = 1'), '，代表该典型日在全年中所占的天数比例。',
    ])

    # ===== 2.2 =====
    add_heading2(doc, '2.2 储能设备模型')

    add_body_with_inline(doc, [
        '系统配置五种储能设备，按照技术特性和功能定位分为能量型储能和功率型储能两大类。每种储能设备通过一组关键参数进行数学描述，包括容量投资成本 ',
        M(r'C_{inv}^E(ess)'), '、功率投资成本 ', M(r'C_{inv}^P(ess)'), '、充放电效率 ',
        M(r'\eta_c(ess)'), ' 和 ', M(r'\eta_d(ess)'), '、荷电状态工作区间 ',
        M(r'[\text{SOC}_{\min}(ess), \text{SOC}_{\max}(ess)]'), '、充放电倍率 ',
        M(r'[CR_{\max}(ess), DR_{\max}(ess)]'), ' 和日历寿命 ', M(r'L_{cal}(ess)'), ' 等。',
    ])

    add_body_with_inline(doc, [
        '荷电状态（State of Charge, ', M(r'\text{SOC}'), '）是描述储能设备当前存储能量水平的核心状态变量。对每种储能 ',
        M(r'ess'), ' 和每个时间点 ', M(r't'), '，SOC满足动态更新方程：',
    ])

    add_equation_para(doc,
        r'\text{SOC}(ess,t) = \text{SOC}(ess,t-1) + \eta_c(ess) \cdot P_c(ess,t) \cdot \Delta t - \frac{P_d(ess,t)}{\eta_d(ess)} \cdot \Delta t',
        '2-1')

    add_body_with_inline(doc, [
        '其中 ', M(r'\eta_c(ess)'), ' 和 ', M(r'\eta_d(ess)'), ' 分别为充电效率和放电效率；',
        M(r'P_c(ess,t)'), ' 和 ', M(r'P_d(ess,t)'), ' 分别为充电功率和放电功率（kW）；',
        M(r'\Delta t'), ' 为时间步长（0.25h）。初始SOC取各储能工作区间的中点值：',
    ])

    add_equation_para(doc,
        r'\text{SOC}(ess,0) = E(ess) \cdot \frac{\text{SOC}_{\min}(ess) + \text{SOC}_{\max}(ess)}{2}',
        '2-2')

    add_body_with_inline(doc, ['SOC的运行上下限约束为：'])
    add_equation_para(doc,
        r'E(ess) \cdot \text{SOC}_{\min}(ess) \leq \text{SOC}(ess,t) \leq E(ess) \cdot \text{SOC}_{\max}(ess)',
        '2-3')

    add_body_with_inline(doc, [
        '充放电功率受到两个独立约束的限制。首先，充放电功率不能超过储能设备的额定功率 ',
        M(r'P(ess)'), '，由电力电子变流器的容量决定：',
    ])
    add_equation_para(doc,
        r'P_c(ess,t) \leq P(ess), \quad P_d(ess,t) \leq P(ess) \quad \forall ess, t',
        '2-4')

    add_body_with_inline(doc, [
        '其次，充放电功率受到C-rate（充放电倍率）的物理约束，防止出现"小容量大功率"的物理不可能配置。C-rate定义为充放电功率与容量的比值：',
    ])
    add_equation_para(doc,
        r'P_c(ess,t) \leq E(ess) \cdot CR_{\max}(ess) \quad \forall ess, t',
        '2-5')
    add_equation_para(doc,
        r'P_d(ess,t) \leq E(ess) \cdot DR_{\max}(ess) \quad \forall ess, t',
        '2-6')

    add_body_with_inline(doc, [
        '五种储能设备的关键技术参数汇总于表2-1。能量型储能（LFP/VRB/H2）的单位容量成本较低但C-rate较小，适合长时间尺度的能量吞吐；功率型储能（SC/FW）的C-rate极高（分别为10和5），适合短时大功率支撑，但单位容量成本昂贵。LFP锂电池以 ',
        M(r'850\,\text{元/kWh}'), ' 的单位容量成本具有显著的成本优势，使其在实际优化结果中通常占储能容量配置的99%以上。H2氢燃料电池的往返效率仅 ',
        M(r'\eta_c \times \eta_d = 0.6 \times 0.5 = 0.3'), '（30%），意味着存储1kWh光伏电力仅能释放0.3kWh，是导致其在实际优化中几乎不被选中的技术性原因。',
    ])

    # Placeholder for Table 2-1
    add_body_with_inline(doc, ['表2-1 五种储能设备关键技术参数（此处插入参数表）'])

    # ===== 2.3 =====
    add_heading2(doc, '2.3 光伏出力与负载模型')

    add_body_with_inline(doc, [
        '光伏出力数据来源于黑龙江省大庆地区全年实测光伏发电数据，采样间隔为15分钟，全年共35040个数据点。原始数据中存在的传感器故障、夜间非零出力和孤立零出力日等数据质量问题，将在第3章详细讨论清洗策略。',
    ])

    add_body_with_inline(doc, [
        '负载模型采用合成生成方式。由于缺乏实测负载数据，负载曲线基于光伏装机容量按比例设定，以模拟典型日负荷模式。负载功率满足：',
    ])
    add_equation_para(doc,
        r'P_{load}(t) = P_{pv,peak} \cdot k_{load} \cdot S(t)',
        '2-7')

    add_body_with_inline(doc, [
        '其中 ', M(r'P_{pv,peak}'), ' 为光伏峰值功率；', M(r'k_{load} = 0.7'), ' 为负载比例系数；',
        M(r'S(t)'), ' 为归一化日负荷形状曲线，模拟人类作息规律（白天用电高峰、夜间低谷、傍晚二次高峰）。负载曲线施加±5%的随机扰动以模拟实际用电的不确定性。',
    ])

    # ===== 2.4 =====
    add_heading2(doc, '2.4 全寿命周期成本模型')

    add_body_with_inline(doc, [
        '全寿命周期成本（Life Cycle Cost, ', M(r'\text{LCC}'), '）是本优化问题的核心目标函数，涵盖微电网系统从初始投资到退役回收的全部经济成本。LCC由六项组成：',
    ])
    add_equation_para(doc,
        r'C_{LCC} = C_{INV} + C_{OM} + C_{REP} - C_{RES} + C_{RUN} + C_{LER}',
        '2-8')

    # 2.4.1
    add_heading3(doc, '2.4.1 初始投资成本')
    add_body_with_inline(doc, [
        '初始投资成本包括储能设备的容量成本（与安装容量 ', M(r'E(ess)'), ' 成正比）和功率成本（与配置功率 ',
        M(r'P(ess)'), ' 成正比），以及电网接入的通道建设成本：',
    ])
    add_equation_para(doc,
        r'C_{INV} = \sum_{ess}\left[C_{inv}^E(ess) \cdot E(ess) + C_{inv}^P(ess) \cdot P(ess)\right] + C_{inv}^{grid} \cdot P_{grid,\max}',
        '2-9')

    add_body_with_inline(doc, [
        '其中 ', M(r'C_{inv}^E(ess)'), ' 为各储能的单位容量投资成本（元/kWh），', M(r'C_{inv}^P(ess)'), ' 为单位功率投资成本（元/kW），',
        M(r'C_{inv}^{grid} = 800\,\text{元/kW}'), ' 为电网接入通道的单位投资成本，', M(r'P_{grid,\max}'), ' 为电网最大交互功率（kW）。',
    ])

    # 2.4.2
    add_heading3(doc, '2.4.2 运维成本')
    add_body_with_inline(doc, [
        '运维成本涵盖项目周期内储能设备和电网接入设备的日常维护费用：',
    ])
    add_equation_para(doc,
        r'C_{OM} = \sum_{ess} C_{om}^{daily}(ess) \cdot E(ess) \cdot 365 \cdot T_{proj} + C_{om}^{grid} \cdot T_{proj}',
        '2-10')

    add_body_with_inline(doc, [
        '其中 ', M(r'C_{om}^{daily}(ess)'), ' 为各储能的日运维成本系数（元/kWh/天），', M(r'T_{proj} = 20'), ' 年为项目评价周期，',
        M(r'C_{om}^{grid} = 10000\,\text{元/年}'), ' 为电网通道的年运维费。',
    ])

    # 2.4.3
    add_heading3(doc, '2.4.3 更换成本')
    add_body_with_inline(doc, [
        '当储能设备的日历寿命 ', M(r'L_{cal}(ess)'), ' 短于 ', M(r'T_{proj}'), ' 时，需要在寿命到期后进行更换。更换成本按初始投资的一定比例计算（考虑部分基础设施可复用）：',
    ])
    add_equation_para(doc,
        r'C_{REP} = \sum_{ess} C_{rep}^{ratio}(ess) \cdot \left[C_{inv}^E(ess) \cdot E(ess) + C_{inv}^P(ess) \cdot P(ess)\right] \cdot \max\left(0, \lceil\frac{T_{proj}}{L_{cal}(ess)}\rceil - 1\right)',
        '2-11')

    add_body_with_inline(doc, [
        '其中 ', M(r'C_{rep}^{ratio}(ess)'), ' 为更换成本比例。例如，LFP的日历寿命为10年，更换次数 ',
        M(r'\lceil 20/10 \rceil - 1 = 1'), ' 次（第10年更换）；VRB为15年，更换1次；H2/SC/FW均为20年，无需更换。',
    ])

    # 2.4.4
    add_heading3(doc, '2.4.4 残值回收')
    add_body_with_inline(doc, [
        '项目周期结束时，储能设备仍具有剩余价值。残值回收按初始投资的一定比例估算：',
    ])
    add_equation_para(doc,
        r'C_{RES} = \sum_{ess} C_{res}^{ratio}(ess) \cdot \left[C_{inv}^E(ess) \cdot E(ess) + C_{inv}^P(ess) \cdot P(ess)\right]',
        '2-12')

    add_body_with_inline(doc, [
        '残值比例 ', M(r'C_{res}^{ratio}(ess)'), ' 因储能技术而异：LFP退役电池可梯次利用（估值10%），VRB电解液中钒元素回收价值较高（估值15%），SC碳材料几乎无回收价值（估值2%）。',
    ])

    # 2.4.5
    add_heading3(doc, '2.4.5 运行成本')
    add_body_with_inline(doc, [
        '运行成本由内层线性规划求解得到，反映系统在给定容量配置下的最优运行经济性。各典型日的日运行成本经加权求和后，外推至20年周期：',
    ])
    add_equation_para(doc,
        r'C_{RUN} = \sum_{td=1}^{n_{td}} w_{td} \cdot C_{run}^{daily}(td) \cdot 365 \cdot T_{proj}',
        '2-13')

    add_body_with_inline(doc, [
        '其中 ', M(r'C_{run}^{daily}(td)'), ' 为典型日 ', M(r'td'), ' 的日运行成本，由内层LP在给定外层容量决策下求解最优调度得到，具体构成将在第4章阐述。',
    ])

    # 2.4.6
    add_heading3(doc, '2.4.6 可靠性惩罚')
    add_body_with_inline(doc, [
        '供电可靠性采用失电率（Loss of Energy Expectation, ', M(r'\text{LER}'), '）指标衡量。LER定义为系统未能满足的负荷电量与总负荷需求之比：',
    ])
    add_equation_para(doc,
        r'\overline{LER} = \sum_{td} w_{td} \cdot \frac{\sum_t P_{short}(td,t) \cdot \Delta t}{\sum_t P_{load}(td,t) \cdot \Delta t}',
        '2-14')

    add_body_with_inline(doc, [
        '其中 ', M(r'P_{short}(td,t)'), ' 为典型日 ', M(r'td'), ' 在时刻 ', M(r't'), ' 的失电功率（kW），属于内层LP的松弛变量——当所有供电资源已用尽时，LP通过"购买"失电来满足功率平衡方程，代价为高昂的失电惩罚成本。',
    ])

    add_body_with_inline(doc, [
        '本研究采用惩罚函数法处理LER约束，将约束违反转化为目标函数中的经济代价：',
    ])

    add_equation_para(doc,
        r'C_{LER} = \begin{cases} 0 & \text{if } \overline{LER} \leq \varepsilon \\ P_{base} + P_{slope} \times (\overline{LER} - \varepsilon) & \text{if } \overline{LER} > \varepsilon \end{cases}',
        '2-15')

    add_body_with_inline(doc, [
        '其中 ', M(r'\varepsilon = 1\%'), ' 为LER允许上限，', M(r'P_{base} = 1 \times 10^6'), ' 元为惩罚基数，',
        M(r'P_{slope} = 5 \times 10^6'), ' 元/LER为边际惩罚斜率。这组参数通过LFP容量扫描法系统校准（详见第4章4.4节），确保不可行解（',
        M(r'\overline{LER} > 1\%'), '）的惩罚后LCC始终大于所有可行解的LCC，使GA稳定收敛到可行区域。',
    ])

    # ===== 2.5 =====
    add_heading2(doc, '2.5 电网交互与碳排放模型')

    add_heading3(doc, '2.5.1 分时电价机制')
    add_body_with_inline(doc, [
        '系统通过电网通道与主网进行功率交换。购电价格采用分时电价（TOU）机制，参照黑龙江省一般工商业分时电价设置五个时段：谷时段（23:00-07:00） ',
        M(r'0.35\,\text{元/kWh}'), '、平时段（07:00-10:00, 15:00-18:00） ', M(r'0.70\,\text{元/kWh}'), '、峰时段（10:00-15:00） ',
        M(r'1.20\,\text{元/kWh}'), '、尖峰时段（18:00-21:00） ', M(r'1.50\,\text{元/kWh}'), '。售电价格固定为 ',
        M(r'0.30\,\text{元/kWh}'), '，低于谷时购电价，从机制上消除了"谷时购电、峰时售电"的套利空间。',
    ])

    add_body_with_inline(doc, [
        '电网交互的功率交换受到通道容量的约束：',
    ])
    add_equation_para(doc,
        r'0 \leq P_{grid,buy}(t) \leq P_{grid,\max}, \quad 0 \leq P_{grid,sell}(t) \leq P_{grid,\max} \quad \forall t',
        '2-16')

    add_heading3(doc, '2.5.2 碳排放约束与碳税')
    add_body_with_inline(doc, [
        '系统的碳排放仅来自电网购电（光伏发电和储能充放电视为零碳排放）。日碳排放量按电网购电量乘以碳排放因子计算：',
    ])
    add_equation_para(doc,
        r'E_{carbon} = EF \cdot \sum_{t=0}^{95} P_{grid,buy}(t) \cdot \Delta t',
        '2-17')

    add_body_with_inline(doc, [
        '其中 ', M(r'EF = 0.785\,\text{kgCO}_2\text{/kWh}'), ' 为碳排放因子，取自国家发改委《中国区域电网基准线排放因子》中东北区域电网的数值。',
    ])

    add_body_with_inline(doc, [
        '碳排放的经济成本通过碳税机制内化到目标函数中。碳税税率设为 ', M(r'c_{tax} = 0.05\,\text{元/kgCO}_2'), '，即每购电1kWh产生约0.039元的碳税附加：',
    ])
    add_equation_para(doc,
        r'C_{carbon} = E_{carbon} \cdot c_{tax} = EF \cdot c_{tax} \cdot \sum_{t} P_{grid,buy}(t) \cdot \Delta t',
        '2-18')

    add_body_with_inline(doc, [
        '此外，本研究引入碳预算（Carbon Budget, ', M(r'CB'), '）作为硬约束，限制系统每日从电网购电产生的碳排放上限：',
    ])
    add_equation_para(doc,
        r'E_{carbon} \leq CB_{\max} \quad \forall td',
        '2-19')

    add_body_with_inline(doc, [
        '碳预算设置了四个研究档次：无约束（', M(r'CB = \infty'), '）、宽松档（', M(r'CB = 800\,\text{kgCO}_2\text{/天}'), '）、中等档（',
        M(r'CB = 500\,\text{kgCO}_2\text{/天}'), '）和严格档（', M(r'CB = 300\,\text{kgCO}_2\text{/天}'), '）。碳预算越严格，系统越倾向于使用储能和本地光伏供电而非购买网电。',
    ])

    add_heading3(doc, '2.5.3 考虑电网交互的功率平衡方程')
    add_body_with_inline(doc, [
        '引入电网交互后，每个时刻的功率平衡方程扩展为：',
    ])
    add_equation_para(doc,
        r'P_{pv}(t) + \sum_{ess}\left[P_d(ess,t) - P_c(ess,t)\right] + P_{grid,buy}(t) - P_{grid,sell}(t) + P_{short}(t) = P_{load}(t) + P_{curt}(t)',
        '2-20')

    add_body_with_inline(doc, [
        '该方程是内层LP的核心约束。左边为所有可能的电力来源（光伏+储能净放电+购电+失电补充），右边为所有可能的电力去向（负载+弃光+售电），方程保证了每个15分钟步长内的能量守恒。其中 ',
        M(r'P_{short}(t)'), ' 和 ', M(r'P_{curt}(t)'), ' 为松弛变量——当供电能力不足时通过 ',
        M(r'P_{short}'), ' 补充（有高昂惩罚），当光伏过剩且储能已满时通过 ', M(r'P_{curt}'), ' 消纳多余电力。松弛变量保证了LP在任何极端场景下均有可行解。',
    ])

    add_body_with_inline(doc, [
        '本章建立的系统模型构成了双层优化框架的数学基础。第3章将讨论如何将全年光伏数据压缩为典型日场景，第4章将详细阐述外层启发式算法和内层线性规划的求解方法。',
    ])

    output_path = 'D:/能源互联网综合实验/结项论文/第2章_系统建模_v2.docx'
    doc.save(output_path)
    print(f'第2章v2已保存: {output_path}')
    total = sum(len(p.text) for p in doc.paragraphs)
    print(f'段落数: {len(doc.paragraphs)}, 字数: {total}')

if __name__ == '__main__':
    create_chapter2()
