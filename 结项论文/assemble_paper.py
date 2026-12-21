"""
合并所有章节为完整论文 .docx
"""
from docx import Document
from docx.shared import Pt, Cm
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy
import os

def merge_document(target_doc, source_path):
    """将 source_path 的 .docx 内容合并到 target_doc 末尾"""
    if not os.path.exists(source_path):
        print(f'  跳过(文件不存在): {source_path}')
        return

    src = Document(source_path)

    # Copy each paragraph from source to target
    for para in src.paragraphs:
        # Create new paragraph in target
        new_para = target_doc.add_paragraph()

        # Copy paragraph formatting
        new_para.alignment = para.alignment

        # Copy paragraph properties (spacing, indentation, etc.)
        src_pPr = para._p.find(qn('w:pPr'))
        if src_pPr is not None:
            new_pPr = new_para._p.get_or_add_pPr()
            for child in list(src_pPr):
                # Skip run properties (they belong to runs)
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
            if run.italic is not None:
                new_run.italic = run.italic

            # Copy font properties from XML
            src_rPr = run._element.find(qn('w:rPr'))
            if src_rPr is not None:
                # Check for east-Asian font
                rFonts = src_rPr.find(qn('w:rFonts'))
                if rFonts is not None:
                    eastAsia = rFonts.get(qn('w:eastAsia'))
                    if eastAsia:
                        new_run._element.rPr.rFonts.set(qn('w:eastAsia'), eastAsia)

            # Check for OMML equations in the run
            for child in run._element:
                if child.tag.endswith('}oMath') or child.tag.endswith('}oMathPara'):
                    new_run._element.append(copy.deepcopy(child))

    # Add page breaks between major sections
    return target_doc


def assemble_paper():
    base = 'D:/能源互联网综合实验/结项论文'
    output_path = os.path.join(base, '交直流混合微电网储能容量优化配置研究_完整论文.docx')

    # Check if output exists and delete
    if os.path.exists(output_path):
        os.remove(output_path)

    # Start with front matter
    target = Document()

    # Set default section properties
    for section in target.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(3.18)
        section.right_margin = Cm(3.18)

    # Files to merge in order
    files = [
        '前置部分_封面摘要符号表.docx',
        '第1章_绪论.docx',
        '第2章_系统建模.docx',
        '第3章_数据预处理.docx',
        '第4章_双层优化框架.docx',
        '第5章_实验结果与分析.docx',
        '第6章_多目标优化与灵敏度分析.docx',
        '第7章_结论与展望.docx',
    ]

    for fname in files:
        fpath = os.path.join(base, fname)
        print(f'合并: {fname}')
        merge_document(target, fpath)
        # Add page break after each chapter (except last)
        if fname != files[-1]:
            target.add_page_break()

    # Save
    target.save(output_path)
    print(f'\n完整论文已保存至:\n{output_path}')

    # Count total
    total_words = sum(len(p.text) for p in target.paragraphs)
    print(f'总段落数: {len(target.paragraphs)}')
    print(f'总字数(含参考文献/附录): {total_words}')
    return output_path

if __name__ == '__main__':
    assemble_paper()
