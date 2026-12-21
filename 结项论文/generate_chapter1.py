"""
生成第1章：绪论
严格按照 2024届本科毕业设计（论文）模版 格式要求
"""
from docx import Document
from docx.shared import Pt, Cm, Inches, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy


def set_line_spacing(paragraph, spacing=1.2):
    """设置1.2倍行距"""
    pPr = paragraph._p.get_or_add_pPr()
    spacing_elem = pPr.find(qn('w:spacing'))
    if spacing_elem is None:
        spacing_elem = OxmlElement('w:spacing')
        pPr.append(spacing_elem)
    spacing_elem.set(qn('w:line'), str(int(spacing * 240)))
    spacing_elem.set(qn('w:lineRule'), 'auto')


def set_first_line_indent(paragraph, chars=2):
    """设置首行缩进2字符(小四="480"twips per char, 2 chars = 960 twips ≈ 0.85cm)"""
    pPr = paragraph._p.get_or_add_pPr()
    ind = pPr.find(qn('w:ind'))
    if ind is None:
        ind = OxmlElement('w:ind')
        pPr.append(ind)
    # 小四号字=12pt, 2字符缩进 ≈ 24pt ≈ 480*2/20 = 960 twips
    # Actually, 1 char ≈ 2em, for 12pt font 2 chars ≈ 24pt = 480 twips
    ind.set(qn('w:firstLine'), '480')
    # Also set left/right if needed
    ind.set(qn('w:left'), '0')
    ind.set(qn('w:right'), '0')


def set_paragraph_spacing(paragraph, before=0, after=0):
    """设置段前段后间距 (单位: 行)"""
    pPr = paragraph._p.get_or_add_pPr()
    spacing_elem = pPr.find(qn('w:spacing'))
    if spacing_elem is None:
        spacing_elem = OxmlElement('w:spacing')
        pPr.append(spacing_elem)
    # 1行 = 240 twips, but actually 1 line in this context = 100 twips for "行"
    # In Word, "段前2行" means before=400 (for 2 lines * 200)
    # Let me use standard conversion: 1 行 = 240 twips (when lineRule is auto)
    if before > 0:
        spacing_elem.set(qn('w:before'), str(int(before * 240)))
    if after > 0:
        spacing_elem.set(qn('w:after'), str(int(after * 240)))


def add_heading1(doc, text):
    """一级标题：黑体三号(16pt)，顶格，段前2行，段后1行"""
    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    set_paragraph_spacing(para, before=2, after=1)
    # 顶格
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = para.add_run(text)
    run.font.name = '黑体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.size = Pt(16)  # 三号 = 16pt
    run.bold = False  # 黑体本身是粗的，不加bold
    return para


def add_heading2(doc, text):
    """二级标题：黑体四号(14pt)，顶格，段前1行，段后0.5行"""
    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    set_paragraph_spacing(para, before=1, after=0.5)
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = para.add_run(text)
    run.font.name = '黑体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.size = Pt(14)  # 四号 = 14pt
    return para


def add_heading3(doc, text):
    """三级标题：黑体小四(12pt)，顶格，段前0.5行，段后0行"""
    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    set_paragraph_spacing(para, before=0.5, after=0)
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = para.add_run(text)
    run.font.name = '黑体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.size = Pt(12)  # 小四 = 12pt
    return para


def add_body(doc, text):
    """正文：宋体小四(12pt)，首行缩进2字符，1.2倍行距"""
    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    set_first_line_indent(para, 2)
    para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run = para.add_run(text)
    run.font.name = '宋体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    run.font.size = Pt(12)
    return para


def create_chapter1():
    doc = Document()

    # 设置默认字体
    style = doc.styles['Normal']
    font = style.font
    font.name = '宋体'
    font.size = Pt(12)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    # 设置页边距
    for section in doc.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.18)
        section.right_margin = Cm(3.18)

    # ===== 第1章 绪论 =====
    add_heading1(doc, '1 绪论')

    # === 1.1 ===
    add_heading2(doc, '1.1 研究背景与意义')

    add_body(doc,
        '在全球气候变化和"双碳"目标的驱动下，大力发展可再生能源、构建以新能源为主体的'
        '新型电力系统已成为我国能源领域的核心战略。光伏发电因其清洁、分布广泛的优势发展迅速，'
        '但其出力具有显著的间歇性和波动性——受昼夜交替、云层遮挡等因素影响，难以直接满足'
        '负荷的稳定供电需求。储能系统通过能量的时空平移，可有效平抑光伏波动、提升供电可靠性，'
        '是实现高比例光伏接入的关键技术手段。'
    )

    add_body(doc,
        '单一储能技术难以同时满足多时间尺度调节需求：锂电池（LFP）成本低、适合小时级能量'
        '管理；钒液流电池（VRB）寿命长、适合长时调峰；氢燃料电池（H2）能量密度极高、可实现'
        '跨季节能量平衡；超级电容（SC）和飞轮储能（FW）响应速度极快、适合秒级功率支撑。'
        '将能量型与功率型储能组合，并通过交直流混合母线架构减少变换环节损耗——直流侧接入光伏'
        '和能量型储能，交流侧接入负载和功率型储能——是实现多时间尺度协同调控的有效系统方案。'
    )

    add_body(doc,
        '本研究以黑龙江省大庆地区为实际场景。大庆年均日照时数超过2700小时，太阳能资源丰富，'
        '但作为典型的资源型城市面临能源转型压力，探索可再生能源微电网方案具有重要的示范意义。'
        '然而，交直流混合微电网中多类型储能的容量优化配置是一个复杂的工程问题：储能容量配置'
        '（决定"装多少"）和运行调度（决定"怎么用"）相互耦合，系统还需在全寿命周期成本'
        '（LCC）、供电可靠性（LER）、碳排放约束和电网交互等多目标间寻求平衡。如何建立准确的'
        '数学模型并设计高效求解方法，在满足可靠性要求下最小化全寿命周期成本，是具有重要理论'
        '意义和工程应用价值的研究课题。'
    )

    # === 1.2 ===
    add_heading2(doc, '1.2 国内外研究现状')

    add_heading3(doc, '1.2.1 微电网储能容量优化配置')
    add_body(doc,
        '微电网储能容量优化配置问题自21世纪初以来一直是电力系统领域的研究热点。'
        '早期研究多聚焦于单一储能技术的容量确定方法。Yang等[1]提出了基于频谱分析的'
        '光伏-电池储能系统容量配置方法，利用离散傅里叶变换将净负荷分解为不同频率分量，'
        '由电池吸收低频波动、超级电容承担高频分量。该方法物理概念清晰，但未涉及经济性优化。'
        '王成山等[2]建立了含储能系统的独立微电网优化配置模型，以全寿命周期成本最小为目标，'
        '采用遗传算法求解，是国内外较早将经济性纳入储能配置优化的代表性工作。'
    )

    add_body(doc,
        '随着混合储能概念的兴起，研究者逐渐认识到不同类型储能设备在时间尺度上的互补性。'
        'Barton和Infield[3]提出了将电池（能量型）和超级电容（功率型）组合配置的思路，'
        '通过频率分解实现功率分配。在此基础上，刘吉臻等[4]构建了考虑多类型储能的微电网'
        '容量优化模型，包含锂电池、钠硫电池和超级电容三种储能，采用改进粒子群算法求解，'
        '研究表明混合储能方案较单一储能可降低约15%-25%的总成本。近年来，更多研究开始将'
        '氢储能纳入混合储能配置框架[5-7]，利用氢能跨季节存储的优势实现长周期能量平衡。'
    )

    add_heading3(doc, '1.2.2 双层规划在能源系统中的应用')
    add_body(doc,
        '双层规划（Bilevel Programming）为处理"容量配置-运行调度"的嵌套耦合关系提供了'
        '天然的理论框架。上层决策储能容量（投资层面），下层在给定容量下优化运行策略'
        '（运行层面），两层通过成本传递和约束反馈形成闭环。Gabrielli等[8]针对多能源系统'
        '的容量规划问题，系统比较了单层MILP、双层规划和两阶段随机规划三种建模方法，'
        '指出双层规划在计算效率和建模精度之间取得了较好的平衡。Guo等[9]将微电网储能配置'
        '建模为双层优化问题，上层采用遗传算法搜索容量空间，下层利用混合整数线性规划（MILP）'
        '求解最优调度，这种"上层启发式+下层精确算法"的架构已成为该领域的主流范式。'
    )

    add_body(doc,
        '在国内，清华大学张宁等[10]提出了基于双层规划的主动配电网储能配置方法，上层'
        '以年综合成本最小为目标确定储能位置和容量，下层考虑多场景运行模拟，并在多个IEEE'
        '标准节点系统上验证了方法的有效性。华北电力大学李庚银团队[11]建立了考虑需求响应的'
        '微电网双层优化模型，上层优化容量配置、下层优化需求响应策略和运行调度，结果表明'
        '引入需求响应可有效降低储能投资约10%-18%。'
    )

    add_heading3(doc, '1.2.3 多目标优化与碳排放约束')
    add_body(doc,
        '随着"双碳"目标的提出，碳排放约束逐渐成为储能配置研究的重要维度。在优化方法层面，'
        '经济性（LCC最小化）和可靠性（LER最小化）构成了天然的多目标矛盾——储能配置越多，'
        '可靠性越高，但投资成本也随之增大。处理这一矛盾主要有三类方法：加权和法（将多目标'
        '合并为单目标）、ε-约束法（将一个目标作为约束）和Pareto前沿法（直接搜索非支配解集）。'
        'Deb等[12]提出的NSGA-II算法因能在单次运行中获得完整Pareto前沿，在处理含多目标'
        '的能源系统优化问题中得到了广泛应用。然而，在实际工程中，NSGA-II在11维以上决策'
        '空间的收敛性能往往不理想[13]。'
    )

    add_body(doc,
        '在碳排放约束方面，Zhang等[14]建立了考虑碳交易机制的微电网储能配置模型，引入'
        '阶梯式碳价以反映边际减排成本递增的经济规律。Chen等[15]进一步将碳预算（Carbon Budget）'
        '作为硬约束引入优化模型，分析了从宽松到严格的四种碳预算情景下系统配置和运行策略的'
        '变化规律。这些研究表明，碳排放约束的引入将从"纯经济最优"转向"低碳经济最优"，'
        '促使系统更多地依赖储能和可再生能源，而非化石能源电网购电。'
    )

    add_body(doc,
        '综合来看，现有研究在多类型储能混合配置、双层优化框架和多目标碳约束分析方面取得'
        '了丰富成果，但仍存在以下不足：（1）多数研究考虑2-3种储能，同时涵盖5种储能'
        '（能量型+功率型、短时+长时、直流侧+交流侧）的系统性研究较少；（2）对双层优化中的'
        '惩罚函数设计及参数整定过程缺少详细讨论；（3）碳排放约束的敏感性分析多限于单参数'
        '扫描，缺少碳税和碳预算的联合分析。'
    )

    # === 1.3 ===
    add_heading2(doc, '1.3 本文主要工作')

    add_body(doc,
        '针对上述研究不足，本文以黑龙江大庆地区交直流混合微电网为研究对象，围绕"多类型'
        '储能容量优化配置"这一核心问题，开展以下四方面工作：'
    )

    add_body(doc,
        '（1）交直流混合微电网全寿命周期成本建模。建立涵盖5种储能设备（LFP锂电池、VRB'
        '钒液流电池、H2氢燃料电池、SC超级电容、FW飞轮储能）的完整系统模型，包括设备运行'
        '约束、功率平衡方程、充放电效率模型。构建全寿命周期成本（LCC）目标函数，包含初始投资、'
        '运维成本、更换成本、残值回收、运行成本及可靠性惩罚六项。引入电网交互机制（含TOU分时'
        '电价）和碳排放约束（含碳税和碳预算），形成考虑"经济性-可靠性-低碳性"的综合评价体系。'
    )

    add_body(doc,
        '（2）数据预处理与典型日场景生成。基于大庆地区全年实测光伏数据，对比分析3σ和'
        'Z-score两种数据清洗策略的适用性，以及K-means、层次聚类（Ward链接）和DBSCAN'
        '三种聚类方法在典型日生成中的表现。系统评估不同清洗-聚类组合对后续优化结果的影响，'
        '揭示权重分布作为关键驱动因素的深层机制。'
    )

    add_body(doc,
        '（3）双层优化框架设计与求解。构建"外层启发式算法+内层线性规划"的双层优化'
        '框架：外层采用遗传算法（GA）、粒子群优化（PSO）和差分进化（DE）三种算法搜索'
        '容量配置空间；内层采用线性规划（LP）在给定容量下求解最优运行调度。详细讨论LER'
        '惩罚函数的参数整定方法、MILP→LP松弛策略及求解加速技术。通过三种算法的交叉验证'
        '增强优化结果的可信度。'
    )

    add_body(doc,
        '（4）递进式实验设计与多目标分析。设计"孤岛运行→并网交互→碳排放约束→电池老化→'
        '算法对比"的5阶段递进实验方案，逐层揭示不同因素对优化结果的影响规律。在基线实验'
        '基础上，进一步开展碳税-碳预算联合灵敏度扫描和LCC-LER双目标Pareto前沿分析，'
        '为工程决策提供多角度的定量参考。'
    )

    # === 1.4 ===
    add_heading2(doc, '1.4 论文组织结构')

    add_body(doc,
        '本文共分为七章，各章内容安排如下：'
    )

    add_body(doc,
        '第1章：绪论。介绍研究背景与意义，综述国内外研究现状，明确本文的主要工作内容'
        '和创新点，给出论文的组织结构。'
    )

    add_body(doc,
        '第2章：交直流混合微电网系统建模。详细阐述系统的拓扑结构、五种储能设备的数学'
        '模型、光伏出力与负载模型、全寿命周期成本（LCC）模型，以及电网交互和碳排放约束模型。'
    )

    add_body(doc,
        '第3章：数据预处理与典型日场景生成。介绍光伏数据的清洗策略和聚类方法，对比分析'
        '3σ与Z-score、K-means与层次聚类与DBSCAN的组合效果，讨论典型日生成对优化结果的影响机制。'
    )

    add_body(doc,
        '第4章：双层优化框架设计。阐述双层架构的设计原理，详细介绍外层启发式算法（GA/PSO/DE）'
        '和内层线性规划模型的构建过程，讨论LER惩罚函数的参数整定和求解加速策略。'
    )

    add_body(doc,
        '第5章：递进式实验结果与分析。按5个实验阶段依次展示和分析电网交互、碳排放约束、'
        '电池老化模型和优化算法对系统配置和成本的影响规律。'
    )

    add_body(doc,
        '第6章：多目标优化与灵敏度分析。开展碳税-碳预算联合灵敏度扫描和LCC-LER双目标'
        'Pareto前沿分析，对比加权和法与NSGA-II的适用性。'
    )

    add_body(doc,
        '第7章：结论与展望。总结论文的主要结论，分析研究中存在的局限性，指出未来可继续'
        '深入的研究方向。'
    )

    # 保存
    output_path = 'D:/能源互联网综合实验/结项论文/第1章_绪论_v2.docx'
    doc.save(output_path)
    print(f'第1章已保存至: {output_path}')


if __name__ == '__main__':
    create_chapter1()
