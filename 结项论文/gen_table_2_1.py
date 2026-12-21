"""
生成表2-1：五种储能设备关键技术参数（独立Word文档，三线表）
"""
from docx import Document
from docx.shared import Pt, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def set_cell_font(cell, text, font_name='宋体', font_size=Pt(9), bold=False, alignment=WD_ALIGN_PARAGRAPH.CENTER):
    """Set cell text with formatting"""
    cell.text = ''
    p = cell.paragraphs[0]
    p.alignment = alignment
    run = p.add_run(str(text))
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
    run.font.size = font_size
    run.bold = bold

def set_table_borders(table):
    """Set three-line table style"""
    tbl = table._tbl
    tblPr = tbl.tblPr if tbl.tblPr is not None else OxmlElement('w:tblPr')
    borders = OxmlElement('w:tblBorders')
    # Top border (thick)
    top = OxmlElement('w:top'); top.set(qn('w:val'),'single'); top.set(qn('w:sz'),'12'); top.set(qn('w:color'),'000000')
    borders.append(top)
    # Bottom border (thick)
    bottom = OxmlElement('w:bottom'); bottom.set(qn('w:val'),'single'); bottom.set(qn('w:sz'),'12'); bottom.set(qn('w:color'),'000000')
    borders.append(bottom)
    # Inside horizontal (thin) - only under header
    insideH = OxmlElement('w:insideH'); insideH.set(qn('w:val'),'single'); insideH.set(qn('w:sz'),'4'); insideH.set(qn('w:color'),'000000')
    borders.append(insideH)
    tblPr.append(borders)

doc = Document()
for s in doc.sections:
    s.top_margin = Cm(2.54); s.bottom_margin = Cm(2.54); s.left_margin = Cm(2.0); s.right_margin = Cm(2.0)

# Title
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('表2-1 五种储能设备关键技术参数'); run.font.name='宋体'; run._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); run.font.size=Pt(10.5); run.bold=True

# Table data
params = [
    ('参数', 'LFP\n锂电池', 'VRB\n钒液流', 'H2\n氢燃料', 'SC\n超级电容', 'FW\n飞轮'),
    ('C_inv^E (元/kWh)', '850', '3800', '5000', '10000', '8000'),
    ('C_inv^P (元/kW)', '500', '1500', '3000', '2000', '2500'),
    ('C_om^daily (元/kWh/天)', '0.001', '0.002', '0.005', '0.0005', '0.001'),
    ('C_rep^ratio', '0.80', '0.70', '0.60', '0.90', '0.75'),
    ('C_res^ratio', '0.10', '0.15', '0.05', '0.02', '0.08'),
    ('L_cal (年)', '10', '15', '20', '20', '20'),
    ('η_c (充电效率)', '0.90', '0.80', '0.60', '0.95', '0.90'),
    ('η_d (放电效率)', '0.90', '0.80', '0.50', '0.95', '0.90'),
    ('往返效率 η_c×η_d', '0.81', '0.64', '0.30', '0.90', '0.81'),
    ('SOC_min', '0.20', '0.10', '0.05', '0.01', '0.10'),
    ('SOC_max', '0.90', '0.95', '0.98', '0.99', '0.90'),
    ('可用SOC区间', '70%', '85%', '93%', '98%', '80%'),
    ('CR_max (充电倍率, 1/h)', '0.5', '0.2', '0.1', '10', '5'),
    ('DR_max (放电倍率, 1/h)', '0.5', '0.2', '0.1', '10', '5'),
    ('循环寿命 (次)', '3000', '12000', '5000', '100000', '200000'),
    ('功能定位', '能量型\n直流侧', '能量型\n直流侧', '长时型\n直流侧', '功率型\n交流侧', '功率型\n交流侧'),
]

n_rows = len(params)
n_cols = 6
table = doc.add_table(rows=n_rows, cols=n_cols)
table.autofit = True

# Fill table
for i, row_data in enumerate(params):
    for j, val in enumerate(row_data):
        cell = table.cell(i, j)
        if i == 0:
            set_cell_font(cell, val, bold=True, font_size=Pt(9))
        else:
            set_cell_font(cell, val, font_size=Pt(9))
        # Color header row
        if i == 0:
            shading = OxmlElement('w:shd')
            shading.set(qn('w:fill'), 'D9E2F3')
            shading.set(qn('w:val'), 'clear')
            cell._element.get_or_add_tcPr().append(shading)

# Merge the first column header
# Set column widths
for row in table.rows:
    for j, cell in enumerate(row.cells):
        if j == 0:
            cell.width = Cm(3.5)
        else:
            cell.width = Cm(2.2)

set_table_borders(table)

# Add category separation
# Insert thin horizontal line between parameter groups by adding a blank row
# Using the "insideH" border from set_table_borders

# Note/source below table
p = doc.add_paragraph()
run = p.add_run('注：C_inv^E和C_inv^P分别为单位容量和单位功率的投资成本；C_rep^ratio和C_res^ratio分别为更换成本比例和残值回收比例。')
run.font.size = Pt(7.5); run.font.name = '宋体'; run._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体')

out = 'D:/能源互联网综合实验/结项论文/表2-1_储能参数表.docx'
doc.save(out)
print(f'表2-1 已保存: {out}')
