"""
生成第3章：数据预处理与典型日场景生成
"""
import sys
sys.path.insert(0, 'D:/能源互联网综合实验/结项论文')
from docx import Document
from docx.shared import Pt, Cm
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

def create_chapter3():
    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.18)
        section.right_margin = Cm(3.18)

    add_heading1(doc, '3 数据预处理与典型日场景生成')

    # === 3.1 ===
    add_heading2(doc, '3.1 原始数据特征分析')

    add_body(doc,
        '本研究使用的光伏出力数据来源于黑龙江省大庆地区光伏电站全年实测记录，数据采样'
        '间隔为15分钟，全年共35040个数据点（365天×96点/天）。该数据完整覆盖了四季变化'
        '和各种天气条件，为分析光伏出力的时空特性提供了充分的数据基础。'
    )

    add_body(doc,
        '从全年数据看，大庆地区光伏出力呈现显著的季节性和昼夜交替特征：夏季（6-8月）'
        '日照时间长达14-15小时，日均出力约为冬季的2-3倍；冬季（12-2月）日照时间仅8-9'
        '小时，且受冰雪覆盖影响，出力水平最低。在更短的时间尺度上，云层遮挡可导致光伏'
        '出力在数分钟内骤降50%以上，这种间歇性波动是储能系统需要应对的核心场景。'
    )

    add_body(doc,
        '原始数据中主要存在以下三类质量问题：（1）传感器故障导致夜间出现非零出力'
        '（光伏在无光照条件下不应发电）；（2）云层快速移动或传感器瞬态异常导致的白天'
        '尖峰突变；（3）因设备检修或通信中断导致的孤立零出力日（全天出力为零，明显异于'
        '周边天气条件下的出力水平）。这些问题如果不加处理直接用于优化，将导致典型日'
        '被数据污染，进而影响储能容量配置的合理性。'
    )

    # === 3.2 ===
    add_heading2(doc, '3.2 数据清洗策略对比')

    add_heading3(doc, '3.2.1 3σ清洗方法')

    add_body(doc,
        '3σ方法是经典的数据异常检测手段，其基本思路为：计算所有样本的均值和标准差，将'
        '偏离均值超过3倍标准差的样本标记为异常值并予以剔除。在本研究中，3σ方法以日总光伏'
        '出力为检测特征，即计算365天每日总出力的均值和标准差，剔除日总出力偏离均值超过'
        '3σ的"异常天"。'
    )

    add_body(doc,
        '该方法的主要缺陷在于：它基于正态分布假设，将"统计上不常见"等同于"数据错误"。'
        '然而，在光伏出力数据分析中，阴雨天光伏出力极低是一种真实的气象现象，并非传感'
        '器故障。3σ方法将这些真实的极端天气日错误地标记为异常并剔除，导致清洗后的数据'
        '中缺乏极端低光伏场景。当优化器基于这些"美化"后的数据配置储能容量时，会低估极端'
        '天气下的供电缺口，最终导致实际运行中失电率超标。'
    )

    add_heading3(doc, '3.2.2 Z-score清洗方法')

    add_body(doc,
        'Z-score方法同样基于标准分数进行异常检测，但检测粒度从日级别改进为15分钟时间点'
        '级别。对每个15分钟时间点索引（0-95），独立计算该时刻全年365个数据点的Z-score，'
        '仅对Z-score偏离超过阈值（如|Z| > 5）的单个数据点进行修正，而不是删除整天的数据。'
    )

    add_body(doc,
        'Z-score清洗采用了三种针对性修复策略：（1）夜间异常清零——对于日落后的时间点，'
        '将高于噪声阈值（如1W/m²）的出力强制置零，消除传感器暗电流偏移；（2）白天突变修复'
        '——对于相邻15分钟出力变化超过合理物理限值（如200W/m²）的尖峰，用前后点的线性'
        '插值替换；（3）物理上限截断——将超出光伏组件标称峰值功率的数据点截断至额定值。'
        '与3σ方法的关键区别在于：Z-score保留真实的极端天气日（如全日低出力），仅修复'
        '明确的传感器故障。'
    )

    add_body(doc,
        '对比两种清洗策略的实际效果：3σ清洗后数据中缺乏低光伏日，典型日优化配置的储能'
        '容量偏小，在原始数据中的极端场景下可能出现较高的失电率；Z-score清洗后的数据保留'
        '了真实的气象多样性，优化器在"见过"极端场景后进行容量决策，配置结果更加鲁棒。'
        '正因如此，从v2实验起，本研究统一采用Z-score清洗策略。'
    )

    # === 3.3 ===
    add_heading2(doc, '3.3 聚类方法对比')

    add_body(doc,
        '全年365天的数据量直接用于内层LP求解在计算上是不可接受的：外层GA的每次评估需要'
        '求解365次内层LP（每次LP求解~1824个变量、~3648条约束），GA每代30个个体×30代'
        '共需求解32.85万次LP，计算时间将超过数十天。因此，必须通过场景削减将365天压缩'
        '为少量典型日。本研究对比了三种经典聚类方法。'
    )

    add_heading3(doc, '3.3.1 K-means聚类')

    add_body(doc,
        'K-means聚类以最小化簇内样本到簇中心的欧氏距离平方和为目标：'
    )

    add_equation_para(doc,
        r'\min \sum_{i=1}^{K} \sum_{x \in C_i} \|x - \mu_i\|^2',
        '3-1')

    add_body(doc,
        '算法通过交替执行"分配步骤"（将每个样本分配到最近簇中心）和"更新步骤"（重新'
        '计算每个簇的中心位置）直至收敛。K-means的优点是计算速度快（时间复杂度O(n×K×'
        '迭代次数)），对球形分布的数据聚类效果好。在本研究中，K设置为3个典型日，聚类'
        '结果权重分布较为均衡（约28%/39%/33%），各典型日的LER分布均匀。'
    )

    add_heading3(doc, '3.3.2 层次聚类（Ward链接）')

    add_body(doc,
        '层次聚类采用自底向上的凝聚策略：初始将每个样本视为独立簇，每次迭代合并使Ward'
        '距离（合并后方差增量）最小的两个簇，直至簇数达到目标值K。Ward链接的数学准则为：'
    )

    add_equation_para(doc,
        r'\Delta(A,B) = \frac{|A| \cdot |B|}{|A| + |B|} \cdot \|\mu_A - \mu_B\|^2',
        '3-2')

    add_body(doc,
        '层次聚类的优点是能产生层次化、可解释的聚类树状图（Dendrogram），不需要预设'
        '聚类数量（可通过切割树状图在任意层次获得相应数量的簇）。其缺点是计算复杂度'
        'O(n³)较高。在本研究中，层次聚类的权重分布极度倾斜（约0.3%/70%/30%），其中一个'
        '典型日被赋予了70%的极高权重，导致优化器过度关注该典型日而忽视低权重日，'
        '低光伏日的LER可达3.28%，超过1%的可靠性要求。'
    )

    add_heading3(doc, '3.3.3 DBSCAN聚类')

    add_body(doc,
        'DBSCAN（Density-Based Spatial Clustering of Applications with Noise）是一种'
        '基于密度的聚类方法，其核心思想是：簇被定义为高密度区域，低密度区域被标记为噪声。'
        '算法通过两个参数（邻域半径eps和最小样本数min_samples）控制聚类行为。'
    )

    add_body(doc,
        'DBSCAN的突出优势是不需要预设聚类数量k，且天然能识别异常样本（噪声点）。这在'
        '光伏数据分析中似乎非常理想——极端天气日可以被自动识别出来。然而，DBSCAN在处理'
        '高维数据（96维日光伏曲线）时面临"维数灾难"：在高维空间中，数据点之间的距离'
        '趋于均一化，基于密度的区分能力显著下降。'
    )

    add_body(doc,
        '在本研究的实际应用中，DBSCAN产生了4个典型日，权重分布极度倾斜（0.8%/0.8%/'
        '0.8%/97.6%）。这暴露了DBSCAN方法的深层矛盾：它能成功识别极端天气日（分离出独立'
        '的低光伏簇），却赋予这些簇极低的权重（各0.8%），导致优化器几乎完全忽视这些'
        '高风险场景。低权重日的LER分别高达57.8%和43.1%，系统的实际运行可靠性面临严重风险。'
        '这一矛盾可概括为DBSCAN悖论：发现危险但不重视危险。'
    )

    add_body(doc,
        '三种聚类方法的权重分布与LER表现对比如表3-1所示。综合比较，K-means因其均衡的'
        '权重分布、各典型日LER的均匀表现和较高的计算效率，被选为本研究后续实验的基础'
        '聚类方法。'
    )

    # === 3.4 ===
    add_heading2(doc, '3.4 典型日生成结果与讨论')

    add_body(doc,
        '基于Z-score清洗和K-means聚类（K=3），最终生成三个典型日场景：典型日0对应低光伏'
        '出力场景（权重约28%），主要涵盖冬季和持续阴雨天气；典型日1对应中等光伏出力场景'
        '（权重约39%），涵盖春秋过渡季节和部分多云天气；典型日2对应高光伏出力场景'
        '（权重约33%），主要涵盖夏季晴朗天气。'
    )

    add_body(doc,
        '典型日的权重分配对优化结果具有决定性影响。权重反映了优化器对该场景的"关注程度"'
        '——权重越大的典型日，其运行成本在LCC中的贡献越大，优化器在配置储能容量时就越倾向'
        '于满足该场景的需求。当权重分布过于集中时（如层次聚类一个日占70%），优化器会'
        '"牺牲"低权重日（容许其出现高LER），以换取降低整体的容量投资。而当权重分布均衡时'
        '（如K-means），优化器必须兼顾所有场景，最终配置更为保守和安全。'
    )

    add_body(doc,
        '这一发现引申出一个重要的工程原则：典型日生成不应仅以聚类质量为唯一评价标准，'
        '还需考察其权重分布对后续优化决策合理性的影响。一个在统计意义上"最优"的聚类结果，'
        '可能导致优化决策在极端场景下严重失效。在工程实践中，建议将极端场景的LER作为'
        '聚类方法选择的联合评价指标。'
    )

    # Save
    output_path = 'D:/能源互联网综合实验/结项论文/第3章_数据预处理.docx'
    doc.save(output_path)
    print(f'第3章已保存至: {output_path}')
    total = sum(len(p.text) for p in doc.paragraphs)
    print(f'段落数: {len(doc.paragraphs)}, 字数: {total}')

if __name__ == '__main__':
    create_chapter3()
