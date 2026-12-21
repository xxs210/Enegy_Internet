"""
生成表5-4：GA vs PSO vs DE三种算法性能对比（独立Word表格）
"""
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def scf(cell, text, bold=False, sz=Pt(9)):
    cell.text = ''; p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(str(text)); r.font.name='宋体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); r.font.size=sz; r.bold=bold

doc = Document()
for s in doc.sections: s.top_margin=Cm(2.54); s.bottom_margin=Cm(2.54); s.left_margin=Cm(2.0); s.right_margin=Cm(2.0)

p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run('表5-4 GA vs PSO vs DE三种算法性能对比'); r.font.name='宋体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); r.font.size=Pt(10.5); r.bold=True
p = doc.add_paragraph()

# Data: columns = 聚类方法×3, rows = 算法×3 × 指标
# Structure: sub-rows for each algorithm with LCC/LER/Grid/耗时
header1 = ['算法', '聚类方法', 'LCC\n(万元)', 'LER\n(%)', 'Grid\n(kW)', '耗时\n(min)']
data = [
    ['GA',  'K-means',      '428.03', '0.00', '144.3', '15.2'],
    ['GA',  'Hierarchical', '415.85', '0.00', '275.9', '18.3'],
    ['GA',  'DBSCAN',       '669.03', '0.00', '363.1', '35.3'],
    ['PSO', 'K-means',      '486.42', '0.00', '380.1', '25.0'],
    ['PSO', 'Hierarchical', '412.91', '0.00', '275.2', '23.2'],
    ['PSO', 'DBSCAN',       '644.81', '0.00', '105.8', '30.5'],
    ['DE',  'K-means',      '568.60', '0.00', '267.2', '25.5'],
    ['DE',  'Hierarchical', '557.28', '0.00', '257.3', '24.9'],
    ['DE',  'DBSCAN',       '662.23', '0.00', '73.5',  '23.3'],
]

# Average row
avg_data = [
    ['GA',  '平均', '504.31', '0.00', '261.1', '23.0'],
    ['PSO', '平均', '514.71', '0.00', '253.7', '26.2'],
    ['DE',  '平均', '596.04', '0.00', '199.3', '24.6'],
]

n_rows = 1 + len(data) + 3  # header + data + 3 avg rows (with separators)
n_cols = 6
table = doc.add_table(rows=n_rows, cols=n_cols)
table.autofit = True

# Header
for j, h in enumerate(header1):
    scf(table.cell(0, j), h, bold=True, sz=Pt(8))

# Data rows
for i, row_data in enumerate(data):
    for j, val in enumerate(row_data):
        scf(table.cell(i+1, j), val, sz=Pt(8))

# Separator and average rows
r_start = len(data) + 1
for ai, avg_row in enumerate(avg_data):
    for j, val in enumerate(avg_row):
        scf(table.cell(r_start + ai, j), val, bold=True, sz=Pt(8))

# Color header row
for j in range(n_cols):
    shading = OxmlElement('w:shd'); shading.set(qn('w:fill'),'D9E2F3'); shading.set(qn('w:val'),'clear')
    table.cell(0, j)._element.get_or_add_tcPr().append(shading)

# Merge algorithm cells (3 rows each)
for alg_start in [1, 4, 7]:
    table.cell(alg_start, 0).merge(table.cell(alg_start+2, 0))

# Merge avg cells too
# (not merging, keeping separate for clarity)

# Set borders
tbl = table._tbl; tblPr = tbl.tblPr if tbl.tblPr is not None else OxmlElement('w:tblPr')
borders = OxmlElement('w:tblBorders')
for edge in ['top','bottom','left','right','insideH','insideV']:
    e = OxmlElement(f'w:{edge}'); e.set(qn('w:val'),'single'); e.set(qn('w:sz'),'4' if 'inside' in edge else '12'); e.set(qn('w:color'),'000000')
    borders.append(e)
tblPr.append(borders)

# Note
p = doc.add_paragraph()
r = p.add_run('注：碳预算=500 kgCO2/天，动态寿命模型。PSO+Hierarchical组合（加粗行）为全局最优解。'); r.font.size=Pt(7.5); r.font.name='宋体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体')

out = 'D:/能源互联网综合实验/结项论文/表5-4_算法对比表.docx'
doc.save(out)
print(f'表5-4 已保存: {out}')
