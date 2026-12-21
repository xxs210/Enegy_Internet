"""
三线表生成器 — 标准中文学术论文格式
顶线粗、表头下线细、底线粗，无竖线，无中间横线
"""
from docx import Document
from docx.shared import Pt, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml, OxmlElement
import copy

def set_cell(cell, text, font_name='宋体', font_size=Pt(9), bold=False, align=WD_ALIGN_PARAGRAPH.CENTER):
    """Set cell text and formatting. Clear existing first."""
    for p in cell.paragraphs:
        for r in p.runs:
            r.clear()
    p = cell.paragraphs[0]
    p.alignment = align
    # Clear existing runs
    p.clear()
    run = p.add_run(str(text))
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
    run.font.size = font_size
    run.bold = bold
    # Set cell vertical alignment
    tcPr = cell._element.get_or_add_tcPr()
    vAlign = OxmlElement('w:vAlign')
    vAlign.set(qn('w:val'), 'center')
    tcPr.append(vAlign)

def apply_three_line_table(table):
    """Apply three-line table style: top thick, header-bottom thin, bottom thick.
    Remove all vertical and interior horizontal borders."""
    tbl = table._tbl
    tblPr = tbl.tblPr
    if tblPr is None:
        tblPr = OxmlElement('w:tblPr')
        tbl.insert(0, tblPr)

    # Remove existing borders
    existing = tblPr.findall(qn('w:tblBorders'))
    for e in existing:
        tblPr.remove(e)

    borders = OxmlElement('w:tblBorders')

    # Top: thick (12 = 1.0pt)
    top = OxmlElement('w:top')
    top.set(qn('w:val'), 'single')
    top.set(qn('w:sz'), '12')
    top.set(qn('w:space'), '0')
    top.set(qn('w:color'), '000000')
    borders.append(top)

    # Bottom: thick (12 = 1.0pt)
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '12')
    bottom.set(qn('w:space'), '0')
    bottom.set(qn('w:color'), '000000')
    borders.append(bottom)

    # Inside horizontal: thin (4 = 0.25pt) — only needed for header-data separation
    insideH = OxmlElement('w:insideH')
    insideH.set(qn('w:val'), 'single')
    insideH.set(qn('w:sz'), '4')
    insideH.set(qn('w:space'), '0')
    insideH.set(qn('w:color'), '000000')
    borders.append(insideH)

    # Left/Right/InsideV: NONE (set to nil to override defaults)
    for edge in ['left', 'right', 'insideV']:
        e = OxmlElement(f'w:{edge}')
        e.set(qn('w:val'), 'nil')
        borders.append(e)

    tblPr.append(borders)

    # Apply border to each cell to ensure no cell-level borders
    for row in table.rows:
        for cell in row.cells:
            tcPr = cell._element.get_or_add_tcPr()
            tcBorders = OxmlElement('w:tcBorders')
            for edge in ['top', 'bottom', 'left', 'right']:
                e = OxmlElement(f'w:{edge}')
                e.set(qn('w:val'), 'nil')
                tcBorders.append(e)
            tcPr.append(tcBorders)

def shade_header_row(table, row_idx=0):
    """Add light gray background to header row"""
    for cell in table.rows[row_idx].cells:
        tcPr = cell._element.get_or_add_tcPr()
        shading = OxmlElement('w:shd')
        shading.set(qn('w:fill'), 'F2F2F2')
        shading.set(qn('w:val'), 'clear')
        tcPr.append(shading)

def set_cell_width(cell, width_cm):
    """Set exact cell width"""
    tcPr = cell._element.get_or_add_tcPr()
    tcW = OxmlElement('w:tcW')
    tcW.set(qn('w:w'), str(int(width_cm * 567)))
    tcW.set(qn('w:type'), 'dxa')
    tcPr.append(tcW)


# =====================================================
# 表2-1: 五种储能设备关键技术参数
# =====================================================
def make_table_2_1():
    doc = Document()
    for s in doc.sections:
        s.top_margin = Cm(2.54); s.bottom_margin = Cm(2.54)
        s.left_margin = Cm(2.5); s.right_margin = Cm(2.5)

    # Title
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('表2-1  五种储能设备关键技术参数')
    r.font.name = '宋体'; r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    r.font.size = Pt(10.5); r.bold = True

    doc.add_paragraph()  # spacer

    # Table data
    headers = ['参数', 'LFP\n锂电池', 'VRB\n钒液流', 'H2\n氢燃料', 'SC\n超级电容', 'FW\n飞轮']
    rows_data = [
        ['容量投资成本 (元/kWh)', '850', '3800', '5000', '10000', '8000'],
        ['功率投资成本 (元/kW)', '500', '1500', '3000', '2000', '2500'],
        ['日运维成本 (元/kWh/天)', '0.001', '0.002', '0.005', '0.0005', '0.001'],
        ['更换成本比例', '0.80', '0.70', '0.60', '0.90', '0.75'],
        ['残值回收比例', '0.10', '0.15', '0.05', '0.02', '0.08'],
        ['日历寿命 (年)', '10', '15', '20', '20', '20'],
        ['充电效率 η_c', '0.90', '0.80', '0.60', '0.95', '0.90'],
        ['放电效率 η_d', '0.90', '0.80', '0.50', '0.95', '0.90'],
        ['往返效率 η_c×η_d', '0.81', '0.64', '0.30', '0.90', '0.81'],
        ['SOC下限', '0.20', '0.10', '0.05', '0.01', '0.10'],
        ['SOC上限', '0.90', '0.95', '0.98', '0.99', '0.90'],
        ['可用SOC区间', '70%', '85%', '93%', '98%', '80%'],
        ['充电倍率 CR_max (1/h)', '0.5', '0.2', '0.1', '10', '5'],
        ['放电倍率 DR_max (1/h)', '0.5', '0.2', '0.1', '10', '5'],
        ['循环寿命 (次)', '3000', '12000', '5000', '100000', '200000'],
        ['功能定位', '能量型\n直流侧', '能量型\n直流侧', '长时型\n直流侧', '功率型\n交流侧', '功率型\n交流侧'],
    ]

    n_rows = 1 + len(rows_data)
    n_cols = len(headers)
    table = doc.add_table(rows=n_rows, cols=n_cols)
    table.autofit = True

    # Header row
    for j, h in enumerate(headers):
        set_cell(table.cell(0, j), h, bold=True, font_size=Pt(8))

    # Data rows
    for i, row_data in enumerate(rows_data):
        for j, val in enumerate(row_data):
            set_cell(table.cell(i+1, j), val, font_size=Pt(8),
                    bold=(j == 0),
                    align=WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER)

    # Apply three-line style
    apply_three_line_table(table)
    shade_header_row(table, 0)

    # Note
    doc.add_paragraph()
    p = doc.add_paragraph()
    r = p.add_run('注：投资成本参考2024年中国储能市场均价。更换成本比例为更换费用占初始投资的比例。')
    r.font.size = Pt(7.5); r.font.name = '宋体'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    out = 'D:/能源互联网综合实验/结项论文/表2-1_储能参数表_v3.docx'
    doc.save(out)
    print(f'表2-1 saved: {out}')


# =====================================================
# 表5-4: GA vs PSO vs DE 算法性能对比
# =====================================================
def make_table_5_4():
    doc = Document()
    for s in doc.sections:
        s.top_margin = Cm(2.54); s.bottom_margin = Cm(2.54)
        s.left_margin = Cm(2.5); s.right_margin = Cm(2.5)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('表5-4  GA vs PSO vs DE 三种算法性能对比')
    r.font.name = '宋体'; r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    r.font.size = Pt(10.5); r.bold = True

    doc.add_paragraph()

    # Table structure: 3 algorithm sections with sub-rows
    # Header
    headers = ['算法', '聚类方法', 'LCC\n(万元)', 'LER\n(%)', 'Grid\n(kW)', '耗时\n(min)']
    rows_data = [
        ['GA',  'K-means',      '428.03', '0.00', '144.3', '15.2'],
        ['',    '层次聚类',      '415.85', '0.00', '275.9', '18.3'],
        ['',    'DBSCAN',       '669.03', '0.00', '363.1', '35.3'],
        ['PSO', 'K-means',      '486.42', '0.00', '380.1', '25.0'],
        ['',    '层次聚类',      '412.91', '0.00', '275.2', '23.2'],
        ['',    'DBSCAN',       '644.81', '0.00', '105.8', '30.5'],
        ['DE',  'K-means',      '568.60', '0.00', '267.2', '25.5'],
        ['',    '层次聚类',      '557.28', '0.00', '257.3', '24.9'],
        ['',    'DBSCAN',       '662.23', '0.00', '73.5',  '23.3'],
    ]

    # Average row
    avg_data = [
        ['GA',  '平均', '504.31', '0.00', '261.1', '23.0'],
        ['PSO', '平均', '514.71', '0.00', '253.7', '26.2'],
        ['DE',  '平均', '596.04', '0.00', '199.3', '24.6'],
    ]

    n_header = 1
    n_data = len(rows_data)
    n_avg_header = 1
    n_avg = len(avg_data)
    n_rows = n_header + n_data + n_avg_header + n_avg
    n_cols = len(headers)

    table = doc.add_table(rows=n_rows, cols=n_cols)
    table.autofit = True

    # Header row
    for j, h in enumerate(headers):
        set_cell(table.cell(0, j), h, bold=True, font_size=Pt(8))

    # Data rows
    for i, row_data in enumerate(rows_data):
        for j, val in enumerate(row_data):
            set_cell(table.cell(i+1, j), val, font_size=Pt(8),
                    bold=(j == 0 and val != ''),
                    align=WD_ALIGN_PARAGRAPH.CENTER)

    # Average section header row
    avg_hdr_row = n_header + n_data
    set_cell(table.cell(avg_hdr_row, 0), '算法', bold=True, font_size=Pt(8))
    set_cell(table.cell(avg_hdr_row, 1), '平均', bold=True, font_size=Pt(8))
    for j in range(2, n_cols):
        set_cell(table.cell(avg_hdr_row, j), '', font_size=Pt(8))

    # Average data rows
    for i, row_data in enumerate(avg_data):
        for j, val in enumerate(row_data):
            set_cell(table.cell(avg_hdr_row+1+i, j), val, font_size=Pt(8),
                     bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)

    # Apply three-line style
    apply_three_line_table(table)

    # Also shade: header row + avg header row
    shade_header_row(table, 0)
    shade_header_row(table, avg_hdr_row)

    # Add a thin separator line above the average section
    # We use the insideH border already set (only header-data separator)
    # For the separate avg section, merge cells for visual grouping

    # Merge algorithm name cells vertically
    for row_start in [1, 4, 7]:  # GA(1-3), PSO(4-6), DE(7-9)
        cell_a = table.cell(row_start, 0)
        cell_b = table.cell(row_start + 2, 0)
        cell_a.merge(cell_b)
        set_cell(cell_a, ['GA', 'PSO', 'DE'][(row_start-1)//3], bold=True, font_size=Pt(9))

    # Merge avg algorithm cells
    for row_start in [avg_hdr_row+1, avg_hdr_row+2, avg_hdr_row+3]:
        # Single row, already set
        pass

    # Note
    doc.add_paragraph()
    p = doc.add_paragraph()
    r = p.add_run('注：碳预算 = 500 kgCO2/天，动态寿命模型。PSO + 层次聚类组合为全局最优解（加粗行为平均性能）。')
    r.font.size = Pt(7.5); r.font.name = '宋体'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    out = 'D:/能源互联网综合实验/结项论文/表5-4_算法对比表_v3.docx'
    doc.save(out)
    print(f'表5-4 saved: {out}')


if __name__ == '__main__':
    make_table_2_1()
    make_table_5_4()
