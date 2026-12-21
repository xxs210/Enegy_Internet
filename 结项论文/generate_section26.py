"""
生成论文第2.6节：储能电池老化模型
使用原始论文 OMML 模板直接构建公式
"""
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from lxml import etree as _et

OUTPUT_PATH = r"D:\能源互联网综合实验\结项论文\第2.6节_电池老化模型.docx"

M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'

# ═══════════ OMML 模板构造 ═══════════
# 完全按照原始论文格式：每个 m:r 含 <m:rPr/>，下标含 <m:sSubPr/>，等等

def m_r(text):
    return f'<m:r><m:rPr/><m:t>{text}</m:t></m:r>'

def m_r_nor(text):
    """非斜体 run"""
    return f'<m:r><m:rPr><m:nor/></m:rPr><m:t>{text}</m:t></m:r>'

def m_sub(base, sub):
    return f'<m:sSub><m:sSubPr/><m:e>{m_r(base)}</m:e><m:sub>{m_r(sub)}</m:sub></m:sSub>'

def m_sup(base, sup):
    return f'<m:sSup><m:sSupPr/><m:e>{m_r(base)}</m:e><m:sup>{m_r(sup)}</m:sup></m:sSup>'

def m_subsup(base, sub, sup):
    return f'<m:sSubSup><m:sSubSupPr/><m:e>{m_r(base)}</m:e><m:sub>{m_r(sub)}</m:sub><m:sup>{m_r(sup)}</m:sup></m:sSubSup>'

def m_sub_then_sup(base, sub, sup):
    """先下标再上标： (base_sub)^sup"""
    inner = m_sub(base, sub)
    return f'<m:sSup><m:sSupPr/><m:e>{inner}</m:e><m:sup>{m_r(sup)}</m:sup></m:sSup>'

def m_frac(num_xml, den_xml):
    return f'<m:f><m:fPr/><m:num>{num_xml}</m:num><m:den>{den_xml}</m:den></m:f>'

def omath(inner_xml):
    return f'<m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">{inner_xml}</m:oMath>'

# ═══════════ 构建具体公式 ═══════════

T_proj = m_sub('T', 'proj')
L_cal_e = m_sub_then_sup('L', 'cal', 'e')
L_cycle_e = m_sub_then_sup('L', 'cycle', 'e')
L_dyn_e = m_sub_then_sup('L', 'dyn', 'e')
n_rep_e = m_sub_then_sup('n', 'rep', 'e')
C_aging = m_sub('C', 'aging')
a_aging_e = m_sub_then_sup('α', 'aging', 'e')
P_c = m_sub('P', 'c')
P_d = m_sub('P', 'd')

# (2-21): n_rep^e = max(0, ⌈T_proj / L_cal^e⌉ − 1)
xml_21 = omath(
    n_rep_e +
    m_r('=') +
    m_r('max(0,⌈') +
    m_frac(T_proj, L_cal_e) +
    m_r('⌉−1)')
)

# (2-22): C_aging = Σ_ess Σ_t (P_c + P_d) × α_aging^e × Δt
xml_22 = omath(
    C_aging +
    m_r('=') +
    m_subsup('Σ', 'ess', '') +
    m_subsup('Σ', 't', '') +
    m_r('(') + P_c + m_r('+') + P_d + m_r(')×') +
    a_aging_e +
    m_r('×Δt')
)

# (2-23): L_dyn^e = max{0.5, min(L_cal^e, L_cycle^e)}
xml_23 = omath(
    L_dyn_e +
    m_r('=') +
    m_r('max{0.5,min(') +
    L_cal_e +
    m_r(',') +
    L_cycle_e +
    m_r('))}')
)

# ═══════ 内联公式 ═══════
om_Lcal       = omath(m_sub('L', 'cal'))
om_Lcal_e     = omath(L_cal_e)
om_Tproj      = omath(T_proj)
om_nrep_e     = omath(n_rep_e)
om_Pcycle     = omath(m_sub('P', 'cycle'))
om_alpha_e    = omath(a_aging_e)
om_caging     = omath(C_aging)
om_ndaily     = omath(m_sub('n', 'daily'))
om_eusable    = omath(m_sub('E', 'usable'))
om_nannual    = omath(m_sub('n', 'annual'))
om_lcycle     = omath(m_sub('L', 'cycle'))
om_ncycle     = omath(m_sub('N', 'cycle'))
om_ldyn       = omath(m_sub('L', 'dyn'))
om_ldyn_e     = omath(L_dyn_e)
om_dt         = omath(m_r('Δt'))
om_e          = omath(m_r('e'))
om_nrepl_max  = omath(n_rep_e + m_r('=') + m_r_nor('max') + m_r('{0,ceil[') + m_frac(T_proj, L_dyn_e) + m_r(']−1}'))
om_tremain    = omath(m_r('T') + m_subsup('', 'remain', '') + m_r('=') + m_sub('T', 'proj') + m_r('−') + n_rep_e + m_r('·') + L_dyn_e)

def parse_omath(xml_str):
    """将 OMML XML 字符串解析为 etree 元素"""
    # 确保命名空间正确
    root = _et.fromstring(xml_str.encode('utf-8'))
    return root

# ═══════════ 三线表 ═══════════

def set_cell_border(cell, top_sz=None, bottom_sz=None):
    tc = cell._element; tcPr = tc.get_or_add_tcPr()
    for e in tcPr.findall(qn('w:tcBorders')): tcPr.remove(e)
    tb = OxmlElement('w:tcBorders')
    for pos, sz in [('top', top_sz), ('bottom', bottom_sz)]:
        if sz is not None:
            b = OxmlElement(f'w:{pos}')
            for a, v in [('val', 'single'), ('sz', str(sz)), ('space', '0'), ('color', '000000')]:
                b.set(qn(f'w:{a}'), v)
            tb.append(b)
    tcPr.append(tb)

def make_three_line_table(doc, headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER; table.autofit = True
    tbl = table._element
    tblPr = tbl.find(qn('w:tblPr'))
    if tblPr is None: tblPr = OxmlElement('w:tblPr'); tbl.insert(0, tblPr)
    tblBorders = OxmlElement('w:tblBorders')
    for edge in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        b = OxmlElement(f'w:{edge}')
        for a, v in [('val', 'none'), ('sz', '0'), ('space', '0'), ('color', 'auto')]:
            b.set(qn(f'w:{a}'), v)
        tblBorders.append(b)
    tblPr.append(tblBorders)

    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]; cell.text = ''
        p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(2)
        run = p.add_run(h); run.font.size = Pt(10); run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体'); run.font.bold = True
        set_cell_border(cell, top_sz=12, bottom_sz=6)

    for i, row_data in enumerate(rows):
        for j, val in enumerate(row_data):
            cell = table.rows[i + 1].cells[j]; cell.text = ''
            p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(2)
            run = p.add_run(str(val)); run.font.size = Pt(10); run.font.name = 'Times New Roman'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
            if i == len(rows) - 1: set_cell_border(cell, bottom_sz=12)
    return table

# ═══════════ 文档 ═══════════

doc = Document()
for s in doc.sections:
    s.top_margin = Cm(2.54); s.bottom_margin = Cm(2.54)
    s.left_margin = Cm(3.18); s.right_margin = Cm(3.18)

def add_title(doc, text):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(12); p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text); r.font.size = Pt(14); r.font.name = '宋体'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

def add_display_formula(doc, omath_elem, eq_num=''):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.5
    p._element.append(omath_elem)
    if eq_num:
        r = p.add_run(f'    ({eq_num})'); r.font.size = Pt(12); r.font.name = 'Times New Roman'

def add_mixed_para(doc, segments):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Pt(24)
    p.paragraph_format.line_spacing = 1.5; p.paragraph_format.space_after = Pt(2)
    for seg in segments:
        if isinstance(seg, str):
            r = p.add_run(seg); r.font.size = Pt(12); r.font.name = '宋体'
            r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        else:
            p._element.append(seg)

def add_caption(doc, text):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text); r.font.size = Pt(10); r.font.name = '宋体'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

# ═══════════ 解析所有 OMML ═══════════

om_21 = parse_omath(xml_21)
om_22 = parse_omath(xml_22)
om_23 = parse_omath(xml_23)

om_Lcal_e    = parse_omath(omath(L_cal_e))
om_Lcal      = parse_omath(omath(m_sub('L', 'cal')))
om_Tproj     = parse_omath(omath(T_proj))
om_nrep_e    = parse_omath(omath(n_rep_e))
om_Pcycle    = parse_omath(omath(m_sub('P', 'cycle')))
om_alpha_e   = parse_omath(omath(a_aging_e))
om_caging_p  = parse_omath(omath(C_aging))
om_ndaily    = parse_omath(omath(m_sub('n', 'daily')))
om_eusable   = parse_omath(omath(m_sub('E', 'usable')))
om_nannual   = parse_omath(omath(m_sub('n', 'annual')))
om_lcycle_p  = parse_omath(omath(m_sub('L', 'cycle')))
om_ncycle    = parse_omath(omath(m_sub('N', 'cycle')))
om_ldyn      = parse_omath(omath(m_sub('L', 'dyn')))
om_ldyn_e    = parse_omath(omath(L_dyn_e))
om_e_p       = parse_omath(omath(m_r('e')))
om_dt_p      = parse_omath(omath(m_r('Δt')))
om_nrepl_max = parse_omath(omath(n_rep_e + m_r('=') + m_r('max{0,ceil[') + m_frac(T_proj, L_dyn_e) + m_r(']−1}')))
om_tremain_p = parse_omath(omath(m_r('T') + m_subsup('', 'remain', '') + m_r('=') + m_sub('T', 'proj') + m_r('−') + n_rep_e + m_r('·') + L_dyn_e))

# ═══════════ 正文 ═══════════

add_title(doc, '2.6 储能电池老化模型')

# P1: 引入
add_mixed_para(doc, [
    '第2.4.3节的固定寿命模型以标称日历寿命', om_Lcal,
    '确定更换次数，未考虑运行强度的影响。本节在此基础上引入基于等效循环'
    '计数的动态寿命模型，通过内层线性吞吐量老化成本与外层循环寿命反馈实现双层联动。',
])

# P2: 固定寿命
add_mixed_para(doc, [
    '在固定寿命模型中，储能设备', om_e_p, '在项目周期', om_Tproj,
    '内的更换次数', om_nrep_e, '仅由', om_Lcal_e, '决定：',
])

add_display_formula(doc, om_21, '2-21')

add_mixed_para(doc, [
    '各储能标称寿命参数与固定模型更换次数见表2-7。内层LP引入统一循环惩罚',
    om_Pcycle, '=0.01元/kWh作为MILP→LP松弛后的防抖机制，其量级'
    '不足以反映真实的循环老化经济代价。',
])

# 表2-7
t27 = make_three_line_table(doc,
    ['储能类型', 'LFP', 'VRB', 'H2', 'SC', 'FW'],
    [['L_cal (年)', '10', '15', '20', '20', '20'],
     ['N_cycle (次)', '3000', '12000', '5000', '100000', '200000'],
     ['固定模型 n_rep', '1', '1', '0', '0', '0']])
add_caption(doc, '表2-7  储能标称寿命参数与固定模型更换次数')

# P3: 动态内层
add_mixed_para(doc, [
    '动态寿命模型将统一惩罚替换为储能特异的线性吞吐量老化系数', om_alpha_e,
    '，构成内层循环老化边际成本：',
])

add_display_formula(doc, om_22, '2-22')

add_mixed_para(doc, [
    '式中', om_caging_p, '为单日循环老化成本，', om_alpha_e,
    '为每kWh吞吐量的老化经济代价，各储能取值见表2-8。'
    '功率型储能（SC、FW）的', om_alpha_e, '比LFP低1~2个数量级，因其'
    '循环寿命极高，高频浅充放对其经济寿命影响极小。',
])

# 表2-8
t28 = make_three_line_table(doc,
    ['参数', 'LFP', 'VRB', 'H2', 'SC', 'FW'],
    [['N_cycle (次)', '3000', '12000', '5000', '100000', '200000'],
     ['α_aging (元/kWh)', '0.0002', '0.00005', '0.0001', '0.000005', '0.000003']])
add_caption(doc, '表2-8  五种储能线性吞吐量老化系数')

# P4: 外层 + 讨论
add_mixed_para(doc, [
    '外层LCC基于内层返回的放电量折算等效满循环次数：', om_ndaily,
    '=E_daily/', om_eusable, '，年循环数', om_nannual, '=', om_ndaily,
    '×365，循环寿命', om_lcycle_p, '=', om_ncycle, '/', om_nannual,
    '。取日历老化与循环老化中先到极限者：',
])

add_display_formula(doc, om_23, '2-23')

add_mixed_para(doc, [
    '下界0.5年防止极端高频场景下', om_ldyn, '趋近于零。动态更换次数',
    om_nrepl_max, '，残值按', om_tremain_p, '线性折算。动态模型揭示了'
    '使用强度×寿命、容量×寿命、储能×电网三组权衡，局限在于线性吞吐量假设'
    '未区分DOD影响且未计入温度效应，后续可引入雨流计数法和Arrhenius模型完善。',
])

# 表2-9
t29 = make_three_line_table(doc,
    ['对比维度', '固定寿命模型', '动态寿命模型'],
    [['寿命决定因素', '仅日历寿命 L_cal', 'min(L_cal, L_cycle)'],
     ['更换次数', '预先确定，与调度无关', '由内层放电量动态决定'],
     ['内外层信息流', '单向：容量→调度→成本', '双向：新增放电量→老化反馈'],
     ['关键揭示', '储能的经济最优容量', '使用强度×寿命×容量的三元权衡']])
add_caption(doc, '表2-9  固定寿命模型与动态寿命模型的对比')

doc.save(OUTPUT_PATH)
print(f"Done: {OUTPUT_PATH}")
