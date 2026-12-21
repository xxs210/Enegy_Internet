"""
生成第6章：多目标优化与灵敏度分析
"""
import sys
sys.path.insert(0, 'D:/能源互联网综合实验/结项论文')
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from omml_builder import insert_equation

# === Helpers (same as previous chapters) ===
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
    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if eq_num:
        insert_equation(para, latex_str)
        run = para.add_run(f'    ({eq_num})')
        run.font.size = Pt(12)
    else:
        insert_equation(para, latex_str)
    return para

def create_chapter6():
    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.18)
        section.right_margin = Cm(3.18)

    add_heading1(doc, '6 多目标优化与灵敏度分析')

    # === 6.1 ===
    add_heading2(doc, '6.1 碳税-碳预算联合灵敏度扫描')

    add_body(doc,
        '第5章在固定碳税（0.05元/kgCO2）条件下研究了碳预算的单参数影响。本节进一步开展'
        '碳税与碳预算的联合灵敏度分析，以揭示两个碳政策工具之间的交互效应。扫描网格覆盖'
        '4个碳预算水平（无约束、800、500、300 kgCO2/天）× 3个碳税水平（0.03、0.05、'
        '0.08元/kgCO2），共计12个扫描点。每个扫描点采用PSO算法独立运行30代，种群规模30。'
    )

    add_body(doc,
        '灵敏度扫描的主要发现包括：（1）在宽松碳预算（≥800 kgCO2/天）下，碳税从0.03增至'
        '0.08元/kgCO2对LCC的影响较小（约±5%），因为此时系统主要通过电网购电满足负荷，'
        '碳排放本就不高；（2）在严格碳预算（≤500 kgCO2/天）下，碳税的影响被碳预算硬约束'
        '所覆盖——碳预算的上限直接限制了碳排放，碳税仅对预算内的排放产生边际成本影响，'
        '两者形成"上限约束+边际价格"的互补机制；（3）在碳预算=300 kgCO2/天且碳税=0.08'
        '元/kgCO2的最严格组合下，LCC达到最高点，系统几乎退化为"零碳微电网"——储能容量'
        '配置接近孤岛水平，电网仅作应急备份。'
    )

    add_body(doc,
        '从工程决策角度，碳预算（数量型工具）相比碳税（价格型工具）对系统配置的影响更为'
        '直接和确定。碳税通过价格信号间接影响购电行为，其效果取决于电网购电在总成本中的'
        '占比和替代弹性；碳预算通过硬约束直接设定排放上限，效果明确可预期。在实际政策设计中，'
        '两者联合使用（碳预算设上限+碳税内化持续性外部成本）比单独使用任一工具更为有效。'
    )

    # === 6.2 ===
    add_heading2(doc, '6.2 LCC-LER双目标Pareto前沿分析')

    add_body(doc,
        '第5章的单目标优化以LCC最小为唯一目标，LER仅通过惩罚函数作为约束处理。然而，在'
        '实际工程决策中，决策者往往需要在"成本"和"可靠性"之间做出权衡。本节采用加权和法'
        '构建LCC-LER双目标优化模型，以获取Pareto前沿——即无法在不损害一个目标的情况下'
        '改善另一个目标的非支配解集。'
    )

    add_body(doc,
        '加权和法的核心思想是将两个目标按权重α合并为标量目标：'
    )

    add_equation_para(doc,
        r'\min \quad \alpha \cdot \frac{LCC}{LCC_{\max}} + (1-\alpha) \cdot \frac{\overline{LER}}{LER_{\max}}',
        '6-1')

    add_body(doc,
        '其中LCC_max和LER_max分别为归一化参考值（取各自在可行域内的最大观测值），α ∈ '
        '[0, 1]为权重系数。α=1相当于纯经济最优（忽略可靠性），α=0相当于纯可靠性最优'
        '（忽略成本）。通过扫描21个均匀分布的α值（从0到1，步长0.05），每个α值运行一次30代'
        'PSO优化，获得对应权重下的最优解。'
    )

    add_body(doc,
        '在21个权重方案中，经非支配排序筛选出7个Pareto最优解。Pareto前沿呈现典型的'
        '凸形递减趋势：当LER从约1.0%降至约0.5%时，LCC从约410万元缓慢上升至约450万元'
        '（边际可靠性成本约80万元/LER百分点）；当LER从约0.5%进一步降至接近0%时，LCC急剧'
        '跃升至600万元以上（边际成本超过300万元/LER百分点）。这一非线性特征反映了储能配置'
        '的边际效用递减规律——在已有相当储能的基础上，进一步降低剩余微小失电率需要不成比例'
        '地增加储能容量。'
    )

    add_body(doc,
        'Pareto前沿上的关键决策参考点包括：'
    )

    add_body(doc,
        '（1）经济性优先点（α→1.0）：LCC≈410万元，LER≈1.0%。适合对成本敏感、可接受'
        '1%以内失电率的应用场景（如一般工商业微电网）。'
    )

    add_body(doc,
        '（2）平衡点（α≈0.5）：LCC≈460万元，LER≈0.3%。成本和可靠性兼顾的折中方案。'
    )

    add_body(doc,
        '（3）可靠性优先点（α→0）：LCC≈620万元，LER≈0.05%。适合对供电可靠性要求极高'
        '的场景（如医院、数据中心等关键负荷）。'
    )

    add_body(doc,
        'Pareto前沿分析的核心工程价值在于：它提供了完整的成本-可靠性权衡图谱，使决策者'
        '可以根据具体应用场景的可靠性要求和预算约束，在Pareto前沿上选择最合适的配置方案，'
        '而非被动接受单目标优化的唯一解。'
    )

    # === 6.3 ===
    add_heading2(doc, '6.3 多目标方法对比与讨论')

    add_body(doc,
        '为进一步验证加权和法所得Pareto前沿的完整性和均匀性，本节尝试采用NSGA-II'
        '（Non-dominated Sorting Genetic Algorithm II）直接进行多目标优化。NSGA-II通过'
        '非支配排序和拥挤度距离选择机制，在一次运行中同时进化多个Pareto最优解，理论上'
        '不需要预设权重。'
    )

    add_body(doc,
        '然而，在本研究中NSGA-II的收敛表现不佳。设置种群50、迭代50代后，Pareto前沿的'
        '分布极不均匀：大量个体聚集在"高LCC+低LER"区域，前沿中段的解稀疏，且整体LCC'
        '水平高于加权和法获得的前沿（即NSGA-II的非支配解集被加权和法的解集所支配）。'
        '经分析，NSGA-II收敛困难的主要原因包括：'
    )

    add_body(doc,
        '（1）决策空间维度过高（11维）：NSGA-II的拥挤度距离在高维空间中的区分能力'
        '显著下降，导致选择压力分散，进化效率降低。'
    )

    add_body(doc,
        '（2）适应度评估的随机性：内层LP的求解精度和GA的随机初始种群导致同一配置的LER'
        '评估值存在微小波动，干扰了非支配排序的稳定性。'
    )

    add_body(doc,
        '（3）LER在可行域边缘（~1%）处的非平滑性：惩罚函数引入的阶跃使LER在1%附近存在'
        '适应度断崖，NSGA-II的平滑变异操作难以有效探索这一关键区域。'
    )

    add_body(doc,
        '基于上述经验，本研究推荐在类似工程优化问题中优先使用加权和法获取Pareto前沿：'
        '尽管加权和法需要多次独立运行（每次一个权重值），但每次运行的目标函数明确、收敛'
        '可靠，获得的Pareto解质量更高且分布更可控。NSGA-II更适合目标函数评估成本低'
        '（如解析函数）、决策空间维度较低（≤5维）的问题。'
    )

    add_body(doc,
        '综合第5章和第6章的分析结果，在工程应用中推荐以下配置策略：采用Z-score清洗、'
        'K-means聚类（3典型日）、粒子群优化算法（PSO），根据具体场景的可靠性要求在Pareto'
        '前沿上选取对应的LCC-LER权衡点。对于一般应用场景，推荐LFP储能容量约1300-3500kWh、'
        '电网通道容量约100-280kW的配置范围，全寿命周期成本约340-540万元（视碳政策严格'
        '程度和可靠性要求而定）。'
    )

    # Save
    output_path = 'D:/能源互联网综合实验/结项论文/第6章_多目标优化与灵敏度分析.docx'
    doc.save(output_path)
    print(f'第6章已保存至: {output_path}')
    total = sum(len(p.text) for p in doc.paragraphs)
    print(f'段落数: {len(doc.paragraphs)}, 字数: {total}')

if __name__ == '__main__':
    create_chapter6()
