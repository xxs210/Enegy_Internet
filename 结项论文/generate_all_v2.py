"""
批量重写第4、5、6、7章和前置部分 v2
—— 全部正文符号内嵌公式 + 第5章去Phase + 添加目录页眉
"""
import sys; sys.path.insert(0, 'D:/能源互联网综合实验/结项论文')
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from omml_builder import insert_equation, add_body_with_inline, insert_inline_equation
import os

# ======================= Helpers =======================
def sls(p, s=1.2):
    pPr=p._p.get_or_add_pPr(); e=pPr.find(qn('w:spacing'))
    if e is None: e=OxmlElement('w:spacing'); pPr.append(e)
    e.set(qn('w:line'),str(int(s*240))); e.set(qn('w:lineRule'),'auto')
def sfli(p,c=2):
    pPr=p._p.get_or_add_pPr(); e=pPr.find(qn('w:ind'))
    if e is None: e=OxmlElement('w:ind'); pPr.append(e)
    e.set(qn('w:firstLine'),'480')
def sps(p,b=0,a=0):
    pPr=p._p.get_or_add_pPr(); e=pPr.find(qn('w:spacing'))
    if e is None: e=OxmlElement('w:spacing'); pPr.append(e)
    if b>0: e.set(qn('w:before'),str(int(b*240)))
    if a>0: e.set(qn('w:after'),str(int(a*240)))
def h1(d,t):
    p=d.add_paragraph(); sls(p); sps(p,2,1); p.alignment=WD_ALIGN_PARAGRAPH.LEFT
    r=p.add_run(t); r.font.name='黑体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'黑体'); r.font.size=Pt(16)
def h2(d,t):
    p=d.add_paragraph(); sls(p); sps(p,1,0.5); p.alignment=WD_ALIGN_PARAGRAPH.LEFT
    r=p.add_run(t); r.font.name='黑体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'黑体'); r.font.size=Pt(14)
def h3(d,t):
    p=d.add_paragraph(); sls(p); sps(p,0.5,0); p.alignment=WD_ALIGN_PARAGRAPH.LEFT
    r=p.add_run(t); r.font.name='黑体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'黑体'); r.font.size=Pt(12)
def eqp(d,lt,n=None):
    p=d.add_paragraph(); sls(p); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    insert_equation(p,lt)
    if n: r=p.add_run(f'    ({n})'); r.font.size=Pt(12)
def special_title(d,t):
    p=d.add_paragraph(); sls(p); sps(p,2,1); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run(t); r.font.name='黑体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'黑体'); r.font.size=Pt(16)

def new_doc():
    d=Document()
    for s in d.sections: s.top_margin=Cm(2.54); s.bottom_margin=Cm(2.54); s.left_margin=Cm(3.18); s.right_margin=Cm(3.18)
    return d

M = lambda s: (s, True)

base = 'D:/能源互联网综合实验/结项论文'


# ======================= 第4章 =======================
def gen_ch4():
    doc = new_doc()
    h1(doc, '4 双层优化框架设计')

    h2(doc, '4.1 双层架构设计原理')
    add_body_with_inline(doc, [
        '储能容量优化配置问题包含两个具有天然层次关系的子问题：容量规划（决定每种储能安装多少容量 ', M(r'E(ess)'), ' 和功率 ',
        M(r'P(ess)'), '）和运行调度（在给定容量下决定每个时刻的充放电功率和电网购售电功率）。两个子问题通过容量变量相互耦合——容量决定了运行的可行空间，运行结果反过来影响容量决策的经济性评估。',
    ])
    add_body_with_inline(doc, [
        '将两个子问题合并为单层问题面临困难：目标函数关于容量变量是非凸、非线性的（LCC由多层计算构成，LER约束不光滑），且若引入整数变量将变为大规模混合整数非线性规划，在11维容量空间+数千维调度空间上几乎不可能精确求解。',
    ])
    add_body_with_inline(doc, [
        '双层优化的核心设计思想是：外层在容量空间中进行全局搜索（启发式算法），内层在给定容量下精确求解最优运行调度（线性规划），两层通过LCC和LER传递信息。这种"上层启发式搜索+下层精确优化"的架构充分利用了两类算法的各自优势。',
    ])
    add_body_with_inline(doc, [
        '外层决策向量包含11个变量：5个储能的容量 ', M(r'E(ess)'), '、5个储能的额定功率 ', M(r'P(ess)'), ' 和1个电网通道容量 ',
        M(r'P_{grid,\max}'), '。内层对每个典型日独立求解LP，得到最优调度方案和日运行成本。外层根据内层返回的结果加权计算LCC并施加LER惩罚，惩罚后LCC作为适应度值驱动进化搜索。',
    ])

    h2(doc, '4.2 外层启发式算法')
    add_body_with_inline(doc, [
        '外层采用三种启发式算法进行交叉验证：遗传算法（GA）、粒子群优化（PSO）和差分进化（DE）。三种算法共用相同的编码方案、适应度评估函数和搜索边界，仅在种群更新机制上有所不同。',
    ])

    h3(doc, '4.2.1 编码方案与搜索空间')
    add_body_with_inline(doc, [
        '每个个体编码为一个11维实数向量：',
    ])
    eqp(doc, r'\mathbf{x} = [E_{LFP}, E_{VRB}, E_{H2}, E_{SC}, E_{FW}, P_{LFP}, P_{VRB}, P_{H2}, P_{SC}, P_{FW}, P_{grid,\max}]', '4-1')
    add_body_with_inline(doc, [
        '各变量的搜索范围根据储能技术特性和应用场景设定。搜索范围遵循两个原则：上界足够大以包含最优解，且各储能范围比例与其C-rate限值协调。',
    ])

    h3(doc, '4.2.2 遗传算法（GA）')
    add_body_with_inline(doc, [
        'GA模拟自然选择与基因遗传机制，每代种群经过四个操作生成新一代：（1）锦标赛选择——随机抽取3个个体，选出适应度最优者进入交配池，重复 ', M(r'N'), ' 次；（2）混合交叉（Blend Crossover, ',
        M(r'\alpha = 0.5'), '）——子代基因在父代扩展区间内随机生成，交叉概率 ', M(r'P_c = 0.7'), '；（3）高斯变异——每个基因以概率 ',
        M(r'P_m = 0.3'), ' 独立叠加高斯噪声；（4）精英保留（', M(r'n = 2'), '）——每代保留最优2个个体直接进入下一代。GA参数：种群30，进化25-30代。',
    ])

    h3(doc, '4.2.3 粒子群优化（PSO）')
    add_body_with_inline(doc, [
        'PSO模拟鸟群协作觅食行为。每个粒子的速度受惯性项、个体认知项和社会学习项三个因素影响：',
    ])
    eqp(doc, r'v_i^{k+1} = w \cdot v_i^k + c_1 \cdot r_1 \cdot (pbest_i - x_i^k) + c_2 \cdot r_2 \cdot (gbest - x_i^k)', '4-2')
    add_body_with_inline(doc, [
        '惯性权重 ', M(r'w'), ' 从0.9线性衰减至0.4，加速度常数 ', M(r'c_1 = c_2 = 2'), '，种群30、迭代25代。',
    ])

    h3(doc, '4.2.4 差分进化（DE）')
    add_body_with_inline(doc, [
        'DE利用种群中随机选取的三个不同个体构造变异向量：',
    ])
    eqp(doc, r'\mathbf{v} = \mathbf{x}_{r1} + F \cdot (\mathbf{x}_{r2} - \mathbf{x}_{r3})', '4-3')
    add_body_with_inline(doc, [
        '缩放因子 ', M(r'F = 0.8'), '，交叉概率 ', M(r'CR = 0.9'), '，种群30、迭代25代。',
    ])

    h2(doc, '4.3 内层线性规划模型')
    add_body_with_inline(doc, [
        '内层LP在外层给定的容量配置下，对每个典型日独立求解最小化日运行成本的最优调度。以下以含电网交互的完整模型为例说明。',
    ])

    h3(doc, '4.3.1 决策变量')
    add_body_with_inline(doc, [
        '内层LP共包含约1824个连续非负决策变量：充电功率 ', M(r'P_c(ess,t)'), '（5×96=480个）、放电功率 ',
        M(r'P_d(ess,t)'), '（5×96=480个）、荷电状态 ', M(r'\text{SOC}(ess,t)'), '（5×96=480个）、电网购电功率 ',
        M(r'P_{grid,buy}(t)'), '（96个）、电网售电功率 ', M(r'P_{grid,sell}(t)'), '（96个）、失电松弛变量 ',
        M(r'P_{short}(t)'), '（96个）、弃光松弛变量 ', M(r'P_{curt}(t)'), '（96个）。',
    ])

    h3(doc, '4.3.2 约束条件')
    add_body_with_inline(doc, [
        '内层LP包含12类约束，约3648条约束方程。约束C1-C2为充放电功率上限；约束C3-C4为C-rate物理约束；约束C5为SOC状态更新方程（核心跨时刻耦合约束）；约束C6-C7为SOC边界；约束C8为功率平衡（能量守恒）；约束C9-C10为电网购售电功率上限；约束C11为碳预算约束；约束C12为变量非负约束。完整约束数学表述详见第2章式(2-1)至(2-6)和式(2-16)至(2-20)。',
    ])

    h3(doc, '4.3.3 目标函数')
    add_body_with_inline(doc, [
        '内层LP的目标是最小化典型日的综合运行成本，由五项构成：',
    ])
    eqp(doc, r'\min \sum_{t=0}^{95} \Big[ c_{short} \cdot P_{short}(t) + c_{curt} \cdot P_{curt}(t) + c_{buy}(t) \cdot P_{grid,buy}(t) - c_{sell} \cdot P_{grid,sell}(t) + \sum_{ess} c_{cycle} \cdot (P_c + P_d) \Big] \cdot \Delta t', '4-4')
    add_body_with_inline(doc, [
        '其中各项为：', M(r'c_{short} = 1000\,\text{元/kWh}'), '（失电惩罚，远高于任何供电方式成本，确保LP仅在穷尽手段后才"允许"失电）；',
        M(r'c_{curt} = 0.1\,\text{元/kWh}'), '（弃光惩罚，轻微倾向消纳但不强制）；',
        M(r'c_{buy}(t)'), ' 取TOU五档电价；', M(r'c_{sell} = 0.30\,\text{元/kWh}'), '（固定售电价）；',
        M(r'c_{cycle} = 0.01\,\text{元/kWh}'), '（循环磨损惩罚，抑制无意义的反复充放电）。',
    ])

    h3(doc, '4.3.4 MILP→LP松弛')
    add_body_with_inline(doc, [
        '原始的充放电互斥约束需引入0-1变量使问题变为MILP。本研究利用能量损耗的物理事实进行松弛——同时充放电的效率乘积 ',
        M(r'\eta_c \times \eta_d < 1'), '，净SOC变化为负，LP会自动避免同时充放电。实测表明松弛后LP与原始MILP结果差异<1%，求解速度提升10倍以上。',
    ])

    h2(doc, '4.4 LER惩罚函数参数整定')
    add_body_with_inline(doc, [
        'LER惩罚函数的设计是本框架的关键工程问题。惩罚力度过小会导致GA选择"省钱但不可靠"的折中方案，过大则会压制可行域边界附近的优质解。本研究采用LFP容量扫描法系统标定：固定LFP容量从1000kWh扫描至5500kWh，在每个水平下求解内层LP，观察不同惩罚基数下GA的选择行为。',
    ])
    add_body_with_inline(doc, [
        '扫描结果显示：LFP从1000kWh增至3500kWh过程中，LER从21.48%非线性降至0.00%。关键判断边界在LFP=3000kWh（LER=1.82%，LCC=682万元）和LFP=3500kWh（LER=0.00%，LCC=542万元）。',
        M(r'P_{base}'), ' 取 ', M(r'1 \times 10^6'), ' 元可提供约7倍安全余量：即便存在一个LER=1.05%、LCC=540万元的"近可行解"，其惩罚后LCC=640.25万元仍大于最优可行解（542万元），GA不会选择该方案。',
    ])

    h2(doc, '4.5 求解加速策略')
    add_body_with_inline(doc, [
        '为应对外层GA约2700次内层LP求解的计算压力，采用三项加速策略：（1）LP模板缓存——内层LP约束矩阵结构仅依赖典型日数据，与容量值无关，可预先构建并缓存稀疏矩阵模板（≤64个，<32MB），每次仅更新约束右侧值；（2）断点续传——每完成一个场景立即将最优个体序列化为JSON，重启时自动跳过已完成场景；（3）LP求解器从Pyomo/GLPK切换到scipy.linprog（HiGHS），单次LP求解从约0.8s降至约0.15s，整体加速约5倍。',
    ])

    out = os.path.join(base, '第4章_双层优化框架_v2.docx')
    doc.save(out)
    t = sum(len(p.text) for p in doc.paragraphs)
    print(f'第4章v2: {len(doc.paragraphs)}段, {t}字')


# ======================= 第5章 =======================
def gen_ch5():
    doc = new_doc()
    h1(doc, '5 实验结果与分析')

    h2(doc, '5.1 实验总体设计')
    add_body_with_inline(doc, [
        '本研究采用递进式实验方案，逐层引入新约束以揭示不同因素对优化结果的影响。实验基于Z-score清洗+K-means聚类（3典型日），外层GA参数为种群30、迭代25-30代。四个实验维度为：电网交互影响、碳排放约束影响、电池老化模型影响和优化算法交叉验证。',
    ])

    h2(doc, '5.2 电网交互的影响分析')
    add_body_with_inline(doc, [
        '在孤岛运行模式下（微电网与主网无连接），系统完全依靠光伏和储能满足负载。引入电网交互后，允许系统从主网购电补充缺额并向主网售出多余光伏电力。表5-1对比了孤岛运行和并网运行的关键指标。',
    ])
    add_body_with_inline(doc, ['表5-1 孤岛运行 vs 并网运行关键指标对比（此处插入对比表）'])
    add_body_with_inline(doc, [
        '并网运行对系统配置产生了根本性影响：LCC从526.12万元降至337.71万元，降幅达35.8%。LFP容量从3279kWh骤降至1311kWh，降幅达60.0%。原因在于：孤岛模式下系统必须完全依靠储能应对夜间持续用电，不得不配置大量LFP。引入电网后，夜间负荷可由购电满足，储能角色从"唯一备用电源"转变为"削峰填谷的经济性工具"——仅在电价较高时段放电替代购电，在电价较低时段充电储备。',
    ])

    h2(doc, '5.3 碳排放约束的影响分析')
    add_body_with_inline(doc, [
        '在电网交互基础上引入碳排放约束（碳税+碳预算），研究不同碳预算水平下系统的储能-电网协同配置变化。表5-2给出了四种碳预算水平下的关键指标对比。',
    ])
    add_body_with_inline(doc, ['表5-2 不同碳预算水平下系统配置与成本对比（此处插入碳预算对比表）'])
    add_body_with_inline(doc, [
        '碳预算的引入改变了优化器在"储能投资"和"电网购电"之间的权衡。无碳约束下，优化器倾向于配置较小储能（LFP=1311kWh）和适中电网通道，利用廉价谷时购电满足夜间负荷。当碳预算收紧至800 kgCO2/天时，LCC从338万元跃升至613万元（+81%），LFP容量增至约3200kWh，系统从"买电为主"转变为"储能为主"。碳预算严格至300 kgCO2/天时，LCC升至742万元（+120%），系统几乎完全依赖储能和光伏。',
    ])
    add_body_with_inline(doc, [
        '总趋势清晰：碳预算越严格→储能容量越大、电网购电越少、LCC越高。碳预算实质上设定了"允许从电网获取多少碳密集型电力"的上限，超出部分必须由零碳的储能和本地光伏承担。',
    ])

    h2(doc, '5.4 电池老化模型对比')
    add_body_with_inline(doc, [
        '将电池寿命建模从"固定日历寿命"升级为"基于循环次数的动态寿命"。在固定模型中，LFP每10年更换一次，与使用强度无关。在动态模型中，实际寿命取决于日循环次数：日循环次数=日放电能量/可用容量，循环寿命=标称循环寿命（3000次）/年循环次数，实际寿命=min(循环寿命, 日历寿命)。',
    ])
    add_body_with_inline(doc, [
        '表5-3 固定寿命 vs 动态寿命模型关键指标对比（碳预算=500 kgCO2/天，此处插入对比表）',
    ])
    add_body_with_inline(doc, [
        '实验结果表明：在K-means聚类下，动态寿命使LCC从515万元升至615万元（+19.5%）。增幅主要来源于更换成本上升——在动态模型下频繁使用的LFP需要更频繁更换（每6-8年而非10年），20年周期内更换次数从1次增至2次。为应对更高更换成本，优化器倾向于同时增加储能投资（从271万增至365万）和电网通道容量（从82kW增至265kW），通过"更大容量+更大电网"组合分散放电压力、延长寿命。这一发现对工程实践具有重要启示：固定寿命假设将系统性低估约15-20%的全寿命周期成本。',
    ])

    h2(doc, '5.5 优化算法交叉验证')
    add_body_with_inline(doc, [
        '采用GA、PSO、DE三种算法对同一问题（碳预算=500 kgCO2/天，动态寿命）求解，交叉验证优化结果的可靠性。表5-4汇总了实验结果。',
    ])
    add_body_with_inline(doc, ['表5-4 GA vs PSO vs DE三种算法性能对比（此处插入算法对比表）'])
    add_body_with_inline(doc, [
        '算法性能排名：GA平均LCC最低（504万元）、收敛最稳定（不同聚类方法间标准差最小）；PSO找到全局最优解（Hierarchical下LCC=412.91万元），但聚类间波动较大；DE在所有聚类方法下均未优于GA和PSO，平均LCC最高（596万元）。DE在本问题中表现不佳的原因包括：差异向量在11维空间随机性大、缺乏精英保护机制、参数可能不够适配。',
    ])
    add_body_with_inline(doc, [
        '三种算法交叉验证的核心结论：PSO+Hierarchical（LCC=412.91万元）是已发现的全局最优解，但基于权重极度倾斜的层次聚类，低权重日风险较大。综合可靠性和经济性，K-means+GA配置（LCC=428.03万元）更适合作为工程推荐方案，在LER保障和成本间取得了最佳平衡。',
    ])

    out = os.path.join(base, '第5章_实验结果与分析_v2.docx')
    doc.save(out)
    t = sum(len(p.text) for p in doc.paragraphs)
    print(f'第5章v2: {len(doc.paragraphs)}段, {t}字')


# ======================= 第6章 =======================
def gen_ch6():
    doc = new_doc()
    h1(doc, '6 多目标优化与灵敏度分析')

    h2(doc, '6.1 碳税-碳预算联合灵敏度扫描')
    add_body_with_inline(doc, [
        '在第5章固定碳税（', M(r'c_{tax} = 0.05\,\text{元/kgCO}_2'), '）基础上，本节进一步开展碳税与碳预算的联合灵敏度分析。扫描网格覆盖4个碳预算水平（',
        M(r'CB = \infty, 800, 500, 300\,\text{kgCO}_2\text{/天}'), '）×3个碳税水平（', M(r'c_{tax} = 0.03, 0.05, 0.08\,\text{元/kgCO}_2'), '），共计12个扫描点。每个点采用PSO独立运行30代。',
    ])
    add_body_with_inline(doc, [
        '主要发现：（1）在宽松碳预算（≥800）下，碳税从0.03增至0.08对LCC影响较小（约±5%），因系统主要通过电网购电满足负荷，碳排放本就不高；（2）在严格碳预算（≤500）下，碳税的影响被碳预算硬约束覆盖——碳预算上限直接限制排放，碳税仅对预算内排放产生边际影响；（3）在最严格组合（',
        M(r'CB = 300'), '+', M(r'c_{tax} = 0.08'), '）下，LCC达最高点，系统几乎退化为"零碳微电网"——储能容量接近孤岛水平，电网仅作应急备份。从工程决策角度，碳预算（数量型工具）相比碳税（价格型工具）对系统配置的影响更为直接和确定。',
    ])

    h2(doc, '6.2 LCC-LER双目标Pareto前沿分析')
    add_body_with_inline(doc, [
        '第5章以LCC最小为单目标，LER通过惩罚函数作为约束处理。在实际工程决策中，决策者需要在"成本"和"可靠性"之间权衡。本节采用加权和法构建LCC-LER双目标优化模型，获取Pareto前沿——即无法在不损害一个目标的情况下改善另一个目标的非支配解集。',
    ])
    add_body_with_inline(doc, [
        '加权和法将两个目标按权重 ', M(r'\alpha'), ' 合并为标量目标：',
    ])
    eqp(doc, r'\min \quad \alpha \cdot \frac{LCC}{LCC_{\max}} + (1-\alpha) \cdot \frac{\overline{LER}}{LER_{\max}}', '6-1')
    add_body_with_inline(doc, [
        '其中 ', M(r'LCC_{\max}'), ' 和 ', M(r'LER_{\max}'), ' 为归一化参考值，', M(r'\alpha \in [0, 1]'), ' 为权重系数。扫描21个均匀分布的 ',
        M(r'\alpha'), ' 值（步长0.05），每个值运行一次30代PSO。经非支配排序筛选出7个Pareto最优解。',
    ])
    add_body_with_inline(doc, [
        'Pareto前沿呈现典型凸形递减趋势：LER从约1.0%降至约0.5%时，LCC从约410万元缓慢升至约450万元（边际成本约80万元/LER百分点）；LER从约0.5%进一步降至接近0%时，LCC急剧跃升至600万元以上（边际成本超过300万元/LER百分点）。这一非线性特征反映了储能配置的边际效用递减规律——进一步降低剩余微小失电率需要不成比例地增加储能容量。',
    ])
    add_body_with_inline(doc, [
        'Pareto前沿提供了经济性优先点（', M(r'\alpha \to 1.0'), '：LCC≈410万，LER≈1.0%）、平衡点（', M(r'\alpha \approx 0.5'), '：LCC≈460万，LER≈0.3%）和可靠性优先点（',
        M(r'\alpha \to 0'), '：LCC≈620万，LER≈0.05%）三个关键决策参考点，决策者可根据具体应用场景选择最合适的配置方案。',
    ])

    h2(doc, '6.3 多目标方法对比与讨论')
    add_body_with_inline(doc, [
        '为进一步验证Pareto前沿的完整性，本节尝试采用NSGA-II直接进行多目标优化（种群50、迭代50代）。然而NSGA-II收敛表现不佳：Pareto前沿分布极不均匀，大量个体聚集在"高LCC+低LER"区域，中段解稀疏，且整体LCC水平高于加权和法获得的前沿。经分析，NSGA-II收敛困难的主要原因包括：（1）决策空间11维度过高，拥挤度距离区分能力下降；（2）内层LP求解精度的微小波动干扰非支配排序的稳定性；（3）惩罚函数在LER≈1%处引入适应度断崖，平滑变异难以有效探索该关键区域。',
    ])
    add_body_with_inline(doc, [
        '基于上述经验，本研究推荐在类似工程优化问题中优先使用加权和法获取Pareto前沿：尽管需要多次独立运行，但每次运行目标函数明确、收敛可靠，获得的Pareto解质量更高且分布更可控。NSGA-II更适合目标函数评估成本低、决策空间维度低（≤5维）的问题。',
    ])

    out = os.path.join(base, '第6章_多目标优化_v2.docx')
    doc.save(out)
    t = sum(len(p.text) for p in doc.paragraphs)
    print(f'第6章v2: {len(doc.paragraphs)}段, {t}字')


# ======================= 第7章+致谢+参考文献+附录 =======================
def gen_ch7():
    doc = new_doc()
    h1(doc, '7 结论与展望')

    h2(doc, '7.1 主要结论')
    for text in [
        '本文以黑龙江省大庆地区交直流混合微电网为研究对象，围绕多类型储能容量优化配置这一核心问题，建立了涵盖5种储能设备的全寿命周期成本模型和双层优化框架，开展了递进式实验和多目标Pareto分析。主要结论如下：',
        '（1）在储能选型方面，LFP锂电池以850元/kWh的显著成本优势在所有实验场景中占据储能容量配置的99%以上。钒液流电池和飞轮储能在部分场景中有少量选用，氢燃料电池因往返效率仅30%和成本高昂几乎不被选中。功率型储能（SC、FW）在15分钟时间分辨率下的秒级快响应优势未能充分体现。',
        '（2）在数据预处理方面，Z-score清洗策略优于3σ方法，因它保留真实极端天气日而非将统计异常误判为数据错误。K-means聚类以均衡的权重分布（28%/39%/33%）成为最稳健的典型日生成方法；层次聚类的权重倾斜（最高70%）导致低权重日LER超标；DBSCAN虽能识别极端天气但权重分配不合理——"DBSCAN悖论"提醒我们聚类质量的统计评价不能替代对下游决策合理性的考量。',
        '（3）电网交互从根本上改变了配置逻辑：引入电网后LCC降低约36%、LFP容量减少约60%，储能角色从"备用电源"转变为"经济性工具"。碳排放约束又将系统从"纯经济最优"推向"低碳经济最优"——碳预算越严格，储能容量越大、电网购电越少、LCC越高。',
        '（4）电池老化模型对成本评估影响不可忽视。动态寿命模型（基于循环次数）相比固定寿命模型使LCC上升15-20%，暴露了简化假设下成本低估的系统性偏差。动态寿命下优化器倾向于配置更大容量以分散循环压力，体现"使用强度-寿命-投资"之间的内生权衡。',
        '（5）在11维容量优化空间中，PSO的全局搜索能力最优（找到412.91万元全局最优解），GA收敛稳定性最好，DE表现最差（平均LCC比最优解高30-35%）。多算法交叉验证是提高启发式优化结果可信度的有效策略。',
        '（6）LCC-LER双目标Pareto前沿呈现凸形递减特征：LER从1.0%降至0.5%的边际可靠性成本约80万元/百分点，从0.5%降至接近0%的边际成本超过300万元/百分点。碳预算（数量型工具）相比碳税（价格型工具）对系统配置的影响更为直接确定。',
    ]:
        add_body_with_inline(doc, [text])

    h2(doc, '7.2 研究局限')
    for text in [
        '（1）模型简化方面：交直流混合架构在数学模型中未体现双母线拓扑和DC/AC变换器损耗——所有储能和负载等效接入同一虚拟母线。负载数据为合成生成而非实测，光伏-负载的时序相关性未经严格校验。',
        '（2）经济假设方面：LCC采用确定性参数，未考虑储能成本下降趋势、碳价波动等不确定性对优化结果的敏感性。20年项目周期内未考虑贴现率，不同年份的等额现金流被视为等价。',
        '（3）方法层面：典型日方法假设各典型日运行相互独立，忽略了日间储能状态的连续过渡。内层LP的失电惩罚定价（1000元/kWh）与真实失电经济损失之间的映射关系缺乏实证校准。',
        '（4）计算瓶颈：外层GA的种群规模和代数受限于计算时间，可能未充分探索11维空间。动态寿命模型引入的额外非光滑性可能加剧局部最优问题。',
    ]:
        add_body_with_inline(doc, [text])

    h2(doc, '7.3 未来工作方向')
    for text in [
        '（1）精细化系统建模：引入DC/AC变换器容量变量和效率损耗，建立双母线功率平衡方程，真实反映交直流混合拓扑的物理约束。使用实测负载数据替代合成负载。',
        '（2）不确定性与鲁棒优化：引入储能成本下降预测和碳价不确定性，采用随机规划或鲁棒优化方法，使配置方案对未来情景具有适应性。纳入贴现率反映长期投资的资金时间价值。',
        '（3）更高时间分辨率：将时间步长从15分钟细化至1分钟或更短，捕捉功率型储能（SC、FW）在秒级功率支撑中的真实价值，评估混合储能在多时间尺度协同中的实际效益。',
        '（4）多能互补扩展：将优化框架从"光伏+储能"扩展至"风-光-储-氢"多能互补系统，利用风光互补性和氢能跨季节储能能力，进一步降低碳排放水平。',
    ]:
        add_body_with_inline(doc, [text])

    # 致谢
    special_title(doc, '致  谢')
    for text in [
        '本论文的研究工作是在指导教师的悉心指导下完成的。从选题方向的确定到研究方案的设计，从模型构建到数据分析，再到论文的撰写与修改，导师在各环节给予了耐心指导和宝贵建议。在此谨向导师致以诚挚的谢意。',
        '感谢课题组同学在研究过程中提供的帮助和建议，特别是在算法调试和计算资源方面给予的支持。感谢实验室提供的计算平台和数据存储资源，为大规模优化计算提供了必要的硬件条件。',
        '最后，感谢我的家人在学业期间给予的理解与支持。',
    ]:
        add_body_with_inline(doc, [text])

    # 参考文献
    special_title(doc, '参考文献')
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
        p = doc.add_paragraph(); sls(p, 1.2); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        r = p.add_run(ref); r.font.size = Pt(10.5)

    # 附录
    special_title(doc, '附录A  核心求解器代码清单')
    add_body_with_inline(doc, ['本附录列出双层优化框架的核心Python代码结构。完整代码分布在15个源文件中，约5000行。'])
    add_body_with_inline(doc, ['附录A.1 内层LP模型构建——核心函数 solve_inner_model(td_index, e_cap_values, p_cap_values, p_grid_max, P_PV_typical, P_LOAD_typical) 构建并求解一个典型日的线性规划模型，返回日运行成本、LER、SOC轨迹等。LP模型包含约1824个变量和3648条约束，使用scipy.linprog(HiGHS)求解。'])
    add_body_with_inline(doc, ['附录A.2 外层GA求解器——evaluate_individual()函数对每个候选个体调用内层LP 3次（每典型日1次），加权计算LCC并施加LER惩罚后返回适应度值。包含锦标赛选择、混合交叉、高斯变异和精英保留四种遗传操作。'])
    add_body_with_inline(doc, ['附录A.3 PSO/DE实现——PSO含惯性权重线性衰减（0.9→0.4）、个体记忆和群体学习三项速度更新。DE含rand/1变异策略和二项交叉。两种算法共用与GA相同的适应度评估接口。'])

    special_title(doc, '附录B  关键参数汇总表')
    add_body_with_inline(doc, ['表B-1 储能设备技术经济参数汇总（完整参数见第2章表2-1）。'])
    add_body_with_inline(doc, ['表B-2 电力市场与碳政策参数：购电价（谷0.35/平0.70/峰1.20/尖峰1.50 元/kWh），售电价0.30元/kWh，碳排放因子0.785 kgCO2/kWh，碳税0.05元/kgCO2，碳预算四档（∞/800/500/300 kgCO2/天）。'])
    add_body_with_inline(doc, ['表B-3 LP惩罚参数：c_short=1000元/kWh，c_curt=0.1元/kWh，c_cycle=0.01元/kWh。LER惩罚P_base=1×10^6元，P_slope=5×10^6元/LER，阈值ε=1%。'])
    add_body_with_inline(doc, ['表B-4 外层算法参数：种群30，代数25-30，GA交叉率0.7/变异率0.3/精英保留2/锦标赛k=3，PSO惯性权重0.9→0.4/c1=c2=2，DE缩放因子F=0.8/交叉概率CR=0.9。'])

    out = os.path.join(base, '第7章_结论与展望_v2.docx')
    doc.save(out)
    t = sum(len(p.text) for p in doc.paragraphs)
    print(f'第7章v2: {len(doc.paragraphs)}段, {t}字')


# ======================= 前置部分 =======================
def gen_frontmatter():
    doc = new_doc()

    # 封面
    for _ in range(6): doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('交直流混合微电网储能容量优化配置研究'); r.font.name='黑体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'黑体'); r.font.size=Pt(22); r.bold=True
    doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('课程设计结项论文（本科学位论文）'); r.font.name='宋体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); r.font.size=Pt(16)
    for _ in range(4): doc.add_paragraph()
    for lbl, val in [('学    院','XXXX'),('专    业','XXXX'),('姓    名','XXXX'),('学    号','XXXX'),('指导教师','XXXX')]:
        p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=p.add_run(f'{lbl}：{val}'); r.font.size=Pt(14)
    doc.add_paragraph()
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; r=p.add_run('2026年06月'); r.font.size=Pt(14)

    # 中文摘要
    doc.add_page_break()
    special_title(doc, '摘  要')
    add_body_with_inline(doc, [
        '在"双碳"目标和新型电力系统建设背景下，交直流混合微电网以其高效率和灵活性成为分布式可再生能源消纳的重要技术方案。储能系统是保障微电网供电可靠性的关键，然而不同类型储能的成本、效率和响应特性差异显著，如何协调配置多种储能以最小化全寿命周期成本（', M(r'\text{LCC}'), '）并满足供电可靠性要求，是一个具有挑战性的工程优化问题。',
    ])
    add_body_with_inline(doc, [
        '本文以黑龙江省大庆地区交直流混合微电网为研究对象，建立了涵盖5种储能设备（LFP锂电池、VRB钒液流电池、H2氢燃料电池、SC超级电容、FW飞轮储能）的全寿命周期成本模型和双层优化框架。外层采用GA、PSO、DE三种启发式算法搜索11维容量配置空间；内层采用线性规划在给定容量下求解含约1824个变量和3648条约束的最优运行调度。通过递进式实验——孤岛运行→并网交互→碳排放约束→电池动态老化→算法交叉验证——系统分析了不同因素对优化配置的影响规律。在此基础上，进一步开展了碳税-碳预算联合灵敏度扫描和LCC-LER双目标Pareto前沿分析。',
    ])
    add_body_with_inline(doc, [
        '实验结果表明：（1）LFP锂电池凭借显著成本优势在所有场景中占储能容量的99%以上；（2）Z-score清洗策略优于3σ方法，K-means聚类以均衡权重分布成为最稳健的典型日生成方法；（3）引入电网交互后LCC降低约36%、LFP容量减少约60%；（4）碳排放约束收紧驱动系统从"电网依赖"转向"储能支撑"，LCC随碳预算收紧而上升；（5）动态寿命模型相比固定寿命模型使LCC上升15-20%，揭示了简化假设下成本低估的系统性偏差；（6）PSO找到全局最优解（412.91万元），GA收敛稳定性最优；（7）LCC-LER Pareto前沿为不同可靠性需求下的成本权衡提供了完整决策图谱。',
    ])

    p = doc.add_paragraph(); sls(p, 1.2)
    r = p.add_run('关键词：'); r.font.name='黑体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'黑体'); r.font.size=Pt(12); r.bold=True
    r = p.add_run('交直流混合微电网；储能容量优化；双层规划；全寿命周期成本；碳排放约束；Pareto前沿')
    r.font.name='宋体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); r.font.size=Pt(12)

    # 英文摘要
    doc.add_page_break()
    p = doc.add_paragraph(); sls(p,1.2); sps(p,2,1); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('ABSTRACT'); r.font.name='Times New Roman'; r.font.size=Pt(16); r.bold=True

    en_texts = [
        'Under the dual-carbon targets and the construction of new power systems, AC/DC hybrid microgrids have emerged as an important technical solution for distributed renewable energy integration. Energy storage systems (ESS) are critical for ensuring power supply reliability. However, different storage technologies exhibit significant variations in cost, efficiency, and response characteristics. Coordinating multiple types of storage to minimize the Life Cycle Cost (LCC) while meeting reliability requirements constitutes a challenging engineering optimization problem.',
        'This study focuses on an AC/DC hybrid microgrid in the Daqing area of Heilongjiang Province, China. A comprehensive LCC model and a bilevel optimization framework encompassing five ESS types (LFP battery, VRB flow battery, H2 fuel cell, SC supercapacitor, and FW flywheel) are established. The outer level employs three heuristic algorithms (GA, PSO, DE) to search an 11-dimensional capacity configuration space, while the inner level solves optimal dispatch via Linear Programming (LP) with approximately 1,824 variables and 3,648 constraints. Progressive experiments — from islanded operation to grid interconnection, carbon constraints, battery aging, and algorithm cross-validation — systematically analyze the impact of different factors on optimal configuration. Joint carbon tax-carbon budget sensitivity scanning and LCC-LER bi-objective Pareto front analysis are further conducted.',
        'Experimental results show: (1) LFP batteries dominate over 99% of ESS capacity across all scenarios due to significant cost advantages; (2) Z-score cleaning outperforms the 3σ method, and K-means clustering with balanced weight distribution proves most robust; (3) Grid interconnection reduces LCC by approximately 36% and LFP capacity by approximately 60%; (4) Stricter carbon budgets drive system transition from "grid-dependent" to "storage-supported"; (5) Dynamic aging models increase LCC by 15-20% compared to fixed-lifetime assumptions; (6) PSO finds the global optimum (CNY 4.129 million LCC) while GA exhibits best convergence stability; (7) The LCC-LER Pareto front provides a complete decision-making map for cost-reliability trade-offs.',
    ]
    for text in en_texts:
        p=doc.add_paragraph(); sls(p,1.2); p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
        r=p.add_run(text); r.font.name='Times New Roman'; r.font.size=Pt(12)

    p=doc.add_paragraph(); sls(p,1.2)
    r=p.add_run('KEY WORDS: '); r.font.name='Times New Roman'; r.font.size=Pt(12); r.bold=True
    r=p.add_run('AC/DC hybrid microgrid; Energy storage capacity optimization; Bilevel programming; Life cycle cost; Carbon emission constraint; Pareto front')
    r.font.name='Times New Roman'; r.font.size=Pt(12)

    # 主要符号表
    doc.add_page_break()
    special_title(doc, '主要符号表')
    symbols = [
        (r'\text{LCC}', '全寿命周期成本，元'), (r'\text{LER}', '失电率，%'),
        (r'\text{SOC}', '荷电状态，kWh'), (r'C_{INV}', '初始投资成本，元'),
        (r'C_{OM}', '运维成本（20年），元'), (r'C_{REP}', '更换成本（20年），元'),
        (r'C_{RES}', '残值回收，元'), (r'C_{RUN}', '运行成本（20年），元'),
        (r'C_{LER}', '可靠性惩罚成本，元'), (r'E(ess)', '储能额定容量，kWh'),
        (r'P(ess)', '储能额定功率，kW'), (r'P_c(ess,t)', '充电功率，kW'),
        (r'P_d(ess,t)', '放电功率，kW'), (r'P_{short}(t)', '失电功率（松弛变量），kW'),
        (r'P_{curt}(t)', '弃光功率（松弛变量），kW'), (r'P_{grid,buy}(t)', '电网购电功率，kW'),
        (r'P_{grid,sell}(t)', '电网售电功率，kW'), (r'P_{grid,\max}', '电网交互通道容量，kW'),
        (r'\eta_c(ess)', '充电效率'), (r'\eta_d(ess)', '放电效率'),
        (r'CR_{\max}, DR_{\max}', '最大充/放电倍率，1/h'), (r'\Delta t', '时间步长，h（0.25h）'),
        (r'T_{proj}', '项目评价周期，年（20年）'), (r'n_{td}', '典型日数量（3个）'),
        (r'w_{td}', '典型日权重'), (r'EF', '碳排放因子，kgCO2/kWh（0.785）'),
        (r'CB_{\max}', '碳预算上限，kgCO2/天'), (r'c_{tax}', '碳税税率，元/kgCO2（0.05）'),
        (r'c_{short}', '失电惩罚，元/kWh（1000）'), (r'c_{curt}', '弃光惩罚，元/kWh（0.1）'),
        (r'c_{cycle}', '循环磨损惩罚，元/kWh（0.01）'),
    ]
    for sym, desc in symbols:
        p=doc.add_paragraph(); sls(p,1.5)
        insert_inline_equation(p, sym)
        r=p.add_run(f' — {desc}'); r.font.name='宋体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); r.font.size=Pt(12)

    out = os.path.join(base, '前置部分_封面摘要符号表_v2.docx')
    doc.save(out)
    t = sum(len(p.text) for p in doc.paragraphs)
    print(f'前置部分v2: {len(doc.paragraphs)}段, {t}字')


# ======================= Run All =======================
if __name__ == '__main__':
    print("正在生成第4章..."); gen_ch4()
    print("正在生成第5章..."); gen_ch5()
    print("正在生成第6章..."); gen_ch6()
    print("正在生成第7章..."); gen_ch7()
    print("正在生成前置部分..."); gen_frontmatter()
    print("\n全部v2章节生成完毕！")
