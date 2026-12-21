"""
生成第4章：双层优化框架设计
"""
import sys
sys.path.insert(0, 'D:/能源互联网综合实验/结项论文')
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from omml_builder import insert_equation

# === Helper Functions ===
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

def create_chapter4():
    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.18)
        section.right_margin = Cm(3.18)

    add_heading1(doc, '4 双层优化框架设计')

    # === 4.1 ===
    add_heading2(doc, '4.1 双层架构设计原理')

    add_body(doc,
        '储能容量优化配置问题包含两个具有天然层次关系的子问题：容量规划问题（决定每种储能'
        '安装多少容量和功率）和运行调度问题（在给定容量下，决定每个时刻各储能的充放电功率'
        '和电网的购售电功率）。这两个子问题通过容量变量相互耦合——容量决定了运行的可行'
        '空间，运行结果反过来影响容量决策的经济性评估。'
    )

    add_body(doc,
        '将两个子问题合并为单层问题面临以下困难：首先，目标函数关于容量变量的关系是非凸、'
        '非线性的（LCC由多层计算构成，LER约束不光滑），传统数学规划方法难以直接处理；'
        '其次，如果引入整数变量（如充放电互斥约束），问题将变为大规模混合整数非线性规划'
        '（MINLP），在10维容量空间+数千维调度空间上几乎不可能精确求解。'
    )

    add_body(doc,
        '双层优化的核心设计思想是：外层在容量空间中进行全局搜索（启发式算法），内层在给定'
        '容量下精确求解最优运行调度（线性规划），两层之间通过LCC和LER传递信息。这种'
        '"上层启发式搜索+下层精确优化"的架构充分利用了两类算法的各自优势：启发式算法'
        '能处理非凸、非光滑的外层问题，线性规划能以多项式时间精确求解内层调度问题。'
    )

    add_body(doc,
        '在双层框架中，外层决策向量包含11个变量：5个储能的容量E(ess)、5个储能的额定功率'
        'P(ess)和1个电网通道容量P_grid,max。内层对每个典型日独立求解LP，得到该典型日'
        '的最优调度方案和日运行成本。外层根据内层返回的运行成本加权求和，计算全寿命周期'
        '成本LCC并施加LER惩罚，经惩罚后的LCC作为外层算法的适应度值，驱动进化搜索。'
    )

    # === 4.2 ===
    add_heading2(doc, '4.2 外层启发式算法')

    add_body(doc,
        '外层采用三种启发式算法进行交叉验证：遗传算法（GA）、粒子群优化（PSO）和差分'
        '进化（DE）。三种算法共用相同的编码方案、适应度评估函数和搜索边界，仅在种群更新'
        '机制上有所不同。'
    )

    add_heading3(doc, '4.2.1 编码方案与搜索空间')

    add_body(doc,
        '每个个体编码为一个11维实数向量，对应决策变量：'
    )

    add_equation_para(doc,
        r'\mathbf{x} = [E_{LFP}, E_{VRB}, E_{H2}, E_{SC}, E_{FW}, P_{LFP}, P_{VRB}, P_{H2}, P_{SC}, P_{FW}, P_{grid,\max}]',
        '4-1')

    add_body(doc,
        '各变量的搜索范围根据储能技术特性和应用场景设定。例如，LFP的容量搜索范围为'
        '[0, 6000] kWh，功率范围为[0, 800] kW；SC的容量范围为[0, 500] kWh，功率范围'
        '为[0, 200] kW。搜索范围的设定遵循两个原则：上界足够大以包含最优解，且各储能的'
        '范围比例与其C-rate限值协调，避免过大的不可行搜索空间。'
    )

    add_heading3(doc, '4.2.2 遗传算法（GA）')

    add_body(doc,
        'GA模拟自然选择与基因遗传机制。每代种群经过以下操作生成新一代：'
    )

    add_body(doc,
        '（1）锦标赛选择（Tournament Selection）：随机抽取3个个体参与"锦标赛"，从中'
        '选出适应度最优者进入交配池。重复N次产生规模为N的新种群。锦标赛规模k=3在收敛速度'
        '和种群多样性之间取得了经验性平衡——k过小则选择压力弱、收敛慢，k过大则种群迅速'
        '趋同、易陷入局部最优。'
    )

    add_body(doc,
        '（2）混合交叉（Blend Crossover，α=0.5）：从交配池中随机选取两个父代个体，'
        '子代基因在父代基因的扩展区间内随机生成。α=0.5允许子代基因在父代区间外有限扩展'
        '（扩展幅度为父代间距的50%），既保持了搜索的继承性又增加了探索能力。交叉操作以'
        '概率P_c=0.7执行，未交叉的个体直接进入变异阶段。'
    )

    add_body(doc,
        '（3）高斯变异（Gaussian Mutation）：每个基因以概率P_m=0.3独立地叠加一个均值为'
        '零、标准差为搜索范围10%的高斯噪声。变异率设得较高（标准值通常为1/11≈0.09）'
        '是因为11维搜索空间需要更强的探索扰动来维持种群多样性。'
    )

    add_body(doc,
        '（4）精英保留（Elitism, n=2）：每代保留适应度最优的2个个体直接复制到下一代，'
        '不经过选择、交叉和变异。精英保留机制确保已发现的最优解不会因遗传操作的随机性而'
        '丢失，是启发式优化中的标准做法。'
    )

    add_body(doc,
        'GA参数配置为：种群规模30（约3倍基因维数），进化代数25-30代，交叉率0.7，变异率'
        '0.3，精英保留数2。这些参数在第5章的实验中保持一致，以确保算法对比的公平性。'
    )

    add_heading3(doc, '4.2.3 粒子群优化（PSO）')

    add_body(doc,
        'PSO模拟鸟群协作觅食行为。每个粒子在搜索空间中飞行，其速度受三个因素影响：'
        '惯性项（保持原方向运动的趋势）、个体认知项（向自身历史最优位置移动的趋势）和'
        '社会学习项（向群体全局最优位置移动的趋势）。速度更新公式为：'
    )

    add_equation_para(doc,
        r'v_i^{k+1} = w \cdot v_i^k + c_1 \cdot r_1 \cdot (pbest_i - x_i^k) + c_2 \cdot r_2 \cdot (gbest - x_i^k)',
        '4-2')

    add_body(doc,
        '其中w为惯性权重（从0.9线性衰减至0.4，实现从全局探索到局部开发的平滑过渡），'
        'c_1 = c_2 = 2为加速度常数，r_1和r_2为[0,1]间的随机数。粒子群规模设为30，'
        '迭代25代，与GA保持一致。'
    )

    add_heading3(doc, '4.2.4 差分进化（DE）')

    add_body(doc,
        'DE采用纯数学的差异向量引导搜索，不依赖生物隐喻。其变异操作利用种群中随机选取的'
        '三个不同个体构造变异向量：'
    )

    add_equation_para(doc,
        r'\mathbf{v} = \mathbf{x}_{r1} + F \cdot (\mathbf{x}_{r2} - \mathbf{x}_{r3})',
        '4-3')

    add_body(doc,
        '其中F=0.8为缩放因子。变异向量与当前个体按交叉概率CR=0.9进行二项交叉产生试验'
        '向量，若试验向量的适应度优于当前个体则替换。DE参数设置为种群30、迭代25代，'
        '与其他两种算法可比。'
    )

    # === 4.3 ===
    add_heading2(doc, '4.3 内层线性规划模型')

    add_body(doc,
        '内层LP在外层给定的容量配置下，对每个典型日独立求解最小化日运行成本的最优调度。'
        '以下以含电网交互的完整模型（v3 Phase 1-4）为例说明。'
    )

    add_heading3(doc, '4.3.1 决策变量')

    add_body(doc,
        '内层LP共包含约1824个连续非负决策变量，分为以下各类：'
    )

    add_body(doc,
        '充电功率P_c(ess,t)：5种储能 × 96时间点 = 480个变量（kW）；放电功率'
        'P_d(ess,t)：5种储能 × 96时间点 = 480个变量（kW）；荷电状态SOC(ess,t)：'
        '5种储能 × 96时间点 = 480个变量（kWh）；电网购电功率P_grid,buy(t)：96个变量'
        '（kW）；电网售电功率P_grid,sell(t)：96个变量（kW）；失电松弛变量P_short(t)：'
        '96个变量（kW）；弃光松弛变量P_curt(t)：96个变量（kW）。'
    )

    add_heading3(doc, '4.3.2 约束条件')

    add_body(doc,
        '内层LP包含12类约束，约3648条约束方程。以下是完整约束集合的数学表述：'
    )

    add_body(doc,
        '约束C1-C2（充放电功率上限）：'
    )
    add_equation_para(doc,
        r'P_c(ess,t) \leq P(ess) \quad \forall ess,t',
        '4-4')
    add_equation_para(doc,
        r'P_d(ess,t) \leq P(ess) \quad \forall ess,t',
        '4-5')

    add_body(doc,
        '约束C3-C4（C-rate物理约束，防止小容量大功率的不合理配置）：'
    )
    add_equation_para(doc,
        r'P_c(ess,t) \leq E(ess) \cdot CR_{\max}(ess) \quad \forall ess,t',
        '4-6')
    add_equation_para(doc,
        r'P_d(ess,t) \leq E(ess) \cdot DR_{\max}(ess) \quad \forall ess,t',
        '4-7')

    add_body(doc,
        '约束C5（SOC状态更新，储能系统跨时刻耦合的核心约束）：'
    )
    add_equation_para(doc,
        r'\text{SOC}(ess,t) = \text{SOC}(ess,t-1) + \eta_c(ess) \cdot P_c(ess,t) \cdot \Delta t - \frac{P_d(ess,t)}{\eta_d(ess)} \cdot \Delta t',
        '4-8')

    add_body(doc, '约束C6-C7（SOC上下限边界）：')
    add_equation_para(doc,
        r'\text{SOC}(ess,t) \geq E(ess) \cdot \text{SOC}_{\min}(ess)',
        '4-9')
    add_equation_para(doc,
        r'\text{SOC}(ess,t) \leq E(ess) \cdot \text{SOC}_{\max}(ess)',
        '4-10')

    add_body(doc,
        '约束C8（功率平衡，每个时刻必须满足的能量守恒方程）：'
    )
    add_equation_para(doc,
        r'P_{pv}(t) + \sum_{ess}[P_d(ess,t) - P_c(ess,t)] + P_{grid,buy}(t) - P_{grid,sell}(t) + P_{short}(t) = P_{load}(t) + P_{curt}(t)',
        '4-11')

    add_body(doc,
        '约束C9-C10（电网购售电功率上限，两者共享同一电网通道容量）：'
    )
    add_equation_para(doc,
        r'P_{grid,buy}(t) \leq P_{grid,\max}, \quad P_{grid,sell}(t) \leq P_{grid,\max} \quad \forall t',
        '4-12')

    add_body(doc,
        '约束C11（碳预算约束，仅在有碳预算限制的场景中激活）：'
    )
    add_equation_para(doc,
        r'EF \cdot \sum_t P_{grid,buy}(t) \cdot \Delta t \leq CB_{\max}',
        '4-13')

    add_body(doc,
        '约束C12（变量非负约束）：所有决策变量 ≥ 0。'
    )

    add_heading3(doc, '4.3.3 目标函数')

    add_body(doc,
        '内层LP的目标是最小化典型日的综合运行成本，由五项成本构成：'
    )

    add_equation_para(doc,
        r'\min \sum_{t=0}^{95} \Big[ c_{short} \cdot P_{short}(t) + c_{curt} \cdot P_{curt}(t) + c_{buy}(t) \cdot P_{grid,buy}(t) - c_{sell} \cdot P_{grid,sell}(t) + \sum_{ess} c_{cycle} \cdot (P_c + P_d) \Big] \cdot \Delta t',
        '4-14')

    add_body(doc,
        '其中各项成本参数为：c_short = 1000元/kWh（失电惩罚，远高于任何供电方式的成本，'
        '确保LP仅在穷尽所有供电手段后才"允许"失电）；c_curt = 0.1元/kWh（弃光惩罚，'
        '轻微倾向消纳但不强制）；c_buy(t)取TOU五档分时电价；c_sell = 0.30元/kWh'
        '（固定售电价）；c_cycle = 0.01元/kWh（循环磨损惩罚，抑制无意义的反复充放电）。'
    )

    add_heading3(doc, '4.3.4 MILP→LP松弛')

    add_body(doc,
        '原始的充放电互斥约束需要引入0-1变量（同一时刻不能既充电又放电），使问题成为'
        '混合整数线性规划（MILP），求解时间约为纯LP的5-10倍。本研究采用以下松弛策略：'
        '将0-1变量放松为[0,1]连续变量，利用能量损耗的物理事实——同时充放电的效率乘积'
        '小于1（η_c×η_d < 1），净SOC变化为负——使LP自动避免同时充放电行为，因为这会'
        '产生无意义的能量损耗而增加目标函数值。实测表明，松弛后的LP与原MILP结果差异'
        '小于1%，而求解速度提升了10倍以上。'
    )

    # === 4.4 ===
    add_heading2(doc, '4.4 LER惩罚函数参数整定')

    add_body(doc,
        'LER惩罚函数的设计是本双层优化框架的关键工程问题。惩罚力度过小会导致GA选择'
        '"省钱但不可靠"的折中方案（如减少储能配置以降低投资，接受较高的LER）；惩罚力度'
        '过大则会过度压制可行域边界附近的优质解（LER接近1%的经济方案），并可能导致数值'
        '问题。'
    )

    add_body(doc,
        '本研究采用LFP容量扫描法系统标定惩罚参数。具体流程为：固定LFP的容量从1000kWh'
        '扫描至5500kWh（步长500kWh），在每个容量水平下对3个典型日各求解一次内层LP，'
        '然后计算LCC和LER，观察不同惩罚基数下GA的选择行为。'
    )

    add_body(doc,
        '扫描结果显示：LFP从1000kWh增加至3500kWh的过程中，LER从21.48%非线性下降至'
        '0.00%；LFP ≥ 3500kWh后LER恒为0。关键的判断边界出现在LFP = 3000kWh处'
        '（LER=1.82%，LCC=682万元）和LFP = 3500kWh处（LER=0.00%，LCC=542万元）。'
        '惩罚基数需满足的条件为：对任意LER > 1%的方案，惩罚后LCC > 所有可行解的LCC。'
    )

    add_body(doc,
        'P_base取1×10^6元（100万元）可提供约7倍的安全余量：即便存在一个LER = 1.05%、'
        'LCC = 540万元的"近可行解"，其惩罚后LCC = 540+100+5×0.05 = 640.25万元，仍大于'
        '最优可行解（542万元），GA不会选择该方案。经多轮GA运行验证，该惩罚参数组使'
        'GA可靠收敛到LER ≤ 1%且LCC合理的配置方案。'
    )

    # === 4.5 ===
    add_heading2(doc, '4.5 求解加速策略')

    add_body(doc,
        '双层优化的计算瓶颈在于内层LP的频繁求解——GA每代30个个体×30代=900次外层评估，'
        '每次评估需对3个典型日各求解1次LP，总计2700次LP求解。为加速计算，采用了以下策略：'
    )

    add_body(doc,
        '（1）LP模板缓存：内层LP的约束矩阵结构仅依赖典型日的光伏/负载数据和储能参数，'
        '而与外层给定的E/P值无关（E/P仅影响约束右侧的常数值）。因此，可预先构建并缓存'
        '每个典型日的LP稀疏矩阵模板，每次外层评估仅需更新约束右侧值并重新求解，避免了'
        '重复构建LP模型的开销。在典型配置下，最多缓存64个稀疏矩阵模板（内存占用<32MB），'
        '对无碳约束场景尤其有效。'
    )

    add_body(doc,
        '（2）断点续传机制：长时间运行的GA可能在任意代数因系统原因中断（如内存不足、'
        'Python进程崩溃等）。断点续传机制在每完成一个场景（一种聚类方法×一个碳预算×一代）'
        '后立即将当前最优个体和种群状态序列化为JSON文件。重启时自动检测已完成的场景并跳过，'
        '从断点继续运行，大大提高了长时间实验的鲁棒性和运行效率。'
    )

    add_body(doc,
        '（3）LP求解器选择：从早期实验使用的Pyomo/GLPK切换到scipy.linprog（HiGHS求解器），'
        '利用HiGHS的C++底层实现对大规模稀疏LP的高效求解，单次LP求解时间从约0.8s降至'
        '约0.15s，整体加速约5倍。'
    )

    # Save
    output_path = 'D:/能源互联网综合实验/结项论文/第4章_双层优化框架.docx'
    doc.save(output_path)
    print(f'第4章已保存至: {output_path}')
    total = sum(len(p.text) for p in doc.paragraphs)
    print(f'段落数: {len(doc.paragraphs)}, 字数: {total}')

if __name__ == '__main__':
    create_chapter4()
