"""
生成第5章：递进式实验结果与分析
"""
import sys
sys.path.insert(0, 'D:/能源互联网综合实验/结项论文')
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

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

def create_chapter5():
    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.18)
        section.right_margin = Cm(3.18)

    add_heading1(doc, '5 递进式实验结果与分析')

    # === 5.1 ===
    add_heading2(doc, '5.1 实验总体设计')

    add_body(doc,
        '本研究采用5阶段递进式实验方案，每个阶段在上阶段基础上新增一项约束或机制，'
        '以逐层揭示不同因素对优化结果的影响规律。表5-1给出了各阶段的增量约束、关键参数'
        '和核心研究问题。'
    )

    add_body(doc,
        '表5-1 五阶段递进实验设计（此处插入实验设计总表）'
    )

    add_body(doc,
        '阶段0（基线，孤岛运行）：微电网与主网无连接，完全依靠光伏和储能满足负载，'
        '无碳排放约束。此阶段的目的是验证双层优化框架的基本可行性和LFP储能的主力地位。'
        '阶段1（电网交互）：引入电网通道（购售电）和TOU分时电价，研究并网对系统配置'
        '和经济性的根本性改变。阶段2（碳排放约束）：在电网交互基础上叠加碳税和碳预算'
        '约束，研究碳政策对储能-电网协同配置的影响。阶段3（电池老化）：引入基于循环次数'
        '的动态寿命模型，对比固定寿命假设下的配置偏差。阶段4（算法验证）：采用GA/PSO/DE'
        '三种算法对同一问题求解，交叉验证优化结果的可靠性。'
    )

    add_body(doc,
        '除非特别说明，本章数据均基于Z-score清洗 + K-means聚类（3典型日）的配置，'
        '外层GA参数为：种群30、迭代25-30代。'
    )

    # === 5.2 ===
    add_heading2(doc, '5.2 电网交互的影响分析')

    add_body(doc,
        '阶段1在阶段0的孤岛模型基础上引入电网交互机制，允许系统从主网购电补充缺额并向主网'
        '售出多余光伏电力。表5-2对比了孤岛运行（v2 K-means结果）和并网运行（v3 Phase 1'
        '结果）的关键指标。'
    )

    add_body(doc,
        '表5-2 孤岛运行 vs 并网运行关键指标对比（此处插入对比表）'
    )

    add_body(doc,
        '并网运行对系统配置产生了根本性影响：LCC从526.12万元降至337.71万元，降幅达35.8%。'
        'LFP容量从3279kWh骤降至1311kWh，降幅达60.0%。这一显著变化的原因在于：在孤岛模式'
        '下，系统必须完全依靠储能来应对夜间的持续用电需求（光伏夜间出力为零），因此不得不'
        '配置大量LFP储能以确保供电可靠性。引入电网后，夜间负荷可由购电满足，储能角色从'
        '"唯一备用电源"转变为"削峰填谷的经济性工具"——仅在电价较高时段放电替代购电，'
        '在电价较低时段充电储备。'
    )

    add_body(doc,
        'LER从0.32%（孤岛）降至0.00%（并网），表明电网提供了完全的供电保障。值得注意的是，'
        '在并网模式下，K-means配置的LFP功率从孤岛的314kW降至约100kW级，C-rate利用率从'
        '0.096降至约0.08，表明储能的功率配置不再由极端场景的峰值缺额决定，而是由经济性'
        '调度中的最优充放电功率决定。'
    )

    add_body(doc,
        '三个聚类方法在并网模式下的LCC排序为：DBSCAN（261.44万元）< Hierarchical'
        '（283.48万元）< K-means（337.71万元），与孤岛模式一致——权重越集中，LCC越低。'
        '但这一"低成本"是以牺牲极端天气日可靠性为代价的（DBSCAN低权重日的LER在孤岛下'
        '高达58%，并网虽可降至0%但需要配置315.6kW的电网通道，其隐含的碳排放未纳入'
        '阶段1的目标函数）。'
    )

    # === 5.3 ===
    add_heading2(doc, '5.3 碳排放约束的影响分析')

    add_body(doc,
        '阶段2在电网交互基础上引入碳排放约束（碳税+碳预算），研究不同碳预算水平下系统的'
        '储能-电网协同配置变化。表5-3给出了四种碳预算水平下的关键指标对比（K-means聚类，'
        '固定寿命）。'
    )

    add_body(doc,
        '表5-3 不同碳预算水平下系统配置与成本对比（此处插入碳预算对比表）'
    )

    add_body(doc,
        '碳预算的引入改变了优化器在"储能投资"和"电网购电"之间的权衡。在无碳约束'
        '条件下，优化器倾向于配置较小的储能容量（LFP=1311kWh）和适中的电网通道，利用廉价'
        '的谷时购电满足夜间负荷——这是一种"纯经济最优"的策略。当碳预算收紧至800 kgCO2/天'
        '时，LCC从338万元跃升至613万元（+81%），LFP容量从1311kWh增至约3200kWh，电网购电'
        '量显著下降。系统从"买电为主"转变为"储能为主"，碳排放从无约束水平大幅降低。'
    )

    add_body(doc,
        '当碳预算进一步收紧至500 kgCO2/天时，LCC为376万元（低于800档的613万元），这一'
        '"反常"结果反映了启发式优化在更严格约束下的搜索行为差异——800档的GA可能陷入了'
        '一个次优的局部最优配置，而500档的GA恰好发现了更优的储能-电网配比。这表明在'
        '碳约束条件下，目标函数景观变得更加复杂，单一GA运行的结果需要多轮验证。'
    )

    add_body(doc,
        '当碳预算严格至300 kgCO2/天时，LCC升至742万元（+120%相对无约束），系统几乎完全'
        '依赖储能和光伏：LFP容量达到约5000kWh，电网通道仅用于应急备用。碳排放降至约49'
        '吨/年的极低水平（仅为800档的约1/3），但经济代价显著——LCC的增额几乎全部来自'
        '储能投资和更换成本（LFP的第10年更换使更换成本从~100万元增至~200万元）。'
    )

    add_body(doc,
        '总的趋势是清晰的：碳预算越严格 → 系统对储能的依赖越大 → 储能容量和投资越高 → '
        '电网购电和碳排放越低。碳预算实质上设定了"允许从电网获取多少碳密集型电力"的上限，'
        '超出部分必须由零碳的储能和本地光伏承担。这体现了碳约束在驱动能源系统从"化石能源'
        '依赖"向"本地可再生能源消纳"转型中的核心作用。'
    )

    # === 5.4 ===
    add_heading2(doc, '5.4 电池老化模型对比')

    add_body(doc,
        '阶段3将电池寿命建模从简单的"固定日历寿命"升级为"基于循环次数的动态寿命"，'
        '以更真实地反映储能使用强度对寿命和更换成本的影响。在固定寿命模型中，LFP被假定'
        '为每10年更换一次，与使用强度无关。在动态寿命模型中，LFP的实际寿命取决于每日的'
        '充放电循环次数：'
    )

    add_body(doc,
        '日循环次数 = 日放电能量 / 可用容量；年循环次数 = 日循环次数 × 365；循环寿命'
        '= 标称循环寿命（3000次）/ 年循环次数；实际寿命 = min(循环寿命, 日历寿命10年)。'
        '例如，若LFP每天平均循环0.8次（即每天放出80%容量的能量），则循环寿命=3000/'
        '(0.8×365)≈10.3年，取min(10.3, 10)=10年，与固定寿命相同。'
        '但若每天循环2次（高使用强度），则循环寿命=3000/(2×365)≈4.1年，远短于固定寿命'
        '假设的10年。'
    )

    add_body(doc,
        '表5-4 固定寿命 vs 动态寿命模型关键指标对比（碳预算=500kgCO2/天，此处插入对比表）'
    )

    add_body(doc,
        '实验结果表明：在平衡配置的K-means下，动态寿命使LCC从515万元升至615万元'
        '（+19.5%）。增幅的主要来源是更换成本的上升——在动态模型下，频繁使用的LFP需要'
        '更频繁的更换（如每6-8年而非10年），20年周期内的更换次数从1次增至2次。为应对'
        '更高的更换成本，优化器倾向于在动态寿命下同时增加储能投资（从271万增至365万）和'
        '电网通道容量（从82kW增至265kW），通过"更大容量+更大电网"的组合分散放电压力、'
        '降低单台设备的循环频率，从而延长寿命。'
    )

    add_body(doc,
        '这一发现对工程实践具有重要启示：采用固定寿命假设进行储能容量优化将系统性低估'
        '约15-20%的全寿命周期成本，可能导致项目经济性评估偏乐观。动态寿命模型虽然在计算上'
        '增加了复杂度（目标函数中的更换次数不再是常数，而是依赖于运行策略的函数），但对于'
        '保障投资决策的准确性是必要的。'
    )

    # === 5.5 ===
    add_heading2(doc, '5.5 优化算法交叉验证')

    add_body(doc,
        '阶段4采用GA、PSO、DE三种启发式算法对同一问题（碳预算=500 kgCO2/天，动态寿命，'
        '所有聚类方法）进行求解，以交叉验证优化结果的可靠性。实验结果汇总于表5-5。'
    )

    add_body(doc,
        '表5-5 GA vs PSO vs DE三种算法性能对比（此处插入算法对比表）'
    )

    add_body(doc,
        '在算法性能排名上：GA平均LCC最低（504万元）、收敛最稳定（不同聚类方法的标准差'
        '最小）；PSO找到了全局最优解（Hierarchical下LCC=412.91万元），但不同聚类方法间'
        '的结果波动较大；DE在所有三种聚类方法下均未找到优于GA和PSO的解，平均LCC最高'
        '（596万元），且收敛速度最慢。'
    )

    add_body(doc,
        'DE在本问题中表现不佳的可能原因包括：（1）DE的差异向量操作在11维空间中随机性'
        '过大，缺乏精英保护机制使得已发现的好基因容易在变异中丢失；（2）适应度景观在'
        '容量-功率-电网的联合空间中可能存在多个陡峭的谷地，DE的均匀变异幅度难以在这些'
        '谷地间有效跳转；（3）DE的参数（F=0.8，CR=0.9）可能对本问题不够适配。'
    )

    add_body(doc,
        '三种算法交叉验证的核心结论是：PSO+Hierarchical配置（LCC=412.91万元）是已发现的'
        '全局最优解，但该配置基于权重极度倾斜的层次聚类典型日，其低权重日风险较大。综合'
        '可靠性和经济性，K-means + GA配置（LCC=428.03万元）更适合作为工程推荐方案——'
        '它在LER保障和成本之间取得了最佳平衡。'
    )

    add_body(doc,
        '从v1到v4（Phase 4完成态）的版本演进揭示了优化模型的逐步完善过程。图5-1以'
        'LCC和核心配置为线索，展示了v1（孤岛基础模型，LCC=524万）→ v3 Phase 1（并网，'
        'LCC=338万，引入电网后成本骤降）→ Phase 2（碳约束，LCC=376-613万）→ Phase 3'
        '（动态寿命，LCC=615万）→ Phase 4（PSO最优，LCC=413万）的演进路径。每一版本'
        '的增量改变都对应着特定物理机制或经济约束的引入，LCC的波动反映了优化器在不断'
        '扩大的约束空间中寻找新平衡点的过程。'
    )

    # Save
    output_path = 'D:/能源互联网综合实验/结项论文/第5章_实验结果与分析.docx'
    doc.save(output_path)
    print(f'第5章已保存至: {output_path}')
    total = sum(len(p.text) for p in doc.paragraphs)
    print(f'段落数: {len(doc.paragraphs)}, 字数: {total}')

if __name__ == '__main__':
    create_chapter5()
