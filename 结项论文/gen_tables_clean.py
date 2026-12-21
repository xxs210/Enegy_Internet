"""
纯XML三线表 — 无竖线、仅顶粗+表头下细+底粗三条线
"""
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

def set_cell(cell, text, bold=False, sz=Pt(8), align=WD_ALIGN_PARAGRAPH.CENTER):
    p = cell.paragraphs[0]; p.clear(); p.alignment = align
    r = p.add_run(str(text))
    r.font.name = '宋体'; r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    r.font.size = sz; r.bold = bold

def make_three_line_table(doc, headers, rows_data, title):
    """Build a true three-line table in the document"""
    # Title
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(title); r.font.name = '宋体'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    r.font.size = Pt(10.5); r.bold = True
    doc.add_paragraph()

    n_rows = 1 + len(rows_data)
    n_cols = len(headers)
    table = doc.add_table(rows=n_rows, cols=n_cols)
    table.autofit = True

    # ---- STEP 1: Delete ALL borders from EVERYTHING ----
    # Table-level: remove all borders
    tbl = table._tbl
    tblPr = tbl.find(qn('w:tblPr'))
    if tblPr is None:
        tblPr = OxmlElement('w:tblPr')
        tbl.insert(0, tblPr)

    # Remove any existing tblBorders
    for old in tblPr.findall(qn('w:tblBorders')):
        tblPr.remove(old)

    # Create new tblBorders with ALL edges = nil
    tblBorders = OxmlElement('w:tblBorders')
    for edge in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        e = OxmlElement(f'w:{edge}')
        e.set(qn('w:val'), 'nil')
        tblBorders.append(e)
    tblPr.append(tblBorders)

    # Remove table-level shading / style
    for old_style in tblPr.findall(qn('w:tblStyle')):
        tblPr.remove(old_style)

    # Cell-level: set ALL borders to nil for every cell
    for row in table.rows:
        for cell in row.cells:
            tcPr = cell._element.get_or_add_tcPr()
            # Remove any existing tcBorders
            for old_tcB in tcPr.findall(qn('w:tcBorders')):
                tcPr.remove(old_tcB)
            # Add nil borders
            tcB = OxmlElement('w:tcBorders')
            for edge in ['top', 'left', 'bottom', 'right']:
                e = OxmlElement(f'w:{edge}')
                e.set(qn('w:val'), 'nil')
                tcB.append(e)
            tcPr.append(tcB)

    # ---- STEP 2: Add ONLY the three lines to FIRST row (top thick + bottom thin) and LAST row (bottom thick) ----
    # Top thick line: apply to every cell in first row via tcBorders.top
    for j in range(n_cols):
        cell = table.cell(0, j)
        tcPr = cell._element.get_or_add_tcPr()
        tcB = tcPr.find(qn('w:tcBorders'))
        if tcB is None:
            tcB = OxmlElement('w:tcBorders')
            tcPr.append(tcB)
        # Replace top border (remove old nil, add thick)
        for old in tcB.findall(qn('w:top')):
            tcB.remove(old)
        top = OxmlElement('w:top')
        top.set(qn('w:val'), 'single')
        top.set(qn('w:sz'), '12')
        top.set(qn('w:space'), '0')
        top.set(qn('w:color'), '000000')
        tcB.append(top)

    # Header-Data thin separator: apply bottom to header row cells
    for j in range(n_cols):
        cell = table.cell(0, j)
        tcPr = cell._element.get_or_add_tcPr()
        tcB = tcPr.find(qn('w:tcBorders'))
        if tcB is None:
            tcB = OxmlElement('w:tcBorders')
            tcPr.append(tcB)
        for old in tcB.findall(qn('w:bottom')):
            tcB.remove(old)
        bottom = OxmlElement('w:bottom')
        bottom.set(qn('w:val'), 'single')
        bottom.set(qn('w:sz'), '4')
        bottom.set(qn('w:space'), '0')
        bottom.set(qn('w:color'), '000000')
        tcB.append(bottom)

    # Bottom thick line: apply to every cell in last row
    for j in range(n_cols):
        cell = table.cell(n_rows - 1, j)
        tcPr = cell._element.get_or_add_tcPr()
        tcB = tcPr.find(qn('w:tcBorders'))
        if tcB is None:
            tcB = OxmlElement('w:tcBorders')
            tcPr.append(tcB)
        for old in tcB.findall(qn('w:bottom')):
            tcB.remove(old)
        bottom = OxmlElement('w:bottom')
        bottom.set(qn('w:val'), 'single')
        bottom.set(qn('w:sz'), '12')
        bottom.set(qn('w:space'), '0')
        bottom.set(qn('w:color'), '000000')
        tcB.append(bottom)

    # ---- STEP 3: Fill content ----
    for j, h in enumerate(headers):
        set_cell(table.cell(0, j), h, bold=True, sz=Pt(8))
    for i, row_data in enumerate(rows_data):
        for j, val in enumerate(row_data):
            set_cell(table.cell(i+1, j), val, sz=Pt(8),
                    bold=(j==0),
                    align=WD_ALIGN_PARAGRAPH.LEFT if j==0 else WD_ALIGN_PARAGRAPH.CENTER)

    return table


# ======================
doc = Document()
for s in doc.sections:
    s.top_margin = Cm(2.54); s.bottom_margin = Cm(2.54)
    s.left_margin = Cm(2.0); s.right_margin = Cm(2.0)

# ---- 表2-1 ----
h1 = ['参数', 'LFP\n锂电池', 'VRB\n钒液流', 'H2\n氢燃料', 'SC\n超级电容', 'FW\n飞轮']
d1 = [
    ['容量投资成本 (元/kWh)', '850', '3800', '5000', '10000', '8000'],
    ['功率投资成本 (元/kW)', '500', '1500', '3000', '2000', '2500'],
    ['日运维成本 (元/kWh/天)', '0.001', '0.002', '0.005', '0.0005', '0.001'],
    ['更换成本比例', '0.80', '0.70', '0.60', '0.90', '0.75'],
    ['残值回收比例', '0.10', '0.15', '0.05', '0.02', '0.08'],
    ['日历寿命 (年)', '10', '15', '20', '20', '20'],
    ['充电效率', '0.90', '0.80', '0.60', '0.95', '0.90'],
    ['放电效率', '0.90', '0.80', '0.50', '0.95', '0.90'],
    ['往返效率', '0.81', '0.64', '0.30', '0.90', '0.81'],
    ['SOC下限', '0.20', '0.10', '0.05', '0.01', '0.10'],
    ['SOC上限', '0.90', '0.95', '0.98', '0.99', '0.90'],
    ['可用SOC区间', '70%', '85%', '93%', '98%', '80%'],
    ['充电倍率 (1/h)', '0.5', '0.2', '0.1', '10', '5'],
    ['放电倍率 (1/h)', '0.5', '0.2', '0.1', '10', '5'],
    ['循环寿命 (次)', '3000', '12000', '5000', '100000', '200000'],
    ['功能定位', '能量型·直流侧', '能量型·直流侧', '长时型·直流侧', '功率型·交流侧', '功率型·交流侧'],
]
make_three_line_table(doc, h1, d1, '表2-1  五种储能设备关键技术参数')

doc.add_page_break()

# ---- 表5-4 ----
h2 = ['算法', '聚类方法', 'LCC (万元)', 'LER (%)', 'Grid (kW)', '耗时 (min)']
d2 = [
    ['GA',  'K-means',   '428.03', '0.00', '144.3', '15.2'],
    ['',    '层次聚类',   '415.85', '0.00', '275.9', '18.3'],
    ['',    'DBSCAN',    '669.03', '0.00', '363.1', '35.3'],
    ['PSO', 'K-means',   '486.42', '0.00', '380.1', '25.0'],
    ['',    '层次聚类',   '412.91', '0.00', '275.2', '23.2'],
    ['',    'DBSCAN',    '644.81', '0.00', '105.8', '30.5'],
    ['DE',  'K-means',   '568.60', '0.00', '267.2', '25.5'],
    ['',    '层次聚类',   '557.28', '0.00', '257.3', '24.9'],
    ['',    'DBSCAN',    '662.23', '0.00', '73.5',  '23.3'],
]
make_three_line_table(doc, h2, d2, '表5-4  GA vs PSO vs DE 三种算法性能对比')

# Add average rows after the table (as a separate small table)
doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
r = p.add_run('平均性能：'); r.font.size = Pt(8); r.bold = True; r.font.name = '宋体'
r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

h_avg = ['算法', 'LCC (万元)', 'LER (%)', 'Grid (kW)', '耗时 (min)']
d_avg = [
    ['GA',  '504.31', '0.00', '261.1', '23.0'],
    ['PSO', '514.71', '0.00', '253.7', '26.2'],
    ['DE',  '596.04', '0.00', '199.3', '24.6'],
]
make_three_line_table(doc, h_avg, d_avg, '表5-4(续)  三种算法平均性能')

# Note
p = doc.add_paragraph()
r = p.add_run('注：碳预算 = 500 kgCO2/天，动态寿命模型。PSO + 层次聚类组合为全局最优解。')
r.font.size = Pt(7.5); r.font.name = '宋体'
r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

out = 'D:/能源互联网综合实验/结项论文/三线表_完整版.docx'
doc.save(out)
print(f'Done: {out}')
