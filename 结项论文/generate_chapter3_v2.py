"""
第3章 v2：数据预处理与典型日场景生成 — 正文符号内嵌公式
"""
import sys; sys.path.insert(0, 'D:/能源互联网综合实验/结项论文')
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from omml_builder import insert_equation, add_body_with_inline

# === Helpers ===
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

def create_chapter3():
    doc = Document()
    for s in doc.sections: s.top_margin=Cm(2.54); s.bottom_margin=Cm(2.54); s.left_margin=Cm(3.18); s.right_margin=Cm(3.18)

    h1(doc, '3 数据预处理与典型日场景生成')

    h2(doc, '3.1 原始数据特征分析')
    add_body_with_inline(doc, [
        '本研究使用的光伏出力数据来源于黑龙江省大庆地区光伏电站全年实测记录，采样间隔15分钟，全年共35040个数据点（365天×96点/天）。大庆地区光伏出力呈现显著的季节性特征：夏季（6-8月）日照时间长达14-15小时，日均出力约为冬季的2-3倍；冬季（12-2月）日照时间仅8-9小时，且受冰雪覆盖影响出力水平最低。在更短时间尺度上，云层遮挡可导致光伏出力在数分钟内骤降50%以上，这种间歇性波动是储能系统需要应对的核心场景。',
    ])
    add_body_with_inline(doc, [
        '原始数据主要存在三类质量问题：（1）传感器故障导致夜间出现非零出力；（2）云层快速移动或传感器瞬态异常导致的白天尖峰突变；（3）因设备检修或通信中断导致的孤立零出力日。这些问题若不加处理直接用于优化，将导致典型日被数据污染，进而影响储能容量配置的合理性。',
    ])

    h2(doc, '3.2 数据清洗策略对比')
    h3(doc, '3.2.1 3σ清洗方法')
    add_body_with_inline(doc, [
        '3σ方法以日总光伏出力为检测特征，计算365天每日总出力的均值 ', M(r'\mu'), ' 和标准差 ', M(r'\sigma'), '，剔除日总出力偏离均值超过 ',
        M(r'3\sigma'), ' 的"异常天"。该方法的主要缺陷在于将"统计上不常见"等同于"数据错误"——阴雨天光伏出力极低是真实气象现象而非传感器故障。3σ方法将这些真实极端天气日错误标记为异常并剔除，导致清洗后的数据中缺乏极端低光伏场景，优化器基于"美化"后的数据配置的储能容量偏小，在真实极端天气下可能失电率超标。',
    ])

    h3(doc, '3.2.2 Z-score清洗方法')
    add_body_with_inline(doc, [
        'Z-score方法将检测粒度从日级别改进为15分钟时间点级别。对每个时间点索引（0-95），独立计算该时刻全年数据点的Z-score，仅对偏离超过阈值（', M(r'|Z| > 5'), '）的单个数据点进行修正而非删除整天数据。清洗采用三种针对性修复策略：夜间异常清零——日落后的非零出力强制置零；白天突变修复——相邻15分钟变化超过物理限值的尖峰用线性插值替换；物理上限截断——超出光伏组件标称峰值的数据点截断至额定值。Z-score方法保留了真实的极端天气日，优化器在"见过"极端场景后进行容量决策，配置结果更为鲁棒。',
    ])

    h2(doc, '3.3 聚类方法对比')
    add_body_with_inline(doc, [
        '全年365天的数据直接用于内层LP求解在计算上不可接受——外层GA每次评估需对每个典型日求解一次LP，30个体×30代共需2700次LP求解。必须通过场景削减将365天压缩为少量典型日。本研究对比了三种经典聚类方法。',
    ])

    h3(doc, '3.3.1 K-means聚类')
    add_body_with_inline(doc, [
        'K-means聚类以最小化簇内样本到簇中心的欧氏距离平方和为目标：',
    ])
    eqp(doc, r'\min \sum_{i=1}^{K} \sum_{x \in C_i} \|x - \mu_i\|^2', '3-1')
    add_body_with_inline(doc, [
        '算法交替执行"分配"和"更新"步骤直至收敛。在本研究中，', M(r'K = 3'), ' 个典型日的聚类结果权重分布较为均衡（约28%/39%/33%），各典型日LER分布均匀，是最稳健的典型日生成方法。',
    ])

    h3(doc, '3.3.2 层次聚类（Ward链接）')
    add_body_with_inline(doc, [
        '层次聚类采用自底向上的凝聚策略，每次迭代合并使Ward距离（合并后方差增量）最小的两个簇：',
    ])
    eqp(doc, r'\Delta(A,B) = \frac{|A| \cdot |B|}{|A| + |B|} \cdot \|\mu_A - \mu_B\|^2', '3-2')
    add_body_with_inline(doc, [
        '层次聚类的优点是能产生可解释的聚类树状图。但在本研究中权重分布极度倾斜（约0.3%/70%/30%），其中一个典型日被赋予70%的极高权重，导致低权重日LER可达3.28%，超过1%的可靠性要求。',
    ])

    h3(doc, '3.3.3 DBSCAN聚类')
    add_body_with_inline(doc, [
        'DBSCAN是一种基于密度的聚类方法，通过邻域半径 ', M(r'\varepsilon'), ' 和最小样本数 ', M(r'min\_samples'), ' 控制聚类行为。其优势是不需预设聚类数量且天然能识别异常样本。然而在本研究的96维日光伏曲线空间中，DBSCAN面临"维数灾难"——高维空间中的距离趋于均一化，基于密度的区分能力显著下降。',
    ])
    add_body_with_inline(doc, [
        '实际应用中DBSCAN产生了4个典型日，权重分布极度倾斜（0.8%/0.8%/0.8%/97.6%）。低权重日的LER分别高达57.8%和43.1%，系统的实际运行可靠性面临严重风险。这一矛盾可概括为"DBSCAN悖论"：能识别极端天气但赋予极低权重——发现危险却不重视危险。',
    ])

    h2(doc, '3.4 典型日生成结果与讨论')
    add_body_with_inline(doc, [
        '基于Z-score清洗和K-means聚类（', M(r'K = 3'), '），最终生成三个典型日：典型日0对应低光伏出力场景（权重约28%），涵盖冬季和持续阴雨天气；典型日1对应中等光伏出力场景（权重约39%），涵盖春秋过渡季节和部分多云天气；典型日2对应高光伏出力场景（权重约33%），涵盖夏季晴朗天气。',
    ])
    add_body_with_inline(doc, [
        '典型日的权重 ', M(r'w_{td}'), ' 对优化结果具有决定性影响——权重越大，优化器对该场景的关注程度越高，越倾向于满足该场景的需求。当权重过于集中时（如层次聚类一个日占70%），优化器会"牺牲"低权重日的可靠性以降低整体投资。这一发现引申出重要工程原则：典型日生成不应仅以聚类质量为唯一评价标准，还需考察权重分布对下游优化决策合理性的影响。在工程实践中，建议将极端场景的LER作为聚类方法选择的联合评价指标。',
    ])

    output_path = 'D:/能源互联网综合实验/结项论文/第3章_数据预处理_v2.docx'
    doc.save(output_path)
    t = sum(len(p.text) for p in doc.paragraphs)
    print(f'第3章v2已保存, 段落:{len(doc.paragraphs)}, 字数:{t}')

M = lambda s: (s, True)
if __name__ == '__main__':
    create_chapter3()
