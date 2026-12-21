"""
用 Word COM 生成第2.6节 — Word 自己渲染公式
"""
import os, time
import win32com.client

OUTPUT = r"D:\能源互联网综合实验\结项论文\第2.6节_电池老化模型.docx"

word = win32com.client.Dispatch("Word.Application")
word.Visible = False

doc = word.Documents.Add()

# 页面设置
sec = doc.Sections(1)
sec.PageSetup.TopMargin = word.CentimetersToPoints(2.54)
sec.PageSetup.BottomMargin = word.CentimetersToPoints(2.54)
sec.PageSetup.LeftMargin = word.CentimetersToPoints(3.18)
sec.PageSetup.RightMargin = word.CentimetersToPoints(3.18)

# ── 工具函数 ──

def end_rng():
    """返回文档末尾的空 Range"""
    return doc.Range(doc.Content.End - 1, doc.Content.End - 1)

def add_title(text):
    rng = end_rng()
    rng.Text = text
    rng.Font.Size = 14
    rng.Font.Name = '宋体'
    rng.ParagraphFormat.Alignment = 0  # Left
    rng.ParagraphFormat.SpaceBefore = 12
    rng.ParagraphFormat.SpaceAfter = 6
    rng.InsertParagraphAfter()

def add_display_eq(latex, eq_num=''):
    """插入 LaTeX 显示公式 + 编号"""
    rng = end_rng()
    rng.ParagraphFormat.Alignment = 1  # Center

    # Word 2017+ 支持 LaTeX 公式输入
    # 先切换到公式模式，输入 LaTeX，再 BuildUp
    om = doc.OMaths.Add(rng)
    rng.Text = latex

    # BuildUp 将 LaTeX 文本转换为专业公式
    try:
        om.BuildUp()
    except:
        pass

    # 编号
    rng = end_rng()
    rng.Text = f'    ({eq_num})'
    rng.Font.Size = 12
    rng.Font.Name = 'Times New Roman'
    rng.InsertParagraphAfter()

def add_body(text):
    """纯文本正文段落"""
    rng = end_rng()
    rng.Text = text
    rng.Font.Size = 12
    rng.Font.Name = '宋体'
    rng.ParagraphFormat.Alignment = 3  # Justify
    rng.ParagraphFormat.FirstLineIndent = word.CentimetersToPoints(0.74)  # 2字符
    rng.InsertParagraphAfter()

def add_mixed(segments):
    """混合文本+公式段落。segments: 'text' 或 ('EQ', 'latex')"""
    # 先创建段落
    rng = end_rng()
    rng.ParagraphFormat.Alignment = 3  # Justify
    rng.ParagraphFormat.FirstLineIndent = word.CentimetersToPoints(0.74)

    for seg in segments:
        if isinstance(seg, tuple) and seg[0] == 'EQ':
            latex = seg[1]
            om = doc.OMaths.Add(rng)
            rng.Text = latex
            try:
                om.BuildUp()
            except:
                pass
            rng = end_rng()
        else:
            rng.Text = str(seg)
            rng.Font.Size = 12
            rng.Font.Name = '宋体'
            rng = end_rng()

    rng.InsertParagraphAfter()

def add_caption(text):
    rng = end_rng()
    rng.Text = text
    rng.Font.Size = 10
    rng.Font.Name = '宋体'
    rng.ParagraphFormat.Alignment = 1  # Center
    rng.ParagraphFormat.SpaceBefore = 2
    rng.ParagraphFormat.SpaceAfter = 6
    rng.InsertParagraphAfter()

def make_3line_table(headers, rows):
    """创建三线表"""
    nrows = 1 + len(rows)
    ncols = len(headers)
    rng = end_rng()
    tbl = doc.Tables.Add(rng, nrows, ncols)

    # 表头
    for j, h in enumerate(headers):
        cell = tbl.Cell(1, j+1)
        cell.Range.Text = h
        cell.Range.Font.Size = 10
        cell.Range.Font.Name = '宋体'
        cell.Range.Font.Bold = True
        cell.Range.ParagraphFormat.Alignment = 1  # Center

    # 数据
    for i, row_data in enumerate(rows):
        for j, val in enumerate(row_data):
            cell = tbl.Cell(i+2, j+1)
            cell.Range.Text = str(val)
            cell.Range.Font.Size = 10
            cell.Range.Font.Name = 'Times New Roman'
            cell.Range.ParagraphFormat.Alignment = 1

    # 三线表边框
    tbl.Borders.Enable = False
    # 顶线 1.5pt
    tbl.Rows(1).Borders(-1).LineStyle = 1  # wdBorderTop
    tbl.Rows(1).Borders(-1).LineWidth = 12  # wdLineWidth150pt
    # 表头下线 0.75pt
    tbl.Rows(1).Borders(-3).LineStyle = 1
    tbl.Rows(1).Borders(-3).LineWidth = 6
    # 底线 1.5pt
    tbl.Rows(nrows).Borders(-3).LineStyle = 1
    tbl.Rows(nrows).Borders(-3).LineWidth = 12

    rng = end_rng()
    rng.InsertParagraphAfter()
    return tbl

# ═══════════════════════════════════════════
# LaTeX 公式
# ═══════════════════════════════════════════

# 显示公式
eq_21 = r"n_{\text{rep}}^e = \max\left(0,\left\lceil\frac{T_{\text{proj}}}{L_{\text{cal}}^e}\right\rceil-1\right)"
eq_22 = r"C_{\text{aging}} = \sum_{\text{ess}}\sum_{t} (P_c+P_d)\times\alpha_{\text{aging}}^e\times\Delta t"
eq_23 = r"L_{\text{dyn}}^e = \max\left\{0.5,\min\left(L_{\text{cal}}^e,L_{\text{cycle}}^e\right)\right\}"

# 内联公式：('EQ', latex_text)
L_cal = ('EQ', r'L_{\text{cal}}')
L_cal_e = ('EQ', r'L_{\text{cal}}^e')
T_proj = ('EQ', r'T_{\text{proj}}')
n_rep_e = ('EQ', r'n_{\text{rep}}^e')
P_cycle = ('EQ', r'P_{\text{cycle}}')
alpha_e = ('EQ', r'\alpha_{\text{aging}}^e')
C_aging = ('EQ', r'C_{\text{aging}}')
n_daily = ('EQ', r'n_{\text{daily}}')
E_usable = ('EQ', r'E_{\text{usable}}')
n_annual = ('EQ', r'n_{\text{annual}}')
L_cycle = ('EQ', r'L_{\text{cycle}}')
N_cycle = ('EQ', r'N_{\text{cycle}}')
L_dyn = ('EQ', r'L_{\text{dyn}}')
L_dyn_e = ('EQ', r'L_{\text{dyn}}^e')
e_var = ('EQ', r'e')
n_rep_max = ('EQ', r'n_{\text{rep}}^e=\max\{0,\lceil\frac{T_{\text{proj}}}{L_{\text{dyn}}^e}\rceil-1\}')
T_remain = ('EQ', r'T_{\text{remain}}=T_{\text{proj}}-n_{\text{rep}}^e\cdot L_{\text{dyn}}^e')

# ═══════════════════════════════════════════
# 正文
# ═══════════════════════════════════════════

add_title('2.6 储能电池老化模型')

# P1
add_mixed([
    '第2.4.3节的固定寿命模型以标称日历寿命', L_cal,
    '确定更换次数，未考虑运行强度的影响。本节在此基础上引入基于等效循环'
    '计数的动态寿命模型，通过内层线性吞吐量老化成本与外层循环寿命反馈实现双层联动。',
])

# P2
add_mixed([
    '在固定寿命模型中，储能设备', e_var, '在项目周期', T_proj,
    '内的更换次数', n_rep_e, '仅由', L_cal_e, '决定：',
])

add_display_eq(eq_21, '2-21')

add_mixed([
    '各储能标称寿命参数与固定模型更换次数见表2-7。内层LP引入统一循环惩罚',
    P_cycle, '=0.01元/kWh作为MILP→LP松弛后的防抖机制，其量级'
    '不足以反映真实的循环老化经济代价。',
])

make_3line_table(
    ['储能类型', 'LFP', 'VRB', 'H2', 'SC', 'FW'],
    [['L_cal (年)', '10', '15', '20', '20', '20'],
     ['N_cycle (次)', '3000', '12000', '5000', '100000', '200000'],
     ['固定模型 n_rep', '1', '1', '0', '0', '0']])
add_caption('表2-7  储能标称寿命参数与固定模型更换次数')

# P3
add_mixed([
    '动态寿命模型将统一惩罚替换为储能特异的线性吞吐量老化系数', alpha_e,
    '，构成内层循环老化边际成本：',
])

add_display_eq(eq_22, '2-22')

add_mixed([
    '式中', C_aging, '为单日循环老化成本，', alpha_e,
    '为每kWh吞吐量的老化经济代价，各储能取值见表2-8。'
    '功率型储能（SC、FW）的老化系数比LFP低1~2个数量级，因其'
    '循环寿命极高，高频浅充放对其经济寿命影响极小。',
])

make_3line_table(
    ['参数', 'LFP', 'VRB', 'H2', 'SC', 'FW'],
    [['N_cycle (次)', '3000', '12000', '5000', '100000', '200000'],
     ['α_aging (元/kWh)', '0.0002', '0.00005', '0.0001', '0.000005', '0.000003']])
add_caption('表2-8  五种储能线性吞吐量老化系数')

# P4
add_mixed([
    '外层LCC基于内层返回的放电量折算等效满循环次数：', n_daily,
    '=E_daily/', E_usable, '，年循环数', n_annual, '=', n_daily,
    '×365，循环寿命', L_cycle, '=', N_cycle, '/', n_annual,
    '。取日历老化与循环老化中先到极限者：',
])

add_display_eq(eq_23, '2-23')

add_mixed([
    '下界0.5年防止极端高频场景下', L_dyn, '趋近于零。动态更换次数',
    n_rep_max, '，残值按', T_remain, '线性折算。动态模型揭示了'
    '使用强度×寿命、容量×寿命、储能×电网三组权衡，局限在于线性吞吐量假设'
    '未区分DOD影响且未计入温度效应，后续可引入雨流计数法和Arrhenius模型完善。',
])

make_3line_table(
    ['对比维度', '固定寿命模型', '动态寿命模型'],
    [['寿命决定因素', '仅日历寿命 L_cal', 'min(L_cal, L_cycle)'],
     ['更换次数', '预先确定，与调度无关', '由内层放电量动态决定'],
     ['内外层信息流', '单向：容量→调度→成本', '双向：新增放电量→老化反馈'],
     ['关键揭示', '储能的经济最优容量', '使用强度×寿命×容量的三元权衡']])
add_caption('表2-9  固定寿命模型与动态寿命模型的对比')

# 保存
doc.SaveAs(OUTPUT)
doc.Close()
word.Quit()
print(f"Done: {OUTPUT}")
