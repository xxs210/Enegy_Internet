"""
从原始论文 OMML 中提取模板，仅替换文字后插入新文档
"""
import sys, io, re, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from docx import Document
from lxml import etree as _et

M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
OUTPUT = r"D:\能源互联网综合实验\结项论文\第2.6节_电池老化模型.docx"

# ══════════════ Step 1: 提取模板 ══════════════

doc_src = Document(r'D:\能源互联网综合实验\结项论文\微电网储能容量优化配置研究.docx')

def get_omath(para_idx):
    para = doc_src.paragraphs[para_idx]
    xml = para._element.xml
    om = re.search(r'<m:oMath.*?</m:oMath>', xml, re.DOTALL)
    if not om:
        raise ValueError(f'No oMath in paragraph {para_idx}')
    wrapped = '<root xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">' + om.group() + '</root>'
    return _et.fromstring(wrapped.encode('utf-8'))[0]

def clone_elem(elem):
    """深拷贝OMML元素，保留所有属性"""
    return _et.fromstring(_et.tostring(elem, encoding='unicode').encode('utf-8'))

def set_t(elem, new_text):
    """修改 m:t 文本内容"""
    for t in elem.iter(f'{M}t'):
        t.text = new_text
        return  # 只改第一个

def get_t(elem):
    """获取第一个 m:t 文本"""
    for t in elem.iter(f'{M}t'):
        return t.text
    return ''

def make_omath(*children):
    """创建 m:oMath 元素"""
    om = _et.Element(f'{M}oMath', nsmap={'m': 'http://schemas.openxmlformats.org/officeDocument/2006/math'})
    for c in children:
        om.append(clone_elem(c))
    return om

def make_r(text):
    """创建一个 m:r 元素"""
    r = _et.Element(f'{M}r')
    rPr = _et.Element(f'{M}rPr')
    r.append(rPr)
    t = _et.Element(f'{M}t')
    t.text = text
    r.append(t)
    return r

def make_f(num_elem, den_elem):
    """创建分数"""
    f = _et.Element(f'{M}f')
    fPr = _et.Element(f'{M}fPr')
    f.append(fPr)
    n = _et.Element(f'{M}num')
    n.append(clone_elem(num_elem))
    f.append(n)
    d = _et.Element(f'{M}den')
    d.append(clone_elem(den_elem))
    f.append(d)
    return f

# 提取原始模板
om_211 = get_omath(166)  # formula (2-11) - 有 C_REP, C_inv^E, fraction

# 获取各子元素作为模板
children_211 = list(om_211)
print('Formula (2-11) children:')
for i, c in enumerate(children_211):
    tag = c.tag.replace(M, 'm:')
    t = get_t(c)
    print(f'  [{i}] {tag}: \"{t}\"')

# 找出关键模板
# [0] sSub: C_REP  (下标 pattern)
# [1] r: =
# [2] sSub: Σ_ess
# [3] sSubSup: C_rep^ratio (下标+上标 pattern)
# [4] r: (ess)·[
# [5] sSubSup: C_inv^E (另一个 sub+sup)
# [6] r: (ess)·E(ess)+
# [7] sSubSup: C_inv^P
# [8] r: (ess)·P(ess)]·max(0,⌈
# [9] f: fraction T_proj / L_cal(ess)
# [10] r: ⌉−1)

tmpl_sub = clone_elem(children_211[0])     # C_REP -> 下标模式
tmpl_subsup = clone_elem(children_211[3])  # C_rep^ratio -> 下标+上标模式
tmpl_f = clone_elem(children_211[9])       # fraction
tmpl_sub_T = clone_elem(_et.fromstring(_et.tostring(children_211[9], encoding='unicode').encode('utf-8')).find(f'.//{M}num/{M}sSub'))  # T_proj

print('\nTemplate structures extracted:')
print(f'  tmpl_sub: sSub ({get_t(tmpl_sub)})')
print(f'  tmpl_subsup: sSubSup ({get_t(tmpl_subsup)})')
print(f'  tmpl_f: fraction')

# ══════════════ Step 2: 构建所需公式 ══════════════

def build_sub(base_char, sub_text):
    """用下标模板构建 base_sub"""
    el = clone_elem(tmpl_sub)
    t_elems = list(el.iter(f'{M}t'))
    if len(t_elems) >= 2:
        t_elems[0].text = base_char
        t_elems[1].text = sub_text
    return el

def build_subsup(base_char, sub_text, sup_text):
    """用下标+上标模板构建 base_sub^sup"""
    el = clone_elem(tmpl_subsup)
    t_elems = list(el.iter(f'{M}t'))
    if len(t_elems) >= 3:
        t_elems[0].text = base_char
        t_elems[1].text = sub_text
        t_elems[2].text = sup_text
    return el

def build_supsub(base_char, subtext_elem, sup_text):
    """m:sSup 包裹 m:sSub: (base_sub)^sup"""
    sup_elem = _et.Element(f'{M}sSup')
    sup_elem.append(_et.Element(f'{M}sSupPr'))
    e_el = _et.Element(f'{M}e')
    # 先创建下标
    sub_elem = build_sub(base_char, subtext_elem)
    e_el.append(sub_elem)
    sup_elem.append(e_el)
    sup_el = _et.Element(f'{M}sup')
    sup_el.append(make_r(sup_text))
    sup_elem.append(sup_el)
    return sup_elem

# ── 构建各个公式元素 ──

# n_rep^e
n_rep_e = build_supsub('n', 'rep', 'e')

# L_cal^e
L_cal_e = build_supsub('L', 'cal', 'e')

# L_cycle^e
L_cycle_e = build_supsub('L', 'cycle', 'e')

# L_dyn^e
L_dyn_e = build_supsub('L', 'dyn', 'e')

# T_proj (用于分数分子)
T_proj_frac = build_sub('T', 'proj')

# α_aging^e
alpha_aging_e = build_supsub('α', 'aging', 'e')

# C_aging
C_aging_sub = build_sub('C', 'aging')

# P_c, P_d
P_c_sub = build_sub('P', 'c')
P_d_sub = build_sub('P', 'd')

# L_cal (纯下标, 无上标)
L_cal_sub = build_sub('L', 'cal')

# ══════════════ Step 3: 组装显示公式 ══════════════

# (2-21): n_rep^e = max(0, ceil[T_proj / L_cal^e] - 1)
om_21 = make_omath(
    n_rep_e,
    make_r('='),
    make_r('max(0,⌈'),
    make_f(T_proj_frac, L_cal_e),
    make_r('⌉−1)'),
)

# (2-22): C_aging = Σ_ess Σ_t (P_c + P_d) × α_aging^e × Δt
Sigma_ess = build_sub('Σ', 'ess')
Sigma_t = build_sub('Σ', 't')

om_22 = make_omath(
    C_aging_sub,
    make_r('='),
    Sigma_ess,
    Sigma_t,
    make_r('('),
    P_c_sub,
    make_r('+'),
    P_d_sub,
    make_r(')×'),
    alpha_aging_e,
    make_r('×Δt'),
)

# (2-23): L_dyn^e = max{0.5, min(L_cal^e, L_cycle^e)}
om_23 = make_omath(
    L_dyn_e,
    make_r('='),
    make_r('max{0.5,min('),
    L_cal_e,
    make_r(','),
    L_cycle_e,
    make_r(')}'),
)

# ══════════════ Step 4: 内联公式 ══════════════

def inline_om(*children):
    return make_omath(*children)

om_Lcal     = inline_om(clone_elem(L_cal_sub))
om_Lcal_e   = inline_om(clone_elem(L_cal_e))
om_Tproj    = inline_om(build_sub('T', 'proj'))
om_nrep_e   = inline_om(clone_elem(n_rep_e))
om_Pcycle   = inline_om(build_sub('P', 'cycle'))
om_alpha_e  = inline_om(clone_elem(alpha_aging_e))
om_caging   = inline_om(clone_elem(C_aging_sub))
om_ndaily   = inline_om(build_sub('n', 'daily'))
om_eusable  = inline_om(build_sub('E', 'usable'))
om_nannual  = inline_om(build_sub('n', 'annual'))
om_lcycle   = inline_om(build_sub('L', 'cycle'))
om_ncycle   = inline_om(build_sub('N', 'cycle'))
om_ldyn     = inline_om(build_sub('L', 'dyn'))
om_ldyn_e   = inline_om(clone_elem(L_dyn_e))
om_e        = inline_om(make_r('e'))
om_dt       = inline_om(make_r('Δt'))

# n_rep^e = max{0, ceil[T_proj/L_dyn^e] - 1}
om_nrepl_max = inline_om(
    clone_elem(n_rep_e),
    make_r('='),
    make_r('max{0,ceil['),
    make_f(build_sub('T', 'proj'), clone_elem(L_dyn_e)),
    make_r(']−1}'),
)

# T_remain = T_proj - n_rep^e · L_dyn^e
om_tremain = inline_om(
    build_sub('T', 'remain'),
    make_r('='),
    build_sub('T', 'proj'),
    make_r('−'),
    clone_elem(n_rep_e),
    make_r('·'),
    clone_elem(L_dyn_e),
)

# ══════════════ Step 5: 文档 ══════════════

from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

doc = Document()
for s in doc.sections:
    s.top_margin = Cm(2.54); s.bottom_margin = Cm(2.54)
    s.left_margin = Cm(3.18); s.right_margin = Cm(3.18)

def add_title(text):
    p = doc.add_paragraph(); p.alignment = Align.LEFT
    p.paragraph_format.space_before = Pt(12); p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text); r.font.size = Pt(14); r.font.name = '宋体'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

def add_display(omath_elem, eq_num=''):
    p = doc.add_paragraph(); p.alignment = Align.CENTER
    p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.5
    p._element.append(omath_elem)
    if eq_num:
        r = p.add_run(f'    ({eq_num})'); r.font.size = Pt(12); r.font.name = 'Times New Roman'

def add_mixed(segments):
    p = doc.add_paragraph(); p.alignment = Align.JUSTIFY
    p.paragraph_format.first_line_indent = Pt(24)
    p.paragraph_format.line_spacing = 1.5; p.paragraph_format.space_after = Pt(2)
    for seg in segments:
        if isinstance(seg, str):
            r = p.add_run(seg); r.font.size = Pt(12); r.font.name = '宋体'
            r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        else:
            p._element.append(seg)

def add_caption(text):
    p = doc.add_paragraph(); p.alignment = Align.CENTER
    p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(6)
    r = p.add_run(text); r.font.size = Pt(10); r.font.name = '宋体'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

# 三线表
def set_cell_border(cell, top_sz=None, bottom_sz=None):
    tc = cell._element; tcPr = tc.get_or_add_tcPr()
    for e in tcPr.findall(qn('w:tcBorders')): tcPr.remove(e)
    tb = OxmlElement('w:tcBorders')
    for pos, sz in [('top', top_sz), ('bottom', bottom_sz)]:
        if sz is not None:
            b = OxmlElement(f'w:{pos}')
            for a, v in [('val','single'),('sz',str(sz)),('space','0'),('color','000000')]:
                b.set(qn(f'w:{a}'), v)
            tb.append(b)
    tcPr.append(tb)

def make_3line(headers, rows):
    table = doc.add_table(rows=1+len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER; table.autofit = True
    tbl = table._element
    tblPr = tbl.find(qn('w:tblPr'))
    if tblPr is None: tblPr = OxmlElement('w:tblPr'); tbl.insert(0, tblPr)
    tblBorders = OxmlElement('w:tblBorders')
    for edge in ['top','left','bottom','right','insideH','insideV']:
        b = OxmlElement(f'w:{edge}')
        for a,v in [('val','none'),('sz','0'),('space','0'),('color','auto')]:
            b.set(qn(f'w:{a}'), v)
        tblBorders.append(b)
    tblPr.append(tblBorders)

    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]; cell.text = ''
        p = cell.paragraphs[0]; p.alignment = Align.CENTER
        p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(2)
        r = p.add_run(h); r.font.size = Pt(10); r.font.name = '宋体'
        r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体'); r.font.bold = True
        set_cell_border(cell, top_sz=12, bottom_sz=6)

    for i, row_data in enumerate(rows):
        for j, val in enumerate(row_data):
            cell = table.rows[i+1].cells[j]; cell.text = ''
            p = cell.paragraphs[0]; p.alignment = Align.CENTER
            p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(2)
            r = p.add_run(str(val)); r.font.size = Pt(10); r.font.name = 'Times New Roman'
            r._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
            if i == len(rows)-1: set_cell_border(cell, bottom_sz=12)
    return table

# ══════════════ Step 6: 正文 ══════════════

add_title('2.6 储能电池老化模型')

add_mixed([
    '第2.4.3节的固定寿命模型以标称日历寿命', om_Lcal,
    '确定更换次数，未考虑运行强度的影响。本节在此基础上引入基于等效循环'
    '计数的动态寿命模型，通过内层线性吞吐量老化成本与外层循环寿命反馈实现双层联动。',
])

add_mixed([
    '在固定寿命模型中，储能设备', om_e, '在项目周期', om_Tproj,
    '内的更换次数', om_nrep_e, '仅由', om_Lcal_e, '决定：',
])

add_display(om_21, '2-21')

add_mixed([
    '各储能标称寿命参数与固定模型更换次数见表2-7。内层LP引入统一循环惩罚',
    om_Pcycle, '=0.01元/kWh作为MILP→LP松弛后的防抖机制，其量级'
    '不足以反映真实的循环老化经济代价。',
])

make_3line(
    ['储能类型', 'LFP', 'VRB', 'H2', 'SC', 'FW'],
    [['L_cal (年)', '10', '15', '20', '20', '20'],
     ['N_cycle (次)', '3000', '12000', '5000', '100000', '200000'],
     ['固定模型 n_rep', '1', '1', '0', '0', '0']])
add_caption('表2-7  储能标称寿命参数与固定模型更换次数')

add_mixed([
    '动态寿命模型将统一惩罚替换为储能特异的线性吞吐量老化系数', om_alpha_e,
    '，构成内层循环老化边际成本：',
])

add_display(om_22, '2-22')

add_mixed([
    '式中', om_caging, '为单日循环老化成本，', om_alpha_e,
    '为每kWh吞吐量的老化经济代价，各储能取值见表2-8。'
    '功率型储能（SC、FW）的老化系数比LFP低1~2个数量级，因其'
    '循环寿命极高，高频浅充放对其经济寿命影响极小。',
])

make_3line(
    ['参数', 'LFP', 'VRB', 'H2', 'SC', 'FW'],
    [['N_cycle (次)', '3000', '12000', '5000', '100000', '200000'],
     ['α_aging (元/kWh)', '0.0002', '0.00005', '0.0001', '0.000005', '0.000003']])
add_caption('表2-8  五种储能线性吞吐量老化系数')

add_mixed([
    '外层LCC基于内层返回的放电量折算等效满循环次数：', om_ndaily,
    '=E_daily/', om_eusable, '，年循环数', om_nannual, '=', om_ndaily,
    '×365，循环寿命', om_lcycle, '=', om_ncycle, '/', om_nannual,
    '。取日历老化与循环老化中先到极限者：',
])

add_display(om_23, '2-23')

add_mixed([
    '下界0.5年防止极端高频场景下', om_ldyn, '趋近于零。动态更换次数',
    om_nrepl_max, '，残值按', om_tremain, '线性折算。动态模型揭示了'
    '使用强度×寿命、容量×寿命、储能×电网三组权衡，局限在于线性吞吐量假设'
    '未区分DOD影响且未计入温度效应，后续可引入雨流计数法和Arrhenius模型完善。',
])

make_3line(
    ['对比维度', '固定寿命模型', '动态寿命模型'],
    [['寿命决定因素', '仅日历寿命 L_cal', 'min(L_cal, L_cycle)'],
     ['更换次数', '预先确定，与调度无关', '由内层放电量动态决定'],
     ['内外层信息流', '单向：容量→调度→成本', '双向：新增放电量→老化反馈'],
     ['关键揭示', '储能的经济最优容量', '使用强度×寿命×容量的三元权衡']])
add_caption('表2-9  固定寿命模型与动态寿命模型的对比')

doc.save(OUTPUT)
print(f'Done: {OUTPUT}')
