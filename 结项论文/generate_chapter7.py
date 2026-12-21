"""
生成第7章：结论与展望 + 致谢 + 参考文献 + 附录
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
    """用于致谢、参考文献、附录等特殊标题"""
    para = doc.add_paragraph()
    set_line_spacing(para, 1.2)
    set_paragraph_spacing(para, before=2, after=1)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = para.add_run(text)
    run.font.name = '黑体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    run.font.size = Pt(16)
    return para

def create_chapter7():
    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.18)
        section.right_margin = Cm(3.18)

    # ===== 第7章 =====
    add_heading1(doc, '7 结论与展望')

    add_heading2(doc, '7.1 主要结论')

    add_body(doc,
        '本文以黑龙江省大庆地区交直流混合微电网为研究对象，围绕多类型储能容量优化配置'
        '这一核心问题，建立了涵盖5种储能设备的全寿命周期成本模型和双层优化框架，开展了'
        '5阶段递进式实验和多目标Pareto分析。主要结论如下：'
    )

    add_body(doc,
        '（1）在储能选型方面，LFP锂电池凭借850元/kWh的显著成本优势（约为其他储能的'
        '1/5至1/12），在所有实验场景中均占据储能容量配置的99%以上。钒液流电池和飞轮储能'
        '在部分场景中被少量选用，氢燃料电池因往返效率仅30%和单位成本高昂几乎不被选中。'
        '功率型储能（SC、FW）在本研究15分钟时间分辨率下的优势未能充分体现——其秒级快响应'
        '能力被Δ=0.25h的时间步长所平滑。能量/功率解耦的配置优化方式有效地允许了优化器'
        '在"便宜的能量"和"便宜的功率"之间独立选择。'
    )

    add_body(doc,
        '（2）在数据预处理方面，Z-score清洗策略优于3σ方法，因为它保留了真实的极端天气日'
        '而非将统计异常误判为数据错误。K-means聚类以其均衡的权重分布（28%/39%/33%）成为'
        '最稳健的典型日生成方法；层次聚类的权重倾斜（最高70%）导致低权重日LER超标；'
        'DBSCAN虽能识别极端天气，但极低的权重分配（0.8%×3）使优化器忽视了这些高风险场景'
        '——这一"DBSCAN悖论"提醒我们：聚类质量的统计评价不能替代对下游决策合理性的考量。'
    )

    add_body(doc,
        '（3）电网交互从根本上改变了微电网的配置逻辑：引入电网后LCC降低约36%、LFP容量'
        '减少约60%，储能的角色从"唯一备用电源"转变为"削峰填谷的经济性工具"。碳排放约束'
        '的引入又将系统从"纯经济最优"推向"低碳经济最优"——碳预算越严格，储能容量越大、'
        '电网购电越少、LCC越高，体现了碳减排的经济代价。'
    )

    add_body(doc,
        '（4）电池老化模型对成本评估具有不可忽视的影响。动态寿命模型（基于循环次数）'
        '相比固定寿命模型使LCC上升15-20%，暴露了简化假设下成本低估的系统性偏差。动态寿命'
        '下优化器倾向于配置更大容量以分散各设备的循环压力、延长更换周期，体现了"使用强度-'
        '寿命-投资"之间的内生权衡。'
    )

    add_body(doc,
        '（5）在11维容量优化空间中，PSO的全局搜索能力优于GA和DE，找到了全局最优解'
        '（412.91万元），但GA的收敛稳定性最好（不同聚类方法间标准差最小）。DE在本问题中'
        '表现不佳，平均LCC比最优解高约30-35%。多算法交叉验证是提高启发式优化结果可信度的'
        '有效策略。'
    )

    add_body(doc,
        '（6）LCC-LER双目标Pareto前沿呈现典型的凸形递减特征：LER从1.0%降至0.5%的边际'
        '可靠性成本约80万元/百分点，从0.5%降至接近0%的边际成本超过300万元/百分点。Pareto'
        '前沿为不同可靠性要求下的成本权衡提供了完整的决策图谱。碳税-碳预算联合灵敏度'
        '分析表明，碳预算（数量型工具）相比碳税（价格型工具）对系统配置的影响更为直接确定。'
    )

    add_heading2(doc, '7.2 研究局限')

    add_body(doc,
        '本研究在以下方面存在局限性，有待后续研究进一步完善：'
    )

    add_body(doc,
        '（1）模型简化方面：交直流混合架构在数学模型中未体现双母线拓扑和DC/AC变换器'
        '损耗——所有储能和负载被等效接入同一虚拟母线。在实际系统中，直流侧和交流侧之间的'
        '功率交换需经过变换器，产生额外损耗并受变换器容量约束。负载数据为合成生成而非实测，'
        '光伏-负载的时序相关性未经严格校验。'
    )

    add_body(doc,
        '（2）经济假设方面：LCC模型采用确定性参数（单位投资成本、运维费、碳税等），'
        '未考虑参数不确定性（如储能成本下降趋势、碳价波动）对优化结果的敏感性。20年项目'
        '周期内未考虑贴现率，不同年份的等额现金流被视为等价。'
    )

    add_body(doc,
        '（3）方法层面：典型日方法假设各典型日的运行相互独立，忽略了日间储能状态的'
        '连续过渡（即某日结束时SOC可能偏离初始值）。内层LP的失电惩罚定价（1000元/kWh）'
        '虽驱动LP合理行为，但其与真实失电经济损失之间的映射关系缺乏实证校准。'
    )

    add_body(doc,
        '（4）计算瓶颈：外层GA的种群规模和代数受限于计算时间（典型运行约15-25分钟），'
        '可能未充分探索11维空间。动态寿命模型的引入增加了目标函数的非光滑性，可能加剧'
        '了局部最优问题。'
    )

    add_heading2(doc, '7.3 未来工作方向')

    add_body(doc,
        '基于本研究的成果和局限，未来可从以下方向深入开展工作：'
    )

    add_body(doc,
        '（1）精细化系统建模：引入DC/AC变换器容量变量和效率损耗，建立双母线功率平衡方程，'
        '真实反映交直流混合拓扑的物理约束。使用实测负载数据替代合成负载，提高场景真实性。'
        '考虑光伏和负载的时序相关性（如阴雨天光伏低出力时负载可能也偏低），避免过度保守'
        '的储能配置。'
    )

    add_body(doc,
        '（2）不确定性与鲁棒优化：引入储能成本下降预测（特别是LFP电池的学习曲线效应）'
        '和碳价不确定性，采用随机规划或鲁棒优化方法，使配置方案对未来情景具有适应性。'
        '纳入贴现率以更准确地反映长期投资的资金时间价值。'
    )

    add_body(doc,
        '（3）更高时间分辨率：将时间步长从15分钟细化至1分钟或更短，以捕捉功率型储能'
        '（SC、FW）在秒级功率支撑和频率调节中的真实价值，评估混合储能（LFP+SC或LFP+FW）'
        '在多时间尺度协同中的实际效益。'
    )

    add_body(doc,
        '（4）多能互补扩展：将优化框架从"光伏+储能"扩展至"风-光-储-氢"多能互补系统，'
        '利用风光互补性和氢能的跨季节储能能力，进一步降低系统对电网的依赖和碳排放水平。'
    )

    # ===== 致谢 =====
    add_special_title(doc, '致  谢')

    add_body(doc,
        '本论文的研究工作是在指导教师的悉心指导下完成的。从选题方向的确定到研究方案的'
        '设计，从模型构建到数据分析，再到论文的撰写与修改，导师在各环节给予了耐心指导和'
        '宝贵建议，使本研究得以顺利推进并最终成文。在此谨向导师致以诚挚的谢意。'
    )

    add_body(doc,
        '感谢课题组同学在研究过程中提供的帮助和建议，特别是在算法调试和计算资源方面'
        '给予的支持。感谢实验室提供的计算平台和数据存储资源，为大规模优化计算提供了必要'
        '的硬件条件。'
    )

    add_body(doc,
        '最后，感谢我的家人在学业期间给予的理解与支持，你们的鼓励是我完成学业的重要'
        '动力来源。'
    )

    # ===== 参考文献 =====
    add_special_title(doc, '参考文献')

    refs = [
        '[1] Yang Y, Li H, Aichhorn A, et al. Sizing strategy of distributed battery storage system with high penetration of photovoltaic for voltage regulation and peak load shaving[J]. IEEE Transactions on Smart Grid, 2014, 5(2): 982-991.',
        '[2] 王成山, 武震, 李鹏. 含储能系统的独立微电网优化配置方法[J]. 电力系统自动化, 2012, 36(9): 1-6.',
        '[3] Barton J P, Infield D G. Energy storage and its use with intermittent renewable energy[J]. IEEE Transactions on Energy Conversion, 2004, 19(2): 441-448.',
        '[4] 刘吉臻, 王玮, 胡阳, 等. 含多类型储能的微电网容量优化配置[J]. 中国电机工程学报, 2015, 35(18): 4623-4632.',
        '[5] 李建林, 马会萌, 惠东. 储能技术融合分布式可再生能源的应用现状与发展趋势[J]. 电工技术学报, 2016, 31(14): 1-10.',
        '[6] Kharel S, Shabani B. Hydrogen as a long-term large-scale energy storage solution to support renewables[J]. Energies, 2018, 11(10): 2825.',
        '[7] 张钰, 肖立业, 林良真. 氢储能技术在电力系统中的应用综述[J]. 电网技术, 2020, 44(6): 2073-2085.',
        '[8] Gabrielli P, Gazzani M, Martelli E, et al. Optimal design of multi-energy systems with seasonal storage[J]. Applied Energy, 2018, 219: 408-424.',
        '[9] Guo L, Liu W, Cai J, et al. A two-stage optimal planning and design method for combined cooling, heat and power microgrid system[J]. Energy Conversion and Management, 2013, 74: 433-445.',
        '[10] 张宁, 胡兆光, 周渝慧, 等. 考虑需求侧管理的主动配电网储能优化配置[J]. 电力系统自动化, 2015, 39(14): 102-109.',
        '[11] 李庚银, 赵冬梅, 刘文颖. 基于双层规划的微电网储能容量与需求响应联合优化[J]. 电工技术学报, 2017, 32(11): 128-137.',
        '[12] Deb K, Pratap A, Agarwal S, et al. A fast and elitist multiobjective genetic algorithm: NSGA-II[J]. IEEE Transactions on Evolutionary Computation, 2002, 6(2): 182-197.',
        '[13] Ishibuchi H, Tsukamoto N, Nojima Y. A study on the effect of a non-dominated solution set on the performance of EMO algorithms[C]//IEEE Congress on Evolutionary Computation. Hong Kong: IEEE, 2008: 2581-2588.',
        '[14] Zhang X, Chen H, Xu Y, et al. Distributed generation with energy storage systems: A case study of carbon trading mechanism[J]. Applied Energy, 2017, 204: 1255-1266.',
        '[15] Chen S, Liu P, Li Z. Low carbon transition pathway of power sector with high penetration of renewable energy[J]. Renewable and Sustainable Energy Reviews, 2020, 130: 109944.',
        '[16] 国家发展和改革委员会. 中国区域电网基准线排放因子[R]. 北京: 国家发改委, 2019.',
        '[17] 国家标准化管理委员会. GB/T 7714-2015 信息与文献 参考文献著录规则[S]. 北京: 中国标准出版社, 2015.',
    ]

    for ref in refs:
        para = doc.add_paragraph()
        set_line_spacing(para, 1.2)
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = para.add_run(ref)
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        run.font.size = Pt(10.5)  # 五号
        # Set English font to Times New Roman
        run.font.name = 'Times New Roman'

    # ===== 附录A =====
    add_special_title(doc, '附录A  核心求解器代码清单')

    add_body(doc,
        '本附录列出双层优化框架的核心Python代码结构。完整代码约5000行，分布在15个'
        '源文件中，可在GitHub仓库（https://kkgithub.com/...）获取。'
    )

    add_body(doc,
        '附录A.1 内层LP模型构建（optimization_model.py / bilevel_solver_v3.py）'
    )
    add_body(doc,
        '核心函数solve_inner_model(td_index, e_cap_values, p_cap_values, '
        'p_grid_max, P_PV_typical, P_LOAD_typical)构建并求解一个典型日的线性规划模型，'
        '返回日运行成本、LER、SOC轨迹等调度结果。LP模型使用Pyomo或scipy.linprog(HiGHS)'
        '求解器，包含约1824个变量和3648条约束。'
    )

    add_body(doc,
        '附录A.2 外层GA求解器（bilevel_solver_v3_aging.py）'
    )
    add_body(doc,
        '外层GA实现包括：evaluate_individual()函数对每个候选个体（容量向量）调用内层LP '
        '3次（每个典型日1次），加权计算LCC并施加LER惩罚后返回适应度值；包含锦标赛选择、'
        '混合交叉、高斯变异和精英保留四种遗传操作；每代保存最优基因至JSON文件用于后续分析。'
    )

    add_body(doc,
        '附录A.3 PSO/DE实现（solvers_pso_de.py）'
    )
    add_body(doc,
        'PSO实现包括惯性权重线性衰减（0.9→0.4）、个体记忆和群体学习三项速度更新；'
        'DE实现包括rand/1变异策略和二项交叉。两种算法共用与GA相同的适应度评估接口。'
    )

    # ===== 附录B =====
    add_special_title(doc, '附录B  关键参数汇总表')

    add_body(doc,
        '表B-1 储能设备技术经济参数汇总（此处插入完整参数表，包含C_inv^E, C_inv^P, '
        'C_om^daily, C_rep^ratio, C_res^ratio, L_cal, η_c, η_d, SOC_min, SOC_max, '
        'CR_max, DR_max等全部参数的五种储能完整取值。详见第2章表2-1。）'
    )

    add_body(doc,
        '表B-2 电力市场与碳政策参数汇总：购电价（谷0.35/平0.70/峰1.20/尖峰1.50 '
        '元/kWh），售电价0.30元/kWh，碳排放因子0.785 kgCO2/kWh，碳税0.05元/kgCO2，'
        '碳预算四档（∞/800/500/300 kgCO2/天）。'
    )

    add_body(doc,
        '表B-3 LP惩罚参数汇总：c_short=1000元/kWh，c_curt=0.1元/kWh，c_cycle=0.01'
        '元/kWh。LER惩罚P_base=1×10^6元，P_slope=5×10^6元/LER，阈值ε=1%。'
    )

    add_body(doc,
        '表B-4 外层算法参数汇总：种群30，代数25-30，GA交叉率0.7/变异率0.3/精英保留2/'
        '锦标赛k=3；PSO惯性权重0.9→0.4/c1=c2=2；DE缩放因子F=0.8/交叉概率CR=0.9。'
    )

    # Save
    output_path = 'D:/能源互联网综合实验/结项论文/第7章_结论与展望.docx'
    doc.save(output_path)
    print(f'第7章+致谢+参考文献+附录已保存至: {output_path}')
    total = sum(len(p.text) for p in doc.paragraphs)
    print(f'段落数: {len(doc.paragraphs)}, 字数: {total}')

if __name__ == '__main__':
    create_chapter7()
