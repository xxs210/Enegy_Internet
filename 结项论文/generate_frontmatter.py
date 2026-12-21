"""
生成前置部分：封面、中英文摘要、主要符号表
"""
import sys
sys.path.insert(0, 'D:/能源互联网综合实验/结项论文')
from docx import Document
from docx.shared import Pt, Cm, Inches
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

def add_special_title(doc, text):
    """用于摘要、符号表等标题"""
    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    set_paragraph_spacing(para, before=2, after=1)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run(text)
    run.font.name = '黑体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.size = Pt(16)
    return para

def create_frontmatter():
    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.18)
        section.right_margin = Cm(3.18)

    # ===== 封面 =====
    for _ in range(6):
        doc.add_paragraph()

    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run('交直流混合微电网储能容量优化配置研究')
    run.font.name = '黑体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.size = Pt(22)
    run.bold = True

    doc.add_paragraph()

    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run('课程设计结项论文（本科学位论文）')
    run.font.name = '宋体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    run.font.size = Pt(16)

    for _ in range(4):
        doc.add_paragraph()

    # 信息行
    info_items = [
        ('学    院', 'XXXX'),
        ('专    业', 'XXXX'),
        ('姓    名', 'XXXX'),
        ('学    号', 'XXXX'),
        ('指导教师', 'XXXX'),
    ]
    for label, value in info_items:
        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = para.add_run(f'{label}：{value}')
        run.font.size = Pt(14)

    doc.add_paragraph()
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run('2026年06月')
    run.font.size = Pt(14)

    # ===== 中文摘要 =====
    doc.add_page_break()

    add_special_title(doc, '摘  要')

    add_body(doc,
        '在"双碳"目标和新型电力系统建设背景下，交直流混合微电网以其高效率和灵活性成为'
        '分布式可再生能源消纳的重要技术方案。储能系统是保障微电网供电可靠性的关键设备，'
        '然而不同类型储能的成本、效率和响应特性差异显著，如何协调配置多种储能以最小化全寿命'
        '周期成本（LCC）并满足供电可靠性要求，是一个具有挑战性的工程优化问题。'
    )

    add_body(doc,
        '本文以黑龙江省大庆地区交直流混合微电网为研究对象，建立了涵盖5种储能设备'
        '（LFP锂电池、VRB钒液流电池、H2氢燃料电池、SC超级电容、FW飞轮储能）的全寿命周期'
        '成本模型和双层优化框架。外层采用遗传算法（GA）、粒子群优化（PSO）和差分进化（DE）'
        '三种启发式算法搜索11维容量配置空间；内层采用线性规划（LP）在给定容量下求解包含'
        '约1824个变量和3648条约束的最优运行调度。通过5阶段递进式实验——孤岛运行→并网交互'
        '→碳排放约束→电池动态老化→算法交叉验证——系统分析了不同因素对优化配置的影响规律。'
        '在基线实验基础上，进一步开展了碳税-碳预算联合灵敏度扫描和LCC-LER双目标Pareto前沿'
        '分析。'
    )

    add_body(doc,
        '实验结果表明：（1）LFP锂电池凭借显著的成本优势在所有场景中占据储能容量的99%以上；'
        '（2）Z-score清洗策略优于3σ方法，K-means聚类以均衡的权重分布成为最稳健的典型日生成'
        '方法；（3）引入电网交互后LCC降低约36%、LFP容量减少约60%，储能的角色从"备用电源"'
        '转变为"经济性工具"；（4）碳排放约束的收紧驱动系统从"电网依赖"转向"储能支撑"，'
        'LCC随碳预算收紧而上升；（5）动态寿命模型相比固定寿命模型使LCC上升15-20%，揭示了'
        '简化假设下成本低估的系统性偏差；（6）PSO找到全局最优解（412.91万元），GA在收敛'
        '稳定性上最优，DE性能最差；（7）LCC-LER Pareto前沿为不同可靠性需求下的成本权衡提供'
        '了完整的决策图谱。'
    )

    add_body(doc,
        '本文建立的数学模型、优化框架和分析方法可为交直流混合微电网的储能规划提供定量化的'
        '工程决策参考，所得结论对不同气候条件和政策情景下的微电网设计具有借鉴意义。'
    )

    # 关键词
    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    run = para.add_run('关键词：')
    run.font.name = '黑体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.size = Pt(12)
    run.bold = True
    run = para.add_run('交直流混合微电网；储能容量优化；双层规划；全寿命周期成本；碳排放约束；Pareto前沿')
    run.font.name = '宋体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    run.font.size = Pt(12)

    # ===== 英文摘要 =====
    doc.add_page_break()

    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    set_paragraph_spacing(para, before=2, after=1)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run('ABSTRACT')
    run.font.name = 'Times New Roman'
    run.font.size = Pt(16)
    run.bold = True

    # Abstract body paragraphs (English)
    en_paras = [
        'Under the dual-carbon targets and the construction of new power systems, AC/DC hybrid microgrids have emerged as an important technical solution for distributed renewable energy integration, owing to their high efficiency and flexibility. Energy storage systems (ESS) are critical for ensuring power supply reliability in microgrids. However, different storage technologies exhibit significant variations in cost, efficiency, and response characteristics. Coordinating multiple types of storage to minimize the Life Cycle Cost (LCC) while meeting reliability requirements constitutes a challenging engineering optimization problem.',

        'This study focuses on an AC/DC hybrid microgrid in the Daqing area of Heilongjiang Province, China. A comprehensive LCC model and a bilevel optimization framework encompassing five ESS types (LFP battery, VRB flow battery, H2 fuel cell, SC supercapacitor, and FW flywheel) are established. The outer level employs three heuristic algorithms (GA, PSO, DE) to search an 11-dimensional capacity configuration space, while the inner level solves optimal dispatch via Linear Programming (LP) with approximately 1,824 variables and 3,648 constraints. A five-stage progressive experiment — islanded operation → grid interconnection → carbon emission constraints → battery aging models → algorithm cross-validation — systematically analyzes the impact of different factors on optimal configuration. Joint carbon tax-carbon budget sensitivity scanning and LCC-LER bi-objective Pareto front analysis are further conducted.',

        'Experimental results show: (1) LFP batteries dominate over 99% of ESS capacity across all scenarios due to significant cost advantages; (2) Z-score cleaning outperforms 3σ method, and K-means clustering with balanced weight distribution proves most robust for typical day generation; (3) Grid interconnection reduces LCC by approximately 36% and LFP capacity by approximately 60%; (4) Stricter carbon budgets drive system transition from "grid-dependent" to "storage-supported", with LCC rising accordingly; (5) Dynamic aging models increase LCC by 15-20% compared to fixed-lifetime assumptions; (6) PSO finds the global optimum (CNY 4.129 million LCC) while GA exhibits best convergence stability; (7) The LCC-LER Pareto front provides a complete decision-making map for cost-reliability trade-offs.'
    ]

    for text in en_paras:
        para = doc.add_paragraph()
        set_line_spacing(para, 1.2)
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = para.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)

    # Keywords
    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    run = para.add_run('KEY WORDS: ')
    run.font.name = 'Times New Roman'
    run.font.size = Pt(12)
    run.bold = True
    run = para.add_run('AC/DC hybrid microgrid; Energy storage capacity optimization; Bilevel programming; Life cycle cost; Carbon emission constraint; Pareto front')
    run.font.name = 'Times New Roman'
    run.font.size = Pt(12)

    # ===== 主要符号表 =====
    doc.add_page_break()
    add_special_title(doc, '主要符号表')

    symbols = [
        ('LCC', '全寿命周期成本 (Life Cycle Cost)，元'),
        ('LER', '失电率 (Loss of Energy Expectation)，%'),
        ('SOC', '荷电状态 (State of Charge)，kWh'),
        ('C_INV', '初始投资成本，元'),
        ('C_OM', '运维成本（20年），元'),
        ('C_REP', '更换成本（20年），元'),
        ('C_RES', '残值回收，元'),
        ('C_RUN', '运行成本（20年），元'),
        ('C_LER', '可靠性惩罚成本，元'),
        ('E(ess)', '储能ess的额定容量，kWh'),
        ('P(ess)', '储能ess的额定功率，kW'),
        ('P_c(ess,t)', '储能ess在时刻t的充电功率，kW'),
        ('P_d(ess,t)', '储能ess在时刻t的放电功率，kW'),
        ('P_short(t)', '时刻t的失电功率（松弛变量），kW'),
        ('P_curt(t)', '时刻t的弃光功率（松弛变量），kW'),
        ('P_grid,buy(t)', '时刻t的电网购电功率，kW'),
        ('P_grid,sell(t)', '时刻t的电网售电功率，kW'),
        ('P_grid,max', '电网交互通道容量，kW'),
        ('η_c(ess)', '储能ess的充电效率，无量纲'),
        ('η_d(ess)', '储能ess的放电效率，无量纲'),
        ('CR_max, DR_max', '最大充/放电倍率（C-rate），1/h'),
        ('Δt', '时间步长，h（0.25h）'),
        ('T_proj', '项目评价周期，年（20年）'),
        ('n_td', '典型日数量（3个）'),
        ('w_td', '典型日td的权重，∑w=1'),
        ('EF', '碳排放因子，kgCO2/kWh（0.785）'),
        ('CB_max', '碳预算上限，kgCO2/天'),
        ('c_tax', '碳税税率，元/kgCO2（0.05）'),
        ('c_short', '失电惩罚单价，元/kWh（1000）'),
        ('c_curt', '弃光惩罚单价，元/kWh（0.1）'),
        ('c_cycle', '循环磨损惩罚单价，元/kWh（0.01）'),
    ]

    for sym, desc in symbols:
        para = doc.add_paragraph()
        set_line_spacing(para, 1.5)
        run = para.add_run(f'{sym}')
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        run.bold = True
        run = para.add_run(f' — {desc}')
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        run.font.size = Pt(12)

    # Save
    output_path = 'D:/能源互联网综合实验/结项论文/前置部分_封面摘要符号表.docx'
    doc.save(output_path)
    print(f'前置部分已保存至: {output_path}')
    total = sum(len(p.text) for p in doc.paragraphs)
    print(f'段落数: {len(doc.paragraphs)}, 字数: {total}')

if __name__ == '__main__':
    create_frontmatter()
