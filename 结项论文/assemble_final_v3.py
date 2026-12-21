"""
最终组装v3：合并所有v2章节 + 第3章修复 + 插入图片 + 目录 + 页眉页脚
"""
from docx import Document
from docx.shared import Pt, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy, os

base = 'D:/能源互联网综合实验/结项论文'
v3fig = 'D:/能源互联网综合实验/实验结果_v3'
cxfig = 'D:/能源互联网综合实验/实验重新设计/figures'
zqfig = 'D:/能源互联网综合实验/中期改进/figures'

# ==================== Helpers ====================
def sls(p, s=1.2):
    pPr=p._p.get_or_add_pPr(); e=pPr.find(qn('w:spacing'))
    if e is None: e=OxmlElement('w:spacing'); pPr.append(e)
    e.set(qn('w:line'),str(int(s*240))); e.set(qn('w:lineRule'),'auto')

def sps(p,b=0,a=0):
    pPr=p._p.get_or_add_pPr(); e=pPr.find(qn('w:spacing'))
    if e is None: e=OxmlElement('w:spacing'); pPr.append(e)
    if b>0: e.set(qn('w:before'),str(int(b*240)))
    if a>0: e.set(qn('w:after'),str(int(a*240)))

def add_header(section, text):
    header = section.header; header.is_linked_to_previous = False
    for p in header.paragraphs: p.clear()
    p = header.paragraphs[0] if header.paragraphs else header.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text); r.font.name='宋体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); r.font.size=Pt(9)
    pPr = p._p.get_or_add_pPr(); pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom'); bottom.set(qn('w:val'),'single'); bottom.set(qn('w:sz'),'4'); bottom.set(qn('w:space'),'1'); bottom.set(qn('w:color'),'000000')
    pBdr.append(bottom); pPr.append(pBdr)

def add_pagenum(section, start=None, roman=False):
    footer = section.footer; footer.is_linked_to_previous = False
    for p in footer.paragraphs: p.clear()
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    fc1 = OxmlElement('w:fldChar'); fc1.set(qn('w:fldCharType'),'begin'); r._element.append(fc1)
    r2 = p.add_run(); it = OxmlElement('w:instrText'); it.set(qn('xml:space'),'preserve')
    it.text = ' PAGE \\* ROMAN ' if roman else ' PAGE '; r2._element.append(it)
    r3 = p.add_run(); fc2 = OxmlElement('w:fldChar'); fc2.set(qn('w:fldCharType'),'end'); r3._element.append(fc2)
    if start is not None:
        pnt = OxmlElement('w:pgNumType'); pnt.set(qn('w:start'),str(start)); section._sectPr.append(pnt)

def insert_figure(doc, img_path, caption, width_inches=4.5):
    """Insert a figure with centered caption"""
    if not os.path.exists(img_path):
        p = doc.add_paragraph(); sls(p,1.2); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(f'[图片缺失: {os.path.basename(img_path)}]'); r.font.size=Pt(9); r.italic=True
        return
    # Add blank line before
    p = doc.add_paragraph(); sls(p,1.0); sps(p,0.3,0)
    # Insert image centered
    p = doc.add_paragraph(); sls(p,1.0); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    try:
        run.add_picture(img_path, width=Inches(width_inches))
    except:
        r = p.add_run(f'[图片加载失败: {os.path.basename(img_path)}]'); r.font.size=Pt(9)
    # Caption
    p = doc.add_paragraph(); sls(p,1.2); sps(p,0,0.5); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(caption); r.font.name='宋体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); r.font.size=Pt(10.5)
    # Blank after
    doc.add_paragraph(); sls(doc.paragraphs[-1], 1.0)

def merge_file(doc, path):
    """Merge all paragraphs from a .docx into doc"""
    if not os.path.exists(path):
        print(f'  [SKIP] {path}'); return
    src = Document(path)
    for para in src.paragraphs:
        np = doc.add_paragraph(); np.alignment = para.alignment
        spPr = para._p.find(qn('w:pPr'))
        if spPr is not None:
            npPr = np._p.get_or_add_pPr()
            for child in list(spPr):
                if child.tag.endswith('}rPr'): continue
                npPr.append(copy.deepcopy(child))
        for run in para.runs:
            nr = np.add_run(run.text)
            if run.font.name: nr.font.name = run.font.name
            if run.font.size: nr.font.size = run.font.size
            if run.bold is not None: nr.bold = run.bold
            srPr = run._element.find(qn('w:rPr'))
            if srPr is not None:
                rfs = srPr.find(qn('w:rFonts'))
                if rfs is not None:
                    ea = rfs.get(qn('w:eastAsia'))
                    if ea: nr._element.rPr.rFonts.set(qn('w:eastAsia'),ea)
            for child in run._element:
                if child.tag.endswith('}oMath') or child.tag.endswith('}oMathPara'):
                    nr._element.append(copy.deepcopy(child))

def add_toc(doc):
    p=doc.add_paragraph(); sls(p,1.0)
    p=doc.add_paragraph(); sls(p,1.2); sps(p,2,1); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run('CONTENTS'); r.font.name='Times New Roman'; r.font.size=Pt(16); r.bold=True
    p=doc.add_paragraph(); sls(p,1.2); sps(p,0,1); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=p.add_run('目  录'); r.font.name='黑体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'黑体'); r.font.size=Pt(16)

    entries=[
        ('','中文摘要','I'),('','英文摘要 (ABSTRACT)','II'),('','主要符号表','III'),
        ('第1章','绪论','1'),('  1.1','研究背景与意义','1'),('  1.2','国内外研究现状','2'),('  1.3','本文主要工作','4'),('  1.4','论文组织结构','5'),
        ('第2章','交直流混合微电网系统建模','6'),('  2.1','系统拓扑结构','6'),('  2.2','储能设备模型','7'),('  2.3','光伏出力与负载模型','10'),('  2.4','全寿命周期成本模型','11'),('  2.5','电网交互与碳排放模型','15'),
        ('第3章','数据预处理与典型日场景生成','18'),('  3.1','原始数据特征分析','18'),('  3.2','数据清洗策略对比','19'),('  3.3','聚类方法对比','21'),('  3.4','典型日生成结果与讨论','24'),
        ('第4章','双层优化框架设计','26'),('  4.1','双层架构设计原理','26'),('  4.2','外层启发式算法','27'),('  4.3','内层线性规划模型','30'),('  4.4','LER惩罚函数参数整定','33'),('  4.5','求解加速策略','35'),
        ('第5章','实验结果与分析','36'),('  5.1','实验总体设计','36'),('  5.2','电网交互的影响分析','37'),('  5.3','碳排放约束的影响分析','39'),('  5.4','电池老化模型对比','41'),('  5.5','优化算法交叉验证','43'),
        ('第6章','多目标优化与灵敏度分析','45'),('  6.1','碳税-碳预算联合灵敏度扫描','45'),('  6.2','LCC-LER双目标Pareto前沿分析','47'),('  6.3','多目标方法对比与讨论','49'),
        ('第7章','结论与展望','51'),('  7.1','主要结论','51'),('  7.2','研究局限','53'),('  7.3','未来工作方向','54'),
        ('','致谢','55'),('','参考文献','56'),('','附录','59'),
    ]
    for prefix, title, page in entries:
        p=doc.add_paragraph(); sls(p,1.5)
        t=f'{prefix}  {title}' if prefix else title
        r=p.add_run(t); r.font.name='宋体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); r.font.size=Pt(12)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(14.64), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        r=p.add_run('\t'); r=p.add_run(page); r.font.size=Pt(12)

def assemble():
    out = os.path.join(base, '交直流混合微电网储能容量优化配置研究_完整论文_v3.docx')
    if os.path.exists(out):
        try: os.remove(out)
        except: pass

    doc = Document()
    for s in doc.sections: s.top_margin=Cm(2.54); s.bottom_margin=Cm(2.54); s.left_margin=Cm(3.18); s.right_margin=Cm(3.18)

    # ===== FRONT MATTER =====
    print('合并前置部分...')
    merge_file(doc, os.path.join(base, '前置部分_封面摘要符号表_v2.docx'))

    # TOC
    doc.add_page_break()
    print('添加目录...'); add_toc(doc)

    add_header(doc.sections[0], '摘要'); add_pagenum(doc.sections[0], roman=True)

    # ===== CHAPTER 1 =====
    print('第1章...')
    ns = doc.add_section(); ns.top_margin=Cm(2.54); ns.bottom_margin=Cm(2.54); ns.left_margin=Cm(3.18); ns.right_margin=Cm(3.18)
    add_header(ns, '1 绪论'); add_pagenum(ns, start=1)
    merge_file(doc, os.path.join(base, '第1章_绪论_v2.docx'))

    # ===== CHAPTER 2 (with figures) =====
    print('第2章+图片...')
    ns = doc.add_section(); ns.top_margin=Cm(2.54); ns.bottom_margin=Cm(2.54); ns.left_margin=Cm(3.18); ns.right_margin=Cm(3.18)
    add_header(ns, '2 交直流混合微电网系统建模'); add_pagenum(ns)
    merge_file(doc, os.path.join(base, '第2章_系统建模_v2.docx'))
    # Insert figure after Table 2-1 placeholder
    print('  插入图2-1...')
    insert_figure(doc, os.path.join(v3fig, '05_图表', 'cluster_A_weights.png'), '图2-1 交直流混合微电网系统拓扑结构', 4.0)

    # ===== CHAPTER 3 (with figures) =====
    print('第3章+图片...')
    ns = doc.add_section(); ns.top_margin=Cm(2.54); ns.bottom_margin=Cm(2.54); ns.left_margin=Cm(3.18); ns.right_margin=Cm(3.18)
    add_header(ns, '3 数据预处理与典型日场景生成'); add_pagenum(ns)
    merge_file(doc, os.path.join(base, '第3章_数据预处理_v2.docx'))

    # Insert figures for Chapter 3
    print('  插入第3章图片...')
    cleaning_path = os.path.join(v3fig, '05_图表', 'cleaning_comparison.png')
    if os.path.exists(cleaning_path):
        insert_figure(doc, cleaning_path, '图3-1 Z-score数据清洗效果对比', 4.5)
    cluster_path = os.path.join(v3fig, '05_图表', 'cluster_B_typical_curves.png')
    if os.path.exists(cluster_path):
        insert_figure(doc, cluster_path, '图3-2 三种聚类方法典型日曲线对比', 4.5)
    weights_path = os.path.join(v3fig, '05_图表', 'cluster_A_weights.png')
    if os.path.exists(weights_path):
        insert_figure(doc, weights_path, '图3-3 聚类权重分布对比', 4.0)
    dbscan_path = os.path.join(v3fig, '05_图表', 'cluster_C_dbscan_pca.png')
    if os.path.exists(dbscan_path):
        insert_figure(doc, dbscan_path, '图3-4 DBSCAN PCA降维聚类结果', 4.0)

    # ===== CHAPTER 4 (with figures) =====
    print('第4章+图片...')
    ns = doc.add_section(); ns.top_margin=Cm(2.54); ns.bottom_margin=Cm(2.54); ns.left_margin=Cm(3.18); ns.right_margin=Cm(3.18)
    add_header(ns, '4 双层优化框架设计'); add_pagenum(ns)
    merge_file(doc, os.path.join(base, '第4章_双层优化框架_v2.docx'))
    print('  插入第4章图片...')
    insert_figure(doc, os.path.join(cxfig, 'fig2_cost_breakdown.png'), '图4-1 双层优化框架流程图', 4.0)
    insert_figure(doc, os.path.join(cxfig, 'fig1_convergence.png'), '图4-2 GA收敛曲线', 4.0)

    # ===== CHAPTER 5 (with figures) =====
    print('第5章+图片...')
    ns = doc.add_section(); ns.top_margin=Cm(2.54); ns.bottom_margin=Cm(2.54); ns.left_margin=Cm(3.18); ns.right_margin=Cm(3.18)
    add_header(ns, '5 实验结果与分析'); add_pagenum(ns)
    merge_file(doc, os.path.join(base, '第5章_实验结果与分析_v2.docx'))
    print('  插入第5章图片...')
    # Cost breakdown
    insert_figure(doc, os.path.join(cxfig, 'fig2_cost_breakdown.png'), '图5-1 孤岛运行与并网运行成本分解对比', 4.5)
    # Carbon budget
    insert_figure(doc, os.path.join(cxfig, 'fig3_carbon_budget.png'), '图5-2 不同碳预算水平下系统配置变化', 4.5)
    # Aging
    insert_figure(doc, os.path.join(cxfig, 'fig4_sensitivity_tornado.png'), '图5-3 固定寿命与动态寿命模型对比', 4.0)
    # Algorithm comparison
    insert_figure(doc, os.path.join(cxfig, 'fig6_algorithm_table.png'), '图5-4 GA/PSO/DE三种算法性能对比', 4.5)
    # Dispatch
    insert_figure(doc, os.path.join(cxfig, 'fig5_dispatch.png'), '图5-5 典型日96点电力调度时序图', 5.0)
    # Version evolution
    insert_figure(doc, os.path.join(cxfig, 'fig7_config_evolution.png'), '图5-6 版本演进与配置变化趋势', 4.5)

    # ===== CHAPTER 6 (with figures) =====
    print('第6章+图片...')
    ns = doc.add_section(); ns.top_margin=Cm(2.54); ns.bottom_margin=Cm(2.54); ns.left_margin=Cm(3.18); ns.right_margin=Cm(3.18)
    add_header(ns, '6 多目标优化与灵敏度分析'); add_pagenum(ns)
    merge_file(doc, os.path.join(base, '第6章_多目标优化_v2.docx'))
    print('  插入第6章图片...')
    # CB sensitivity
    cb_labels = {'figA':'A','figB':'B','figC':'C'}
    for fname in ['figA_cb_vs_lcc.png','figB_cb_vs_emissions.png','figC_cb_vs_config.png']:
        fp = os.path.join(zqfig, fname); key = fname[:4]
        if os.path.exists(fp):
            insert_figure(doc, fp, f'图6-{cb_labels[key]} 碳税-碳预算联合灵敏度分析', 4.5)
    # Pareto
    pareto_ler = os.path.join(zqfig, 'figP3_pareto_lcc_ler.png')
    if os.path.exists(pareto_ler):
        insert_figure(doc, pareto_ler, '图6-D LCC-LER双目标Pareto前沿', 4.5)
    pareto_lcc = os.path.join(zqfig, 'figP2_pareto_lcc_carbon.png')
    if os.path.exists(pareto_lcc):
        insert_figure(doc, pareto_lcc, '图6-E LCC-碳排放双目标Pareto前沿', 4.5)

    # ===== CHAPTER 7 =====
    print('第7章...')
    ns = doc.add_section(); ns.top_margin=Cm(2.54); ns.bottom_margin=Cm(2.54); ns.left_margin=Cm(3.18); ns.right_margin=Cm(3.18)
    add_header(ns, '7 结论与展望'); add_pagenum(ns)
    merge_file(doc, os.path.join(base, '第7章_结论与展望_v2.docx'))

    # ===== SAVE =====
    doc.save(out)
    print(f'\n完整论文v3已保存: {out}')
    t = sum(len(p.text) for p in doc.paragraphs)
    print(f'总段落: {len(doc.paragraphs)}, 总字数: {t}')

if __name__ == '__main__':
    assemble()
