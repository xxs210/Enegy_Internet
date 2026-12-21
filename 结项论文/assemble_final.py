"""
最终组装：合并所有v2章节 + 目录 + 页眉页脚
"""
from docx import Document
from docx.shared import Pt, Cm, Inches, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.enum.section import WD_ORIENT
import copy
import os

base = 'D:/能源互联网综合实验/结项论文'

# ======================= Helper Functions =======================
def sls(p, s=1.2):
    pPr = p._p.get_or_add_pPr(); e = pPr.find(qn('w:spacing'))
    if e is None: e = OxmlElement('w:spacing'); pPr.append(e)
    e.set(qn('w:line'), str(int(s * 240))); e.set(qn('w:lineRule'), 'auto')

def sps(p, b=0, a=0):
    pPr = p._p.get_or_add_pPr(); e = pPr.find(qn('w:spacing'))
    if e is None: e = OxmlElement('w:spacing'); pPr.append(e)
    if b > 0: e.set(qn('w:before'), str(int(b * 240)))
    if a > 0: e.set(qn('w:after'), str(int(a * 240)))

def add_header_to_section(section, text):
    """Add header text to a section"""
    header = section.header
    header.is_linked_to_previous = False
    # Clear existing
    for p in header.paragraphs:
        p.clear()
    if header.paragraphs:
        p = header.paragraphs[0]
    else:
        p = header.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.font.name = '宋体'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    run.font.size = Pt(9)  # 小五号

    # Add bottom border line (header line)
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '4')  # 0.5pt
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '000000')
    pBdr.append(bottom)
    pPr.append(pBdr)

def add_page_number(section, start_num=None, is_roman=False):
    """Add page number to footer, centered"""
    footer = section.footer
    footer.is_linked_to_previous = False
    for p in footer.paragraphs:
        p.clear()
    if footer.paragraphs:
        p = footer.paragraphs[0]
    else:
        p = footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if is_roman:
        # Roman numeral page number
        run = p.add_run()
        fldChar1 = OxmlElement('w:fldChar')
        fldChar1.set(qn('w:fldCharType'), 'begin')
        run._element.append(fldChar1)
        run2 = p.add_run()
        instrText = OxmlElement('w:instrText')
        instrText.set(qn('xml:space'), 'preserve')
        instrText.text = ' PAGE \\* ROMAN '
        run2._element.append(instrText)
        run3 = p.add_run()
        fldChar2 = OxmlElement('w:fldChar')
        fldChar2.set(qn('w:fldCharType'), 'end')
        run3._element.append(fldChar2)
    else:
        run = p.add_run()
        fldChar1 = OxmlElement('w:fldChar')
        fldChar1.set(qn('w:fldCharType'), 'begin')
        run._element.append(fldChar1)
        run2 = p.add_run()
        instrText = OxmlElement('w:instrText')
        instrText.set(qn('xml:space'), 'preserve')
        instrText.text = ' PAGE '
        run2._element.append(instrText)
        run3 = p.add_run()
        fldChar2 = OxmlElement('w:fldChar')
        fldChar2.set(qn('w:fldCharType'), 'end')
        run3._element.append(fldChar2)

    # Set page number start if specified
    if start_num is not None:
        sectPr = section._sectPr
        pgNumType = OxmlElement('w:pgNumType')
        pgNumType.set(qn('w:start'), str(start_num))
        sectPr.append(pgNumType)

def merge_section_to_doc(target, source_path, section_title=None):
    """Merge all paragraphs from source docx into target"""
    if not os.path.exists(source_path):
        print(f'  跳过: {source_path}')
        return

    src = Document(source_path)
    for para in src.paragraphs:
        new_para = target.add_paragraph()
        new_para.alignment = para.alignment
        # Copy paragraph properties
        src_pPr = para._p.find(qn('w:pPr'))
        if src_pPr is not None:
            new_pPr = new_para._p.get_or_add_pPr()
            for child in list(src_pPr):
                if child.tag.endswith('}rPr'):
                    continue
                new_pPr.append(copy.deepcopy(child))
        # Copy each run
        for run in para.runs:
            new_run = new_para.add_run(run.text)
            if run.font.name:
                new_run.font.name = run.font.name
            if run.font.size:
                new_run.font.size = run.font.size
            if run.bold is not None:
                new_run.bold = run.bold
            src_rPr = run._element.find(qn('w:rPr'))
            if src_rPr is not None:
                rFonts = src_rPr.find(qn('w:rFonts'))
                if rFonts is not None:
                    eastAsia = rFonts.get(qn('w:eastAsia'))
                    if eastAsia:
                        new_run._element.rPr.rFonts.set(qn('w:eastAsia'), eastAsia)
            # Copy OMML equations
            for child in run._element:
                if child.tag.endswith('}oMath') or child.tag.endswith('}oMathPara'):
                    new_run._element.append(copy.deepcopy(child))

    return target


def add_toc_page(doc):
    """Add table of contents page with proper formatting"""
    # Add blank paragraph for spacing
    p = doc.add_paragraph(); sls(p, 1.2)

    # TOC Title (English)
    p = doc.add_paragraph(); sls(p, 1.2); sps(p, 2, 1); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('CONTENTS'); r.font.name = 'Times New Roman'; r.font.size = Pt(16); r.bold = True

    # TOC Title (Chinese)
    p = doc.add_paragraph(); sls(p, 1.2); sps(p, 0, 1); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('目  录'); r.font.name = '黑体'; r._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体'); r.font.size = Pt(16)

    # TOC entries - manually constructed with tabs and leaders
    toc_entries = [
        ('中文', '摘要', 'I'),
        ('英文', 'ABSTRACT', 'II'),
        ('', '主要符号表', 'III'),
        ('第1章', '绪论', '1'),
        ('  1.1', '研究背景与意义', '1'),
        ('  1.2', '国内外研究现状', '2'),
        ('  1.3', '本文主要工作', '4'),
        ('  1.4', '论文组织结构', '5'),
        ('第2章', '交直流混合微电网系统建模', '6'),
        ('  2.1', '系统拓扑结构', '6'),
        ('  2.2', '储能设备模型', '7'),
        ('  2.3', '光伏出力与负载模型', '10'),
        ('  2.4', '全寿命周期成本模型', '11'),
        ('  2.5', '电网交互与碳排放模型', '15'),
        ('第3章', '数据预处理与典型日场景生成', '18'),
        ('  3.1', '原始数据特征分析', '18'),
        ('  3.2', '数据清洗策略对比', '19'),
        ('  3.3', '聚类方法对比', '21'),
        ('  3.4', '典型日生成结果与讨论', '24'),
        ('第4章', '双层优化框架设计', '26'),
        ('  4.1', '双层架构设计原理', '26'),
        ('  4.2', '外层启发式算法', '27'),
        ('  4.3', '内层线性规划模型', '30'),
        ('  4.4', 'LER惩罚函数参数整定', '33'),
        ('  4.5', '求解加速策略', '35'),
        ('第5章', '实验结果与分析', '36'),
        ('  5.1', '实验总体设计', '36'),
        ('  5.2', '电网交互的影响分析', '37'),
        ('  5.3', '碳排放约束的影响分析', '39'),
        ('  5.4', '电池老化模型对比', '41'),
        ('  5.5', '优化算法交叉验证', '43'),
        ('第6章', '多目标优化与灵敏度分析', '45'),
        ('  6.1', '碳税-碳预算联合灵敏度扫描', '45'),
        ('  6.2', 'LCC-LER双目标Pareto前沿分析', '47'),
        ('  6.3', '多目标方法对比与讨论', '49'),
        ('第7章', '结论与展望', '51'),
        ('  7.1', '主要结论', '51'),
        ('  7.2', '研究局限', '53'),
        ('  7.3', '未来工作方向', '54'),
        ('', '致谢', '55'),
        ('', '参考文献', '56'),
        ('', '附录', '59'),
    ]

    for prefix, title, page in toc_entries:
        p = doc.add_paragraph(); sls(p, 1.5)
        # Construct entry with tab leaders
        if prefix:
            r = p.add_run(f'{prefix}  {title}')
        else:
            r = p.add_run(f'{title}')
        r.font.name = '宋体'
        r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        r.font.size = Pt(12)

        # Add right-aligned tab with dot leader
        tab_stops = p.paragraph_format.tab_stops
        tab_stops.add_tab_stop(Cm(14.64), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

        r = p.add_run('\t')
        r = p.add_run(page)
        r.font.size = Pt(12)


def assemble_final():
    output_path = os.path.join(base, '交直流混合微电网储能容量优化配置研究_完整论文_v2.docx')
    if os.path.exists(output_path):
        try:
            os.remove(output_path)
        except:
            pass

    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.18)
        section.right_margin = Cm(3.18)

    # ===== Phase 1: Front matter with Roman page numbers =====
    print("合并前置部分...")
    front_path = os.path.join(base, '前置部分_封面摘要符号表_v2.docx')
    merge_section_to_doc(doc, front_path)

    # Add TOC page
    print("添加目录页...")
    doc.add_page_break()
    add_toc_page(doc)

    # Set front matter page numbers (Roman) - applied to first section
    add_header_to_section(doc.sections[0], '摘要')
    add_page_number(doc.sections[0], is_roman=True)

    # ===== Phase 2: Body chapters with Arabic page numbers =====
    # Define chapters and their header titles
    chapters = [
        ('第1章_绪论_v2.docx', '1 绪论'),
        ('第2章_系统建模_v2.docx', '2 交直流混合微电网系统建模'),
        ('第3章_数据预处理_v2.docx', '3 数据预处理与典型日场景生成'),
        ('第4章_双层优化框架_v2.docx', '4 双层优化框架设计'),
        ('第5章_实验结果与分析_v2.docx', '5 实验结果与分析'),
        ('第6章_多目标优化_v2.docx', '6 多目标优化与灵敏度分析'),
        ('第7章_结论与展望_v2.docx', '7 结论与展望'),
    ]

    for i, (fname, header_title) in enumerate(chapters):
        fpath = os.path.join(base, fname)
        print(f'合并: {fname} -> 页眉: {header_title}')

        # Add section break before each chapter (new section for new header)
        if i > 0:
            # Add section break
            new_section = doc.add_section()
            new_section.top_margin = Cm(2.54)
            new_section.bottom_margin = Cm(2.54)
            new_section.left_margin = Cm(3.18)
            new_section.right_margin = Cm(3.18)
            # Set header and page number for this section
            add_header_to_section(new_section, header_title)
            add_page_number(new_section)
            # Link to previous for page numbering continuity
            new_section.footer.is_linked_to_previous = True

        if i == 0:
            # First body chapter: switch to Arabic page numbers
            # Add section break before chapter 1
            new_section = doc.add_section()
            new_section.top_margin = Cm(2.54)
            new_section.bottom_margin = Cm(2.54)
            new_section.left_margin = Cm(3.18)
            new_section.right_margin = Cm(3.18)
            add_header_to_section(new_section, header_title)
            add_page_number(new_section, start_num=1)

        merge_section_to_doc(doc, fpath)

    # Save
    doc.save(output_path)
    print(f'\n完整论文v2已保存: {output_path}')
    t = sum(len(p.text) for p in doc.paragraphs)
    print(f'总段落: {len(doc.paragraphs)}, 总字数: {t}')

if __name__ == '__main__':
    assemble_final()
