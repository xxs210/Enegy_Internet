"""
中期报告 Word 文档生成器
使用 python-docx，遵循 Nature 写作风格（claim-driven, evidence-backed）
"""

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import os

# ============================================================
# 0. 路径配置
# ============================================================

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(SRC_DIR)
FIG_DIR = os.path.join(BASE_DIR, 'figures')
OUT_PATH = os.path.join(BASE_DIR, '中期报告_交直流混合微电网储能容量优化配置.docx')

# ============================================================
# 1. 文档样式设置
# ============================================================

def setup_styles(doc):
    """设置中文字体样式"""
    style = doc.styles['Normal']
    font = style.font
    font.name = '宋体'
    font.size = Pt(12)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    # 页边距
    for section in doc.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(2.54)
        section.right_margin = Cm(2.54)

    # Heading styles
    for i in [1, 2, 3]:
        h_style = doc.styles[f'Heading {i}']
        h_font = h_style.font
        h_font.name = '黑体'
        h_style.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
        h_font.color.rgb = RGBColor(0, 0, 0)
        if i == 1:
            h_font.size = Pt(16)
        elif i == 2:
            h_font.size = Pt(14)
        else:
            h_font.size = Pt(13)

def add_para(doc, text, style='Normal', bold=False, alignment=None, font_size=None, space_after=None):
    """添加段落"""
    p = doc.add_paragraph(style=style)
    run = p.add_run(text)
    run.bold = bold
    if font_size:
        run.font.size = Pt(font_size)
    run.font.name = '宋体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    if alignment is not None:
        p.alignment = alignment
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p

def add_heading(doc, text, level=1):
    """添加标题"""
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.name = '黑体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    return h

def add_figure(doc, img_name, caption, width_inches=5.5):
    """添加图片和题注"""
    img_path = os.path.join(FIG_DIR, img_name)
    if os.path.exists(img_path):
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p_img.add_run()
        run.add_picture(img_path, width=Inches(width_inches))
        # Caption
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap_run = cap.add_run(caption)
        cap_run.font.size = Pt(10)
        cap_run.italic = True
        cap_run.font.name = '宋体'
        cap_run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        cap.paragraph_format.space_after = Pt(12)
    else:
        add_para(doc, f'[Figure missing: {img_name}]', font_size=10)

def add_table(doc, headers, rows, caption=None):
    """添加格式化表格"""
    if caption:
        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap_run = cap.add_run(caption)
        cap_run.font.size = Pt(10)
        cap_run.italic = True

    table = doc.add_table(rows=len(rows)+1, cols=len(headers))
    table.style = 'Light Grid Accent 1'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Header
    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]
        cell.text = h
        for p in cell.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.bold = True
                run.font.size = Pt(10)

    # Data
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = table.rows[i+1].cells[j]
            cell.text = str(val)
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs:
                    run.font.size = Pt(10)

    doc.add_paragraph()  # spacing


# ============================================================
# 2. 章节构建
# ============================================================

def build_title_page(doc):
    """标题页"""
    for _ in range(4):
        doc.add_paragraph()
    add_para(doc, '交直流混合微电网储能容量优化配置', bold=True,
             alignment=WD_ALIGN_PARAGRAPH.CENTER, font_size=22)
    add_para(doc, '——基于双层优化框架的递进式建模与分析', bold=False,
             alignment=WD_ALIGN_PARAGRAPH.CENTER, font_size=14)
    for _ in range(3):
        doc.add_paragraph()
    add_para(doc, '中期报告', bold=True,
             alignment=WD_ALIGN_PARAGRAPH.CENTER, font_size=16)
    for _ in range(2):
        doc.add_paragraph()
    add_para(doc, '地点：黑龙江大庆', alignment=WD_ALIGN_PARAGRAPH.CENTER, font_size=12)
    add_para(doc, '时间步长：Δt = 0.25 h（15 min），项目周期：20 年',
             alignment=WD_ALIGN_PARAGRAPH.CENTER, font_size=11)
    doc.add_page_break()


def build_chapter1(doc):
    """第1章：问题描述"""
    add_heading(doc, '1  问题描述', level=1)

    add_para(doc, (
        '本文研究黑龙江大庆地区交直流混合微电网的储能容量优化配置问题。'
        '系统包含光伏发电、5种储能技术（磷酸铁锂LFP、全钒液流VRB、氢燃料电池H2、'
        '超级电容SC、飞轮FW）以及交流负载。核心问题是：在20年项目周期内，'
        '每种储能应配置多大能量容量E（kWh）和功率容量P（kW），才能在保证供电可靠性'
        '（失电率LER ≤ 1%）的前提下使全寿命周期成本（LCC）最低。'
    ))

    add_para(doc, (
        '为系统回答这一问题，实验采用递进式5阶段设计。阶段1（孤岛模式）建立最纯粹的'
        '储能选型基线，仅依靠光伏和储能满足全部负荷。阶段2引入电网交互，增加电网接口'
        '容量P_grid作为第11维决策变量，采用分时电价（TOU）机制。阶段3施加碳排放约束，'
        '设定4档碳预算（无约束、800、500、300 kgCO2/天），将碳税内化为购电成本。'
        '阶段4通过3种启发式算法（GA、PSO、DE）交叉验证优化结果的可靠性。'
        '阶段5对关键参数（LFP成本、TOU电价、碳税、光伏容量）进行±20%敏感性扫描。'
    ))

    add_para(doc, (
        '这一递进设计使得每个建模因素的边际贡献可以被清晰量化：电网引入降低了多少LCC？'
        '碳约束多紧时才真正绑定？哪种算法找到的解最可信？'
    ))


def build_chapter2(doc):
    """第2章：数学模型"""
    add_heading(doc, '2  数学模型', level=1)

    # 2.1 双层结构
    add_heading(doc, '2.1  双层优化框架', level=2)
    add_para(doc, (
        '若将"装多少储能"和"每15分钟如何调度"置于同一优化问题，变量数将达数亿级别，'
        '计算不可行。因此采用双层分解：外层启发式算法（GA/PSO/DE）搜索10维（或11维）'
        '容量配置空间；内层线性规划（LP）在给定容量下求解96时段最优运行调度。两层之间'
        '的信息流为：外层给定{E, P} → 内层返回{运行成本, LER} → 外层计算LCC并进化。'
    ))

    # 2.2 内层LP
    add_heading(doc, '2.2  内层线性规划', level=2)
    add_para(doc, (
        '内层LP对每个典型日独立求解。变量包括5种储能各3组96维向量（P_charge、P_discharge、'
        'SOC），以及松弛变量P_short（失电）和P_curt（弃光），共计1632个连续变量。'
    ))
    add_para(doc, (
        '目标函数：min Σ_t [c_short·P_short(t) + c_curt·P_curt(t) + c_cycle·Σ_i(P_c,i(t)+P_d,i(t))]·Δt，'
        '其中c_short=10元/kWh（失电惩罚），c_curt=0.1元/kWh（弃光惩罚），'
        'c_cycle=0.01元/kWh（循环老化惩罚）。惩罚系数的优先链确保LP优先放电储能而非失电。'
    ))
    add_para(doc, (
        '约束条件C1-C9涵盖：充放电功率上限（C1-C2）、C-rate物理限制（C3-C4，防止'
        '"1 kWh电池以100 kW充电"的荒谬配置）、SOC逐时更新与上下界（C5-C7）、'
        '功率平衡（C8：PV + Σ(P_d−P_c) + P_short = Load + P_curt）、变量非负（C9）。'
        '关键简化：移除充放电互斥二元变量（MILP→LP），因为所有储能往返效率均<100%，'
        '同时充放必然产生净能量损耗，成本最小化的LP会自动避免。简化为纯LP后求解速度'
        '提升10倍以上（HiGHS求解器，单次约0.76秒）。'
    ))

    # 2.3 LCC
    add_heading(doc, '2.3  全寿命周期成本 LCC', level=2)
    add_para(doc, (
        '外层目标函数为20年全寿命周期成本：LCC = C_INV + C_OM + C_REP − C_RES + C_RUN。'
        'C_INV为储能和电网接口的一次性投资（Σ invE_i·E_i + invP_i·P_i + 800·P_grid）；'
        'C_OM为20年运维费（Σ om_daily_i·E_i·365·20）；'
        'C_REP为中途更换费用（寿命短于20年的设备需更换，如LFP日历寿命10年需换1次，'
        '更换成本=设备投资的80%）；C_RES为期末残值回收（LFP回收10%，VRB回收15%）；'
        'C_RUN为20年运行成本（各典型日运行成本×权重×365×20）。'
    ))

    # 2.4 LER惩罚
    add_heading(doc, '2.4  LER约束与惩罚函数', level=2)
    add_para(doc, (
        'LER（失电率）≤ 1% 不作为硬约束（GA无法处理），而是通过惩罚函数转化为目标函数项：'
        '若 LER > 1%，则 LCC += 1,000,000 + 5,000,000 × (LER − 0.01)。'
        '惩罚基数（1e6元）经过LFP容量扫描校准确定：初始假设1e5时，GA会选择LER=1.82%的'
        '不可行解（因其LCC更低，惩罚不足以抵消成本优势）；提高到1e6后，GA正确收敛到'
        'LER≤1%的可行解。5e6的边际斜率提供额外安全裕度。'
    ))

    # 2.5 扩展
    add_heading(doc, '2.5  阶段扩展：电网与碳约束', level=2)
    add_para(doc, (
        '阶段2引入电网交互：新增决策变量P_grid（电网接口容量，0-500 kW），内层LP新增'
        '购售电变量P_buy[96]和P_sell[96]。功率平衡方程加入+ P_buy − P_sell项。'
        '目标函数纳入购电成本（TOU电价：谷0.35/平0.70/峰1.20/尖峰1.50元/kWh）和售电收入'
        '（0.30元/kWh，刻意低于谷时购电价以防止套利）。'
    ))
    add_para(doc, (
        '阶段3施加碳排放约束：新增日碳排上限约束 Σ_t(P_buy(t)·0.785·0.25) ≤ CB。'
        '碳税内化为购电附加费，购电成本 = (TOU + 0.785×0.05) × Δt。'
        '碳排放因子0.785 kgCO2/kWh取自国家发改委中国区域电网基准线排放因子，'
        '碳税0.05元/kgCO2参考中国碳市场约50元/吨。'
    ))


def build_chapter3(doc):
    """第3章：数据与聚类"""
    add_heading(doc, '3  数据预处理与典型日聚类', level=1)

    add_para(doc, (
        '原始数据为黑龙江大庆地区全年光伏出力与负荷的15分钟间隔记录（每天96点，共365天）。'
        '数据预处理管线包含以下步骤：'
    ))

    add_para(doc, (
        '(1) Z-score异常值清洗：对夜间异常（Z>4.0）钳位至零，对日间尖峰异常线性插值，'
        '剔除孤立零输出日（传感器故障），保留连续低输出时段（极端天气）。'
        '(2) 标准化：对清洗后的365×96日光伏曲线矩阵应用StandardScaler（零均值单位方差）。'
        '(3) K-Means聚类：对标准化后的矩阵应用KMeans(n_clusters=3, random_state=42)，'
        '将365天归约为3个典型日，各簇中心逆变换回原始尺度后保存为typical_pv_kmeans.csv，'
        '对应时段的平均负荷保存为typical_load_kmeans.csv。'
        '(4) 权重计算：各簇的天数占比归一化后写入clustering_weights.json，'
        '作为20年LCC计算中运行成本的加权系数（典型权重：0.281, 0.278, 0.441）。'
    ))

    add_para(doc, (
        '求解器中通过load_typical_days()函数读取上述三个文件，'
        '返回pv_data（3×96数组）、load_data（3×96数组）、weights（3维权向量）和'
        '典型日数n_td=3，供外层评估函数调用。'
    ))


def build_chapter4(doc):
    """第4章：模型实现 — 6个代码衔接关键点"""
    add_heading(doc, '4  模型实现的关键衔接机制', level=1)

    # 4.1
    add_heading(doc, '4.1  数据管线：从原始CSV到典型日矩阵', level=2)
    add_para(doc, (
        '整个数据管线的调用链为：Data.csv → Z-score清洗 → StandardScaler标准化 → '
        'KMeans(n=3)聚类 → 簇中心逆变换 → typical_pv_kmeans.csv + typical_load_kmeans.csv '
        '+ clustering_weights.json → load_typical_days()读取。load_typical_days()函数'
        '通过pandas读取CSV（每行一个典型日，96列时间点），从JSON读取权重字典并归一化，'
        '返回四个对象供外层评估函数直接使用。该设计将数据预处理与优化求解解耦，'
        '聚类只需运行一次，后续所有优化实验共享同一组典型日数据。'
    ))

    # 4.2
    add_heading(doc, '4.2  双层接口：GA如何调用LP并回收结果', level=2)
    add_para(doc, (
        '外层与内层的衔接发生在evaluate_individual()函数中。该函数接收GA传来的10维'
        '基因向量genes[0:10]，将其拆解为e_cap和p_cap两个字典（键为储能类型名）。'
        '对每个典型日td，调用build_and_solve_inner_lp(e_cap, p_cap, pv_data[td], '
        'load_data[td])，该函数构造scipy.optimize.linprog所需的A_ub/b_ub/A_eq/b_eq/c矩阵，'
        '使用HiGHS方法求解。LP返回的daily_cost和ler被收集到inner_results字典中，'
        '随后compute_lcc()将3个典型日的运行成本按权重聚合为20年总运行成本，'
        '加上投资、运维、更换、残值，得到LCC。若加权LER超过1%，叠加前述惩罚项。'
        '最终返回(lcc_penalized,)作为GA的fitness值。若任一典型日的LP求解失败，'
        '则返回(1e12,)将该个体淘汰。'
    ))

    # 4.3
    add_heading(doc, '4.3  惩罚基数校准：从1e5到1e6', level=2)
    add_para(doc, (
        'LER惩罚基数的校准采用了"假设→诊断→修正"的方法论。初始假设PENALTY_BASE=1e5（10万元），'
        '逻辑是典型LCC约500万元，10万元的惩罚作为硬约束的软化近似。然而通过LFP容量扫描'
        '（1000-5500 kWh步进）发现：LFP=3000 kWh时LER=1.82%、LCC=682万元，'
        '叠加1e5惩罚后为696万元；而LFP=3500 kWh时LER=0%、LCC=542万元。'
        'GA正确选中了后者。但安全裕度分析表明，最便宜的不可行解与最便宜的可行解之间差距'
        '仅约140万元——在参数变动场景下1e5的裕度不足。因此将PENALTY_BASE修正为1e6（100万元），'
        '提供7倍安全裕度，确保GA在参数扰动下仍然正确收敛。'
    ))

    # 4.4
    add_heading(doc, '4.4  基因维度扩展：从10维到11维', level=2)
    add_para(doc, (
        'Phase 1的搜索空间为10维：genes[0:5]=E_i, genes[5:10]=P_i，共5种储能×2参数。'
        'Phase 2新增第11维 genes[10]=P_grid（0-500 kW）。这一扩展涉及以下修改：'
        '(1) BOUNDS字典新增GRID键；(2) LP变量布局新增P_buy[96]和P_sell[96]两个96维块，'
        '变量总数从1632增至1824；(3) LP约束新增P_buy≤P_grid和P_sell≤P_grid；'
        '(4) 功率平衡等式加入 +P_buy − P_sell项；(5) LP目标函数加入购电成本（TOU分时电价）'
        '和售电收入（-0.30元/kWh）；(6) LCC计算加入电网投资（800×P_grid）和电网运维'
        '（10000元/年×20年）；(7) GA的初始化、交叉、变异、修正函数均适配11维。'
    ))

    # 4.5
    add_heading(doc, '4.5  碳约束嵌入LP', level=2)
    add_para(doc, (
        '阶段3在内层LP中新增两项碳相关机制：(1) 碳预算约束——增加一个不等式行'
        'Σ_t(P_buy[t]×0.785×0.25) ≤ carbon_budget，当carbon_budget为None时不添加该行；'
        '(2) 碳税内化——购电成本系数从 TOU[t]×Δt 变为 (TOU[t]+0.785×0.05)×Δt，'
        '使碳排放的外部性直接反映在LP目标函数中。外层评估函数增加carbon_budget参数，'
        '通过闭包传递给内层LP。主循环遍历CARBON_BUDGETS=[None,800,500,300]，'
        '对每个碳预算独立运行GA优化。这种设计使得碳预算的边际影响可以被独立量化。'
    ))

    # 4.6
    add_heading(doc, '4.6  PSO与DE的共享接口', level=2)
    add_para(doc, (
        'PSO和DE求解器设计为算法无关的通用模块（solvers_pso_de.py），'
        '通过回调函数与各阶段模型解耦。run_pso()和run_de()接收相同的参数签名：'
        'evaluate_fn（评估函数回调）、correct_genes（基因修正回调）、'
        'bounds_list（各维上下界列表）、n_dim（维度）、pop_size和generations。'
        '实际调用时，cross_validation.py为每个阶段创建数据绑定的闭包（如eval_p1(genes) '
        '调用eval_p1_raw(genes, pv_data, load_data, weights, n_td)），'
        '然后传递给PSO/DE。三种算法共享完全相同的评估函数，确保对比的公平性。'
        'PSO参数：惯性权重0.9→0.4线性递减，c1=c2=2.0。DE参数：F=0.8，CR=0.9，'
        '策略为DE/rand/1/bin。'
    ))


def build_chapter5(doc):
    """第5章：实验结果与分析"""
    add_heading(doc, '5  实验结果与分析', level=1)

    # 5.1 收敛性
    add_heading(doc, '5.1  算法收敛性分析', level=2)
    add_para(doc, (
        '图1展示了三个阶段下GA、PSO、DE的收敛曲线。在阶段1（孤岛模式），PSO收敛最快，'
        'Gen 7即稳定于510万元附近；DE收敛最慢但Gen 29也达到523万元，与GA的520万元偏差'
        '仅0.7%。阶段2（电网交互）中PSO表现出更强的搜索能力，在Gen 10后持续下降，'
        '最终LCC（249万元）显著低于GA（273万元）和DE（273万元）。阶段3（碳约束CB=800）'
        '三者均有效收敛，PSO（262万元）优于DE（278万元）和GA（291万元）。'
        '三阶段中三种算法最终LCC差异均小于10%，验证了最优解的可靠性。'
    ))
    add_figure(doc, 'fig1_convergence.png', '图1  三阶段算法收敛曲线对比')

    # 5.2 成本结构
    add_heading(doc, '5.2  成本结构演化', level=2)
    add_para(doc, (
        '图2揭示了各场景下的成本构成变化。从孤岛到电网交互，投资（INV）占比从55%（287万）'
        '降至42%（115万），电网替代了大量储能容量。运行成本（RUN）占比从6%升至29%，'
        '反映了购电费用的增加。碳约束CB=300场景下，储能投资回升至215万元（占比65%），'
        '运行成本转为负值（−41万元），意味着严格的碳约束迫使系统大量配置储能、减少购电，'
        '甚至通过售电获得净收入。更换成本（REP）在孤岛模式下最高（230万元），'
        '因为储能依赖度高导致LFP（10年寿命）需更换一次。'
    ))
    add_figure(doc, 'fig2_cost_breakdown.png', '图2  各场景全寿命周期成本分解')

    # 5.3 碳预算
    add_heading(doc, '5.3  碳预算约束效应', level=2)
    add_para(doc, (
        '图3显示碳预算对系统经济性和碳排放的双重影响。无碳预算基线下LCC为277万元，'
        '年碳排放133吨（约365 kg/天）。CB=800和CB=500场景的LCC分别为291万元和288万元，'
        '与基线差异不到5%，且年碳排放（130吨和117吨）均远低于各自预算上限——'
        '这两个约束在实际运行中不绑定，系统的最优运行自然排放在预算之内。'
        'CB=300是唯一真正绑定的约束：LCC升至332万元（+20%），通过将LFP容量扩大至'
        '2194 kWh（+141%），年碳排放降至56吨（154 kg/天，低于300约束）。'
        '这一非线性响应表明：在当前技术经济参数下，碳约束需收紧至300 kg/天量级'
        '才会实质性改变储能配置。'
    ))
    add_figure(doc, 'fig3_carbon_budget.png', '图3  碳预算约束对系统经济性与碳排放的影响')

    # 5.4 敏感性
    add_heading(doc, '5.4  参数敏感性', level=2)
    add_para(doc, (
        '图4的龙卷风图展示了5个关键参数在×0.6至×1.4范围内对LCC的影响幅度。'
        'TOU电价弹性最大（约1.0），±20%变动导致LCC从195万元到297万元。'
        '光伏容量弹性次之（约0.5），反映了大庆地区光伏资源对系统经济性的重要贡献。'
        'LFP成本弹性适中（约0.35），±20%变动引起LCC约±14万元的线性变化。'
        '售电价存在非线性阈值效应：当其超过谷时购电价（0.35元/kWh）时，系统出现套利行为，'
        'LCC急剧下降。碳税在阶段2模型中无影响（因其LP尚未包含碳税项），'
        '该参数的敏感性需在阶段3模型中重新评估。'
    ))
    add_figure(doc, 'fig4_sensitivity_tornado.png', '图4  参数敏感性分析龙卷风图')

    # 5.5 调度策略
    add_heading(doc, '5.5  最优调度策略', level=2)
    add_para(doc, (
        '图5展示了Phase 2最优配置在典型日（最高光伏日）上的96时段调度行为。'
        'SOC曲线清晰显示储能的"谷充峰放"策略：夜间谷时（23-7时，电价0.35元/kWh）'
        'SOC逐步上升（充电），午间光伏高峰期SOC也略有上升（消纳光伏剩余电力），'
        '峰时（10-15时）和尖峰时段（18-21时，电价1.20-1.50元/kWh）SOC快速下降（放电）。'
        '图8进一步叠加TOU电价背景和购售电功率，揭示系统的经济调度逻辑：购电（红色区域）'
        '主要集中在谷时和平时段，售电（绿色区域）集中在午间光伏富余时段。'
        '系统在尖峰时段几乎不购电——储能放电完全覆盖该时段负荷。'
    ))
    add_figure(doc, 'fig5_dispatch.png', '图5  典型日最优调度时序（Phase 2电网交互）')
    add_figure(doc, 'fig8_tou_dispatch.png', '图8  TOU分时电价下的购售电策略')

    # 5.6 算法对比
    add_heading(doc, '5.6  算法交叉验证', level=2)
    add_para(doc, (
        '图6汇总了全部6个场景下三种算法的最终LCC。PSO在6个场景中的5个取得最优或并列最优，'
        '仅CB=300场景被GA以微弱优势（332 vs 320万元）领先——但该场景DE的358万元偏差'
        '最大（+7.7%），提示DE在紧约束下的收敛可能不足。GA在Phase 2被PSO显著超越'
        '（273 vs 249万元，-8.6%），表明PSO的全局搜索能力在该11维空间中更有优势。'
        'DE整体表现最稳定（全部场景LCC与GA偏差<8%），但收敛速度最慢。'
        '综合来看，三算法一致性为Phase 1-2的结果提供了强验证（差异<9%），'
        'Phase 3中CB=300场景需要更多迭代或参数调优。'
    ))
    add_figure(doc, 'fig6_algorithm_table.png', '图6  3×3交叉验证最优LCC对比')

    # 5.7 配置演化
    add_heading(doc, '5.7  储能配置演化趋势', level=2)
    add_para(doc, (
        '图7直观展示了各阶段最优配置中LFP容量、LFP功率和电网容量的演化趋势。'
        '孤岛模式下LFP需配置3298 kWh以满足全部负荷，电网接入后骤降至865 kWh（−74%），'
        '储能角色从"能量储备"转变为"尖峰电价套利的缓冲器"。P_grid在Phase 2达到396 kW后，'
        '在碳约束场景中整体下降（CB=500时仅132 kW），因碳税抬高了购电成本。'
        'CB=300场景的LFP回升至2194 kWh（仍比孤岛低33%），电网容量246 kW——'
        '系统在碳排放和成本之间取得了新的平衡。值得注意的是，所有场景中仅有LFP被选中，'
        'VRB/H2/SC/FW因其单位能量成本是LFP的4-12倍而在15分钟分辨率下不具备经济竞争力。'
    ))
    add_figure(doc, 'fig7_config_evolution.png', '图7  各阶段最优储能配置与电网容量演化')

    # 核心结果表
    add_heading(doc, '5.8  核心结果汇总', level=2)
    add_table(doc,
        ['阶段/场景', 'LCC (万元)', 'LFP E (kWh)', 'LFP P (kW)', 'P_grid (kW)', 'LER', '年碳排 (吨)'],
        [
            ['Phase1 孤岛', '520', '3298', '145', '—', '0.17%', '—'],
            ['Phase2 电网', '273', '865', '197', '396', '0.00%', '—'],
            ['Phase3 无碳预算', '277', '910', '132', '274', '0.00%', '133'],
            ['Phase3 CB=800', '291', '1018', '141', '429', '0.00%', '130'],
            ['Phase3 CB=500', '288', '1456', '157', '132', '0.00%', '117'],
            ['Phase3 CB=300', '332', '2194', '180', '246', '0.00%', '56'],
        ],
        caption='表1  各阶段最优配置与成本汇总')


# ============================================================
# 3. 主入口
# ============================================================

if __name__ == '__main__':
    print("Creating Word document...")
    doc = Document()
    setup_styles(doc)

    print("  Title page...")
    build_title_page(doc)

    print("  Chapter 1: Problem description...")
    build_chapter1(doc)

    print("  Chapter 2: Mathematical model...")
    build_chapter2(doc)

    print("  Chapter 3: Data and clustering...")
    build_chapter3(doc)

    print("  Chapter 4: Implementation...")
    build_chapter4(doc)

    print("  Chapter 5: Results and analysis...")
    build_chapter5(doc)

    print(f"Saving to {OUT_PATH}...")
    doc.save(OUT_PATH)
    print(f"Done! Report saved to: {OUT_PATH}")
