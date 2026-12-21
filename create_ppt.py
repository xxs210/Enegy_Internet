#!/usr/bin/env python3
"""生成学术汇报PPT: 交直流混合微电网储能容量优化配置"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import os

# ===== Color Palette: Ocean Gradient =====
DEEP_BLUE = RGBColor(0x06, 0x5A, 0x82)
TEAL = RGBColor(0x1C, 0x72, 0x93)
MIDNIGHT = RGBColor(0x21, 0x29, 0x5C)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
OFF_WHITE = RGBColor(0xF2, 0xF5, 0xF8)
DARK_TEXT = RGBColor(0x1A, 0x1A, 0x2E)
GRAY_TEXT = RGBColor(0x64, 0x74, 0x8B)
ACCENT_GREEN = RGBColor(0x0D, 0x94, 0x88)
ACCENT_CORAL = RGBColor(0xF9, 0x61, 0x67)
LIGHT_BLUE = RGBColor(0xCA, 0xDC, 0xFC)
VERY_LIGHT = RGBColor(0xE8, 0xEC, 0xF1)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

W = prs.slide_width
H = prs.slide_height

# ===== Helper Functions =====
def add_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color

def add_textbox(slide, left, top, width, height, text, font_size=18,
                color=DARK_TEXT, bold=False, font_name='Microsoft YaHei',
                alignment=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    p.font.bold = bold
    p.font.name = font_name
    p.alignment = alignment
    return txBox

def add_rich_text(slide, left, top, width, height, runs_list,
                  alignment=PP_ALIGN.LEFT, line_spacing=1.2):
    """runs_list: list of (text, font_size, bold, color)"""
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    for i, run_info in enumerate(runs_list):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        text, font_size, bold, color = run_info[:4]
        font_name = run_info[4] if len(run_info) > 4 else 'Microsoft YaHei'
        p.text = text
        p.font.size = Pt(font_size)
        p.font.color.rgb = color
        p.font.bold = bold
        p.font.name = font_name
        p.alignment = alignment
        p.space_after = Pt(line_spacing * font_size - font_size)
    return txBox

def add_bullet_list(slide, left, top, width, height, items, font_size=14, color=DARK_TEXT):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = item
        p.font.size = Pt(font_size)
        p.font.color.rgb = color
        p.font.name = 'Microsoft YaHei'
        p.level = 0
        p.space_after = Pt(6)
        # bullet character
        pPr = p._pPr
        if pPr is None:
            from pptx.oxml.ns import qn
            pPr = p._p.get_or_add_pPr()
        from pptx.oxml.ns import qn
        buChar = pPr.makeelement(qn('a:buChar'), {'char': '▪'})
        # remove existing buChar if any
        for existing in pPr.findall(qn('a:buChar')):
            pPr.remove(existing)
        pPr.append(buChar)
    return txBox

def add_slide_number(slide, num, total=16):
    add_textbox(slide, W - Inches(1.2), H - Inches(0.5), Inches(1), Inches(0.4),
                f'{num}/{total}', font_size=10, color=GRAY_TEXT, alignment=PP_ALIGN.RIGHT)

def add_section_header(slide, title, subtitle=None):
    # Top accent line
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), W, Inches(0.05))
    shape.fill.solid()
    shape.fill.fore_color.rgb = TEAL
    shape.line.fill.background()

    # Title
    add_textbox(slide, Inches(0.8), Inches(0.3), Inches(11.5), Inches(0.7),
                title, font_size=32, color=DEEP_BLUE, bold=True)

    if subtitle:
        add_textbox(slide, Inches(0.8), Inches(0.9), Inches(11.5), Inches(0.4),
                    subtitle, font_size=14, color=GRAY_TEXT)

def add_sidebar(slide):
    """Add a dark sidebar on the left"""
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.15), H)
    shape.fill.solid()
    shape.fill.fore_color.rgb = DEEP_BLUE
    shape.line.fill.background()

def add_accent_box(slide, left, top, width, height, color=TEAL):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape

# ============================================================
# SLIDE 1: TITLE SLIDE
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
add_bg(slide, MIDNIGHT)

# Large decorative shape
shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), W, Inches(0.08))
shape.fill.solid(); shape.fill.fore_color.rgb = TEAL; shape.line.fill.background()

# Decorative bar
shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), H - Inches(0.08), W, Inches(0.08))
shape.fill.solid(); shape.fill.fore_color.rgb = TEAL; shape.line.fill.background()

title_text = '交直流混合微电网\n储能容量优化配置'
add_textbox(slide, Inches(1.2), Inches(1.5), Inches(11), Inches(2.2),
            title_text, font_size=44, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)

subtitle = '基于双层优化与多聚类方法的对比研究'
add_textbox(slide, Inches(1.2), Inches(3.8), Inches(11), Inches(0.6),
            subtitle, font_size=22, color=RGBColor(0xCA, 0xDC, 0xFC), alignment=PP_ALIGN.CENTER)

info_text = '黑龙江大庆 · 交直流混合微电网 · 5种储能 · GA/PSO/DE · 碳约束 · 老化模型'
add_textbox(slide, Inches(1.2), Inches(4.6), Inches(11), Inches(0.5),
            info_text, font_size=14, color=GRAY_TEXT, alignment=PP_ALIGN.CENTER)

# Decorative line
shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.5), Inches(5.3), Inches(2.3), Inches(0.03))
shape.fill.solid(); shape.fill.fore_color.rgb = TEAL; shape.line.fill.background()

add_textbox(slide, Inches(1.2), Inches(5.7), Inches(11), Inches(0.4),
            '答辩汇报', font_size=16, color=RGBColor(0x9C, 0xB4, 0xD0), alignment=PP_ALIGN.CENTER)


# ============================================================
# SLIDE 2: 目录
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, WHITE)
add_section_header(slide, '目录', '汇报结构总览')

toc_items = [
    ('01', '研究背景与问题定义', '黑龙江大庆 · 5种储能 · LCC+LER'),
    ('02', '系统架构', '交直流混合微电网拓扑设计'),
    ('03', '方法论核心', '双层优化框架 (GA/PSO/DE + LP)'),
    ('04', '数据预处理', 'Z-score清洗 · 三种聚类方法对比'),
    ('05', '约束模型与演进', 'v1→v2→v3 四阶段演进'),
    ('06', '碳排放与老化模型', '碳预算 · 碳税 · 动态寿命'),
    ('07', '多算法与跨区域验证', 'GA/PSO/DE · 4种气候区域'),
    ('08', '核心结论与展望', '储能选型建议 · 可拓展方向'),
]

for i, (num, title, desc) in enumerate(toc_items):
    y = Inches(1.5) + Inches(0.65) * i
    # Number circle
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(1.2), y + Inches(0.05), Inches(0.45), Inches(0.45))
    shape.fill.solid(); shape.fill.fore_color.rgb = DEEP_BLUE if i < 7 else ACCENT_CORAL
    shape.line.fill.background()
    tf = shape.text_frame; tf.word_wrap = False
    p = tf.paragraphs[0]; p.text = num; p.font.size = Pt(12)
    p.font.color.rgb = WHITE; p.font.bold = True; p.font.name = 'Arial'
    p.alignment = PP_ALIGN.CENTER; tf.paragraphs[0].space_before = Pt(0)

    add_textbox(slide, Inches(1.9), y, Inches(3), Inches(0.35),
                title, font_size=16, color=DARK_TEXT, bold=True)
    add_textbox(slide, Inches(1.9), y + Inches(0.3), Inches(8), Inches(0.3),
                desc, font_size=11, color=GRAY_TEXT)

add_slide_number(slide, 2)


# ============================================================
# SLIDE 3: 研究背景与问题定义
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, WHITE)
add_section_header(slide, '1. 研究背景与问题定义')

# Left column
add_textbox(slide, Inches(0.8), Inches(1.4), Inches(5.5), Inches(0.4),
            '核心问题', font_size=20, color=DEEP_BLUE, bold=True)

add_bullet_list(slide, Inches(0.8), Inches(1.9), Inches(5.5), Inches(2.5), [
    '光伏发电具有间歇性、波动性和随机性',
    '单一储能无法应对毫秒级到跨季节的所有波动',
    '在保证供电可靠性的前提下最小化全寿命周期成本',
    '黑龙江省大庆地区实际数据驱动',
], font_size=14, color=DARK_TEXT)

add_textbox(slide, Inches(0.8), Inches(4.2), Inches(5.5), Inches(0.4),
            '量化指标', font_size=20, color=DEEP_BLUE, bold=True)

# Two indicator boxes
for i, (label, value, desc) in enumerate([
    ('LCC', '全寿命周期成本', '投资+运维+更换-残值+运行'),
    ('LER', '失电率 ≤ 1%', '失电量 / 总需求电量'),
]):
    x = Inches(0.8) + Inches(2.8) * i
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(4.7), Inches(2.5), Inches(1.2))
    shape.fill.solid(); shape.fill.fore_color.rgb = OFF_WHITE; shape.line.fill.background()
    add_textbox(slide, x + Inches(0.15), Inches(4.8), Inches(2.2), Inches(0.4),
                label, font_size=22, color=DEEP_BLUE, bold=True, alignment=PP_ALIGN.CENTER)
    add_textbox(slide, x + Inches(0.15), Inches(5.2), Inches(2.2), Inches(0.5),
                value + '\n' + desc, font_size=11, color=GRAY_TEXT, alignment=PP_ALIGN.CENTER)

# Right column: 5 storage types table
add_textbox(slide, Inches(7), Inches(1.4), Inches(5.5), Inches(0.4),
            '5种储能技术选型', font_size=20, color=DEEP_BLUE, bold=True)

table_data = [
    ['储能类型', '定位', '母线', '成本(元/kWh)'],
    ['LFP锂电池', '主力能量管理', '直流', '850'],
    ['VRB钒液流', '长时调峰', '直流', '3,800'],
    ['H2燃料电池', '跨日/跨季平衡', '直流', '5,000'],
    ['超级电容(SC)', '毫秒级频率调控', '交流', '10,000'],
    ['飞轮储能(FW)', '秒级功率支撑', '交流', '8,000'],
]

table = slide.shapes.add_table(len(table_data), 4, Inches(7), Inches(1.9), Inches(5.5), Inches(3.8)).table
table.columns[0].width = Inches(1.5)
table.columns[1].width = Inches(1.5)
table.columns[2].width = Inches(0.9)
table.columns[3].width = Inches(1.6)

for r, row_data in enumerate(table_data):
    for c, cell_text in enumerate(row_data):
        cell = table.cell(r, c)
        cell.text = cell_text
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(12) if r > 0 else Pt(11)
            p.font.name = 'Microsoft YaHei'
            p.font.bold = (r == 0)
            p.font.color.rgb = WHITE if r == 0 else DARK_TEXT
            p.alignment = PP_ALIGN.CENTER
        if r == 0:
            cell.fill.solid()
            cell.fill.fore_color.rgb = DEEP_BLUE
        elif r > 0:
            cell.fill.solid()
            cell.fill.fore_color.rgb = OFF_WHITE if r % 2 == 0 else WHITE

add_textbox(slide, Inches(7), Inches(5.9), Inches(5.5), Inches(0.8),
            '设计原则: 能量型接直流母线(减少AC/DC转换)\n功率型接交流母线(靠近负载快速响应)',
            font_size=12, color=GRAY_TEXT)
add_slide_number(slide, 3)


# ============================================================
# SLIDE 4: 系统架构
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, WHITE)
add_section_header(slide, '2. 系统架构：交直流混合微电网拓扑')

# Topology diagram (text-based)
add_textbox(slide, Inches(0.8), Inches(1.4), Inches(5.5), Inches(0.4),
            '拓扑结构', font_size=20, color=DEEP_BLUE, bold=True)

# DC Bus box
dc_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.5), Inches(2.0), Inches(4.5), Inches(2.5))
dc_box.fill.solid(); dc_box.fill.fore_color.rgb = RGBColor(0xE3, 0xF2, 0xFD)
dc_box.line.color.rgb = DEEP_BLUE; dc_box.line.width = Pt(1.5)
add_textbox(slide, Inches(1.5), Inches(2.0), Inches(4.5), Inches(0.35),
            '直流母线 (DC Bus)', font_size=14, color=DEEP_BLUE, bold=True, alignment=PP_ALIGN.CENTER)

# DC side components
for i, (name, label) in enumerate([('光伏阵列\n(PV)', '发电'), ('LFP电池\n(能量型)', '储能'),
                                    ('VRB电池\n(能量型)', '储能'), ('H2燃料电池\n(长时型)', '储能')]):
    x = Inches(1.7) + Inches(1.05) * i
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(3.1), Inches(0.95), Inches(1.0))
    shape.fill.solid(); shape.fill.fore_color.rgb = WHITE; shape.line.color.rgb = TEAL
    add_textbox(slide, x, Inches(3.25), Inches(0.95), Inches(0.75),
                name, font_size=9, color=DARK_TEXT, bold=True, alignment=PP_ALIGN.CENTER)

# AC Bus box
ac_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.5), Inches(5.0), Inches(4.5), Inches(2.0))
ac_box.fill.solid(); ac_box.fill.fore_color.rgb = RGBColor(0xFD, 0xF2, 0xE9)
ac_box.line.color.rgb = ACCENT_CORAL; ac_box.line.width = Pt(1.5)
add_textbox(slide, Inches(1.5), Inches(5.0), Inches(4.5), Inches(0.35),
            '交流母线 (AC Bus)', font_size=14, color=ACCENT_CORAL, bold=True, alignment=PP_ALIGN.CENTER)

# AC side components
for i, (name, label) in enumerate([('超级电容\n(功率型)', '毫秒级'), ('飞轮储能\n(功率型)', '秒级'), ('负载', '用电')]):
    x = Inches(1.7) + Inches(1.55) * i
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(5.6), Inches(1.35), Inches(1.0))
    shape.fill.solid(); shape.fill.fore_color.rgb = WHITE; shape.line.color.rgb = ACCENT_CORAL
    add_textbox(slide, x, Inches(5.75), Inches(1.35), Inches(0.75),
                name, font_size=9, color=DARK_TEXT, bold=True, alignment=PP_ALIGN.CENTER)

# Right column: explanation
add_textbox(slide, Inches(7), Inches(1.4), Inches(5.5), Inches(0.4),
            '设计原理', font_size=20, color=DEEP_BLUE, bold=True)

add_bullet_list(slide, Inches(7), Inches(1.9), Inches(5.5), Inches(2.5), [
    '直流侧: 光伏天然输出直流电，LFP/VRB/H2\n　以直流方式工作，省去多次转换环节',
    '交流侧: SC/FW需要快速响应负载侧功率波动\n　交流母线直接对接负载，响应路径最短',
    'DC/AC变换器连接两侧，负责功率双向调度',
    '主电网连接交流侧，提供供电兜底保障',
], font_size=13, color=DARK_TEXT)

add_textbox(slide, Inches(7), Inches(4.6), Inches(5.5), Inches(0.4),
            '核心参数', font_size=20, color=DEEP_BLUE, bold=True)

params_data = [
    ['参数', 'LFP', 'VRB', 'H2', 'SC', 'FW'],
    ['效率', '90%', '80%', '60/50%', '95%', '90%'],
    ['寿命', '10年', '15年', '20年', '20年', '20年'],
    ['C-rate', '0.5', '0.2', '0.1', '10', '5'],
    ['SOC范围', '20-90%', '10-95%', '5-98%', '1-99%', '10-90%'],
]
table = slide.shapes.add_table(5, 6, Inches(7), Inches(5.1), Inches(5.5), Inches(2.0)).table
for r, row_data in enumerate(params_data):
    for c, cell_text in enumerate(row_data):
        cell = table.cell(r, c)
        cell.text = cell_text
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(10)
            p.font.name = 'Microsoft YaHei'
            p.font.bold = (r == 0)
            p.font.color.rgb = WHITE if r == 0 else DARK_TEXT
            p.alignment = PP_ALIGN.CENTER
        if r == 0:
            cell.fill.solid(); cell.fill.fore_color.rgb = DEEP_BLUE
        else:
            cell.fill.solid()
            cell.fill.fore_color.rgb = OFF_WHITE if r % 2 == 0 else WHITE

add_slide_number(slide, 4)


# ============================================================
# SLIDE 5: 方法论核心 - 双层优化框架
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, WHITE)
add_section_header(slide, '3. 方法论核心：双层优化框架')

# Outer box
outer = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.5), Inches(5.8), Inches(5.5))
outer.fill.solid(); outer.fill.fore_color.rgb = RGBColor(0xE3, 0xF2, 0xFD)
outer.line.color.rgb = DEEP_BLUE; outer.line.width = Pt(2)

add_textbox(slide, Inches(0.8), Inches(1.5), Inches(5.8), Inches(0.45),
            '外层: 启发式算法 (GA / PSO / DE)', font_size=16, color=DEEP_BLUE, bold=True, alignment=PP_ALIGN.CENTER)

add_bullet_list(slide, Inches(1.1), Inches(2.1), Inches(5.2), Inches(0.8), [
    '决策变量: 11维 [E_LFP...E_FW, P_LFP...P_FW, P_grid]',
    '目标: min LCC + LER惩罚函数',
], font_size=12, color=DARK_TEXT)

# Arrow
add_textbox(slide, Inches(2.5), Inches(2.95), Inches(2.5), Inches(0.35),
            '▼ 给定容量 → 调用内层 ▼', font_size=11, color=TEAL, bold=True, alignment=PP_ALIGN.CENTER)

# Inner box
inner = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.1), Inches(3.2), Inches(5.2), Inches(3.3))
inner.fill.solid(); inner.fill.fore_color.rgb = WHITE
inner.line.color.rgb = TEAL; inner.line.width = Pt(1.5)

add_textbox(slide, Inches(1.1), Inches(3.2), Inches(5.2), Inches(0.4),
            '内层: 线性规划 (LP / GLPK → HiGHS)', font_size=16, color=TEAL, bold=True, alignment=PP_ALIGN.CENTER)

add_bullet_list(slide, Inches(1.4), Inches(3.7), Inches(4.6), Inches(2.5), [
    '决策变量: ~1824个 (5储能×3×96 + 4系统×96)',
    '充放电功率、SOC、购售电、失电、弃光',
    '7组约束: 功率平衡·SOC更新·C-rate·边界',
    '目标: min 日运行成本(购电-售电+惩罚)',
    '返回: 运行成本、LER、碳排放量',
    '求解器: Pyomo/GLPK → scipy HiGHS (2s超时)',
], font_size=11, color=DARK_TEXT)

# Right column
add_textbox(slide, Inches(7.2), Inches(1.5), Inches(5.5), Inches(0.4),
            '为什么分两层？', font_size=20, color=DEEP_BLUE, bold=True)

add_bullet_list(slide, Inches(7.2), Inches(2.0), Inches(5.5), Inches(3.0), [
    '单层求解需同时优化70万+时间步的所有变量\n→ 计算不可行',
    '外层(规划): 非凸、非线性 → 需启发式全局搜索',
    '内层(运行): 给定容量后约束全部线性\n→ LP精确求解(<0.05s/次)',
    '"外层搜索 + 内层精确" = 全局最优 + 局部保证',
], font_size=13, color=DARK_TEXT)

# TOU pricing table
add_textbox(slide, Inches(7.2), Inches(4.8), Inches(5.5), Inches(0.4),
            'TOU分时电价 (元/kWh)', font_size=16, color=DEEP_BLUE, bold=True)

tou_data = [
    ['时段', '23:00-07:00', '07:00-10:00', '10:00-15:00', '15:00-18:00', '18:00-21:00'],
    ['类型', '谷时', '平时', '峰时', '平时', '尖峰'],
    ['购电价', '0.35', '0.70', '1.20', '0.70', '1.50'],
]
table = slide.shapes.add_table(3, 6, Inches(7.2), Inches(5.3), Inches(5.5), Inches(1.5)).table
for r, row_data in enumerate(tou_data):
    for c, cell_text in enumerate(row_data):
        cell = table.cell(r, c)
        cell.text = cell_text
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(10)
            p.font.name = 'Microsoft YaHei'
            p.font.bold = (r == 0)
            p.font.color.rgb = WHITE if r == 0 else DARK_TEXT
            p.alignment = PP_ALIGN.CENTER
        cell.fill.solid()
        if r == 0:
            cell.fill.fore_color.rgb = DEEP_BLUE
        elif r == 2:
            cell.fill.fore_color.rgb = RGBColor(0xFF, 0xEB, 0xEE) if float({'0.35': 'a', '0.70': 'b', '1.20': 'c', '1.50': 'd'}.get(cell_text, '')) in ('c', 'd') else OFF_WHITE

add_textbox(slide, Inches(7.2), Inches(6.9), Inches(5.5), Inches(0.3),
            '售电价固定0.30元/kWh (低于谷时0.35 → 防套利)', font_size=11, color=GRAY_TEXT)

add_slide_number(slide, 5)


# ============================================================
# SLIDE 6: 数据预处理
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, WHITE)
add_section_header(slide, '4. 数据预处理：场景削减', '365天 → 3~4个典型日 (Z-score清洗 → 8维特征 → PCA → 聚类)')

# Process steps
steps = ['原始\n365天×96点', 'Z-score\n清洗', '8维特征\n提取', 'PCA\n→3维', '聚类\n典型日']
for i, step_text in enumerate(steps):
    x = Inches(0.8) + Inches(2.4) * i
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(1.4), Inches(2.0), Inches(0.8))
    shape.fill.solid(); shape.fill.fore_color.rgb = TEAL if i < 4 else ACCENT_GREEN; shape.line.fill.background()
    add_textbox(slide, x, Inches(1.5), Inches(2.0), Inches(0.6),
                step_text, font_size=12, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)
    if i < 4:
        add_textbox(slide, x + Inches(2.0), Inches(1.55), Inches(0.4), Inches(0.4),
                    '→', font_size=20, color=TEAL, bold=True)

# Z-score explanation
add_textbox(slide, Inches(0.8), Inches(2.5), Inches(6), Inches(0.35),
            'Z-score清洗 vs 3σ方法 (v1→v2的关键改进)', font_size=16, color=DEEP_BLUE, bold=True)

add_bullet_list(slide, Inches(0.8), Inches(2.9), Inches(6), Inches(1.8), [
    '3σ (v1): 删除日总出力偏离均值>3σ的整天→ 阴雨天被整体删除',
    'Z-score (v2): 逐时间点检测|Z|>4异常→ 仅修传感器故障，保留极端天气',
    '夜间噪声(18-06点): Z>4 → 置零 (传感器暗电流)',
    '白天尖峰: Z>4 → 线性插值 (传感器瞬时故障)',
    '孤立零出力日: 前后天>500kWh → 移除; 否则保留(连续阴雨)',
], font_size=11, color=DARK_TEXT)

# Three clustering methods comparison
add_textbox(slide, Inches(7.2), Inches(2.5), Inches(5.5), Inches(0.35),
            '三种聚类方法对比', font_size=16, color=DEEP_BLUE, bold=True)

clust_data = [
    ['方法', '原理', '权重分布', '特点'],
    ['K-means', '质心最小化 WCSS', '28%/39%/33%', '均衡、鲁棒'],
    ['层次聚类', 'Ward链接 自底向上合并', '30%/0.3%/70%', '极度集中'],
    ['DBSCAN', '密度连接 + 噪声识别', '0.8%/0.8%/0.8%/97.6%', '能识别极端天气'],
]
table = slide.shapes.add_table(4, 4, Inches(7.2), Inches(3.0), Inches(5.5), Inches(2.2)).table
table.columns[0].width = Inches(1.2)
table.columns[1].width = Inches(1.8)
table.columns[2].width = Inches(1.5)
table.columns[3].width = Inches(1.0)
for r, row_data in enumerate(clust_data):
    for c, cell_text in enumerate(row_data):
        cell = table.cell(r, c); cell.text = cell_text
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(9); p.font.name = 'Microsoft YaHei'
            p.font.bold = (r == 0)
            p.font.color.rgb = WHITE if r == 0 else DARK_TEXT
            p.alignment = PP_ALIGN.CENTER
        cell.fill.solid()
        cell.fill.fore_color.rgb = DEEP_BLUE if r == 0 else (OFF_WHITE if r % 2 == 0 else WHITE)

# Key insight box
insight = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.2), Inches(5.4), Inches(5.5), Inches(1.5))
insight.fill.solid(); insight.fill.fore_color.rgb = RGBColor(0xE0, 0xF2, 0xF1)
insight.line.color.rgb = ACCENT_GREEN; insight.line.width = Pt(1)

add_textbox(slide, Inches(7.4), Inches(5.5), Inches(5.1), Inches(0.3),
            '💡 核心发现: 权重分布决定一切', font_size=13, color=DEEP_BLUE, bold=True)
add_bullet_list(slide, Inches(7.4), Inches(5.85), Inches(5.1), Inches(0.9), [
    '权重均衡 → LCC高但安全 (K-means)',
    '权重集中 → LCC低但极端日风险大 (层次/DBSCAN)',
    'DBSCAN悖论: 识别了极端天气但给0.8%权重',
], font_size=11, color=DARK_TEXT)

add_slide_number(slide, 6)


# ============================================================
# SLIDE 7: 内层模型 - 约束条件
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, WHITE)
add_section_header(slide, '5. 内层模型：约束条件详解', 'LP模型: 7类变量 × 7组约束 × 1个目标函数')

# Constraint cards (2x3 grid)
constraints = [
    ('①② 功率上限', 'P_charge ≤ P_rated\nP_charge ≤ E × C-rate_max\n防止小容量大功率', DEEP_BLUE),
    ('③④ SOC约束', 'SOC(t) = SOC(t-1) + η·P_ch·dt - P_dis/η·dt\nSOC_min ≤ SOC ≤ SOC_max', TEAL),
    ('⑤ 功率平衡', 'PV + Σ(P_dis-P_ch) + Grid_buy - Grid_sell\n+ Shortage = Load + Curtailment', MIDNIGHT),
    ('⑥⑦ 电网交互', 'P_grid_buy ≤ P_grid_max\nP_grid_sell ≤ P_grid_max\nTOU分时电价 6时段', ACCENT_CORAL),
    ('⑧ 碳排放(v3)', 'Σ P_grid_buy·Δt·0.785 ≤ CB_daily\n碳税: 0.05元/kgCO2', ACCENT_GREEN),
    ('⑨ 老化成本(v3)', 'C_aging = Σ(P_ch + P_dis)·α·Δt\nα_LFP=0.0002 · α_SC=0.000005', RGBColor(0x7C, 0x3A, 0xED)),
]

for i, (title, desc, color) in enumerate(constraints):
    row = i // 3; col = i % 3
    x = Inches(0.8) + Inches(4.1) * col
    y = Inches(1.4) + Inches(2.9) * row

    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, Inches(3.8), Inches(2.6))
    shape.fill.solid(); shape.fill.fore_color.rgb = WHITE
    shape.line.color.rgb = color; shape.line.width = Pt(1.5)

    # Color accent bar on top
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, Inches(3.8), Inches(0.06))
    bar.fill.solid(); bar.fill.fore_color.rgb = color; bar.line.fill.background()

    add_textbox(slide, x + Inches(0.2), y + Inches(0.15), Inches(3.4), Inches(0.35),
                title, font_size=14, color=color, bold=True)
    add_textbox(slide, x + Inches(0.2), y + Inches(0.6), Inches(3.4), Inches(1.8),
                desc, font_size=11, color=DARK_TEXT)

# Bottom: key insight about MILP→LP relaxation
add_textbox(slide, Inches(0.8), Inches(7.0), Inches(12), Inches(0.3),
            '关键工程优化: MILP→LP松弛 — 0-1充放电互斥变量松弛为[0,1]连续变量 → 速度↑10倍+，结果差异<1%（效率<1自然避免同时充放）',
            font_size=11, color=GRAY_TEXT)

add_slide_number(slide, 7)


# ============================================================
# SLIDE 8: 外层模型
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, WHITE)
add_section_header(slide, '6. 外层模型：GA/PSO/DE 进化搜索',
                   '11维决策向量 [E×5, P×5, Grid] → 调用内层LP → 加权LCC')

# GA Flow
for i, (step_name, desc, color) in enumerate([
    ('1.评估', '解码个体 → 调用内层LP\n计算LCC+惩罚', DEEP_BLUE),
    ('2.选择', '锦标赛选择\ntournament size=3', TEAL),
    ('3.交叉', 'Blend交叉 α=0.5\n概率0.7', MIDNIGHT),
    ('4.变异', '高斯变异\nσ=10%范围, 概率0.3', ACCENT_CORAL),
    ('精英', '保留最优2个体\n保证单调不退化', ACCENT_GREEN),
]):
    x = Inches(0.8) + Inches(2.5) * i
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(1.4), Inches(2.2), Inches(1.5))
    shape.fill.solid(); shape.fill.fore_color.rgb = color; shape.line.fill.background()
    add_textbox(slide, x, Inches(1.45), Inches(2.2), Inches(0.4),
                step_name, font_size=14, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)
    add_textbox(slide, x + Inches(0.1), Inches(1.85), Inches(2.0), Inches(1.0),
                desc, font_size=10, color=WHITE, alignment=PP_ALIGN.CENTER)
    if i < 4:
        add_textbox(slide, x + Inches(2.2), Inches(1.8), Inches(0.3), Inches(0.3),
                    '→', font_size=16, color=ACCENT_CORAL, bold=True)

# GA params
add_textbox(slide, Inches(0.8), Inches(3.2), Inches(6), Inches(0.35),
            'GA参数配置', font_size=16, color=DEEP_BLUE, bold=True)

ga_params = [
    ['种群大小', '30-40'],
    ['迭代代数', '25-30'],
    ['交叉概率', '0.7'],
    ['变异概率', '0.3 (indpb=0.2)'],
    ['精英数', '2'],
    ['LP超时', '2-10s'],
]
for i, (param, value) in enumerate(ga_params):
    x = Inches(0.8) + Inches(2.2) * (i % 3)
    y = Inches(3.6) + Inches(0.4) * (i // 3)
    add_textbox(slide, x, y, Inches(1.0), Inches(0.3), param, font_size=11, color=GRAY_TEXT, bold=True)
    add_textbox(slide, x + Inches(1.0), y, Inches(1.0), Inches(0.3), value, font_size=11, color=DEEP_BLUE, bold=True)

# LER penalty
add_textbox(slide, Inches(0.8), Inches(4.6), Inches(6), Inches(0.35),
            'LER惩罚函数设计', font_size=16, color=DEEP_BLUE, bold=True)

penalty = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(5.0), Inches(5.8), Inches(1.8))
penalty.fill.solid(); penalty.fill.fore_color.rgb = OFF_WHITE; penalty.line.color.rgb = ACCENT_CORAL

add_bullet_list(slide, Inches(1.1), Inches(5.15), Inches(5.2), Inches(1.5), [
    'LCC_penalized = LCC + 1e8 + 5e7×(LER-0.01)  (if LER>1%)',
    '惩罚基数1e8 > 零储能LCC ≈1.6亿 → 不可行解被淘汰',
    '校准经验: 1e6太小(选零储能60万<296万) → 1e8合适',
], font_size=11, color=DARK_TEXT)

# Right side: Three algorithm comparison
add_textbox(slide, Inches(7.2), Inches(1.4), Inches(5.5), Inches(0.35),
            '三种算法对比', font_size=16, color=DEEP_BLUE, bold=True)

algo_data = [
    ['算法', '原理', '平均LCC(万)', '特点'],
    ['GA', '选择→交叉→变异', '504', '收敛快、稳定'],
    ['PSO', '粒子跟踪pbest/gbest', '515', '全局搜索最强'],
    ['DE', '差分向量变异', '596', '表现最差'],
]
table = slide.shapes.add_table(4, 4, Inches(7.2), Inches(1.9), Inches(5.5), Inches(1.8)).table
for r, row_data in enumerate(algo_data):
    for c, cell_text in enumerate(row_data):
        cell = table.cell(r, c); cell.text = cell_text
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(11); p.font.name = 'Microsoft YaHei'
            p.font.bold = (r == 0)
            p.font.color.rgb = WHITE if r == 0 else DARK_TEXT
            p.alignment = PP_ALIGN.CENTER
        cell.fill.solid()
        cell.fill.fore_color.rgb = DEEP_BLUE if r == 0 else (OFF_WHITE if r % 2 == 0 else WHITE)

add_textbox(slide, Inches(7.2), Inches(4.0), Inches(5.5), Inches(0.35),
            '全局最优解', font_size=16, color=DEEP_BLUE, bold=True)

best = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.2), Inches(4.4), Inches(5.5), Inches(1.2))
best.fill.solid(); best.fill.fore_color.rgb = RGBColor(0xE0, 0xF2, 0xF1)
best.line.color.rgb = ACCENT_GREEN

add_textbox(slide, Inches(7.4), Inches(4.5), Inches(5.1), Inches(0.3),
            'PSO + Hierarchical → LCC = 412.91万元', font_size=14, color=DEEP_BLUE, bold=True)
add_bullet_list(slide, Inches(7.4), Inches(4.85), Inches(5.1), Inches(0.6), [
    'LFP: E=1235kWh, P=141kW',
    '电网: P=276kW | 其他储能几乎不配置',
], font_size=11, color=DARK_TEXT)

add_slide_number(slide, 8)


# ============================================================
# SLIDE 9: 研究演进 v1→v2→v3
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, WHITE)
add_section_header(slide, '7. 研究演进：v1 → v2 → v3 四阶段', '从基线实验到完整系统，每阶段由真实问题驱动')

phases = [
    ('v1 基线', '3σ清洗\nK-means\nGA+Pyomo/GLPK\n基础约束', 'LCC=524万\nLER=1.00%\nLFP主导', DEEP_BLUE),
    ('v2 数据方法', 'Z-score清洗\n三种聚类对比\n同一优化模型', '权重决定LCC\nK-means稳健\n层次LCC最低', TEAL),
    ('v3 Phase 1', '电网购售电\nTOU分时电价\n电网投资成本', 'LCC↓36%\nLER→0%\nLFP↓60%', ACCENT_GREEN),
    ('v3 Phase 2-4', '碳排放约束\n电池老化模型\n多算法验证\n压力测试', '动态寿命LCC↑20%\n全局最优412.9万\n所有区域LER=0%', ACCENT_CORAL),
]

for i, (title, method, result, color) in enumerate(phases):
    x = Inches(0.5) + Inches(3.15) * i
    y = Inches(1.4)

    # Phase box
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, Inches(2.9), Inches(2.1))
    shape.fill.solid(); shape.fill.fore_color.rgb = color; shape.line.fill.background()
    add_textbox(slide, x, Inches(1.45), Inches(2.9), Inches(0.4),
                title, font_size=18, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)

    # Method box
    meth = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(3.6), Inches(2.9), Inches(2.0))
    meth.fill.solid(); meth.fill.fore_color.rgb = OFF_WHITE; meth.line.color.rgb = color; meth.line.width = Pt(1)
    add_textbox(slide, x + Inches(0.15), Inches(3.7), Inches(2.6), Inches(1.0),
                method, font_size=11, color=DARK_TEXT)

    # Result box
    res = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(5.7), Inches(2.9), Inches(1.3))
    res.fill.solid(); res.fill.fore_color.rgb = RGBColor(0xE0, 0xF2, 0xF1)
    res.line.color.rgb = ACCENT_GREEN; res.line.width = Pt(1)
    add_textbox(slide, x + Inches(0.15), Inches(5.8), Inches(2.6), Inches(1.1),
                result, font_size=10, color=DARK_TEXT)

    # Down arrow (except last)
    if i < 3:
        add_textbox(slide, x + Inches(2.9), Inches(2.0), Inches(0.25), Inches(0.3),
                    '▸', font_size=20, color=GRAY_TEXT, bold=True)

add_slide_number(slide, 9)


# ============================================================
# SLIDE 10: 碳排放与老化模型
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, WHITE)
add_section_header(slide, '8. 碳排放约束与电池老化模型', 'v3核心新增: 碳预算+碳税+动态寿命')

# Left: Carbon
add_textbox(slide, Inches(0.8), Inches(1.4), Inches(5.5), Inches(0.35),
            '碳排放约束', font_size=18, color=DEEP_BLUE, bold=True)

add_bullet_list(slide, Inches(0.8), Inches(1.8), Inches(5.5), Inches(2.2), [
    '日碳预算: Σ P_buy·0.25h·0.785kgCO2/kWh ≤ CB',
    '0.785 = 中国电网平均碳排放因子 (国家发改委)',
    '碳税: max(0, 年碳排放-年预算) × 0.05元/kgCO2',
    '测试4级碳预算: 无约束/800/500/300 kgCO2/天',
], font_size=12, color=DARK_TEXT)

cb_data = [
    ['碳预算', 'K-means LCC', 'Hierarchical LCC', 'DBSCAN LCC'],
    ['无约束', '338万', '283万', '261万'],
    ['800 kg/天', '613万', '409万', '603万'],
    ['500 kg/天', '376万', '1,211万', '677万'],
    ['300 kg/天', '742万', '519万', '966万'],
]
table = slide.shapes.add_table(5, 4, Inches(0.8), Inches(4.0), Inches(5.5), Inches(2.2)).table
for r, row_data in enumerate(cb_data):
    for c, cell_text in enumerate(row_data):
        cell = table.cell(r, c); cell.text = cell_text
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(10); p.font.name = 'Microsoft YaHei'
            p.font.bold = (r == 0)
            p.font.color.rgb = WHITE if r == 0 else DARK_TEXT
            p.alignment = PP_ALIGN.CENTER
        cell.fill.solid()
        cell.fill.fore_color.rgb = DEEP_BLUE if r == 0 else (OFF_WHITE if r % 2 == 0 else WHITE)

add_textbox(slide, Inches(0.8), Inches(6.3), Inches(5.5), Inches(0.5),
            '碳预算越严格 → LCC越高 (需更多储能替代购电)',
            font_size=11, color=GRAY_TEXT)

# Right: Aging model
add_textbox(slide, Inches(7.2), Inches(1.4), Inches(5.5), Inches(0.35),
            '电池老化模型', font_size=18, color=DEEP_BLUE, bold=True)

add_bullet_list(slide, Inches(7.2), Inches(1.8), Inches(5.5), Inches(2.5), [
    '固定寿命: 按标称寿命 (LFP=10年) → 固定更换1次',
    '动态寿命: 日循环次数 = 日放电量 / 可用容量',
    '  → 年循环 = 日循环×365 → 循环寿命 = CYCLE_LIFE/年循环',
    '  → 实际寿命 = min(循环寿命, 日历寿命)',
    'LFP示例: 日1次→3000/365≈8.2年; 日2次→4.1年',
    '内层LP嵌入老化成本: C_aging ∝ 吞吐量×α_ess',
], font_size=11, color=DARK_TEXT)

# Comparison
aging_data = [
    ['聚类方法', '固定寿命 LCC', '动态寿命 LCC', '增量'],
    ['K-means', '515万', '615万', '+19.5%'],
    ['Hierarchical', '494万', '941万', '+90.5%!'],
    ['DBSCAN', '616万', '722万', '+17.1%'],
]
table = slide.shapes.add_table(4, 4, Inches(7.2), Inches(4.6), Inches(5.5), Inches(1.8)).table
for r, row_data in enumerate(aging_data):
    for c, cell_text in enumerate(row_data):
        cell = table.cell(r, c); cell.text = cell_text
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(11); p.font.name = 'Microsoft YaHei'
            p.font.bold = (r == 0)
            p.font.color.rgb = WHITE if r == 0 else DARK_TEXT
            p.alignment = PP_ALIGN.CENTER
        cell.fill.solid()
        cell.fill.fore_color.rgb = DEEP_BLUE if r == 0 else (OFF_WHITE if r % 2 == 0 else WHITE)

insight = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.2), Inches(6.5), Inches(5.5), Inches(0.7))
insight.fill.solid(); insight.fill.fore_color.rgb = RGBColor(0xFD, 0xEB, 0xEE)
insight.line.color.rgb = ACCENT_CORAL; insight.line.width = Pt(1)
add_textbox(slide, Inches(7.4), Inches(6.55), Inches(5.1), Inches(0.55),
            '⚠ 动态寿命下LCC普遍↑15-20%\n固定寿命模型系统性低估了储能的真实成本',
            font_size=11, color=ACCENT_CORAL, bold=True)

add_slide_number(slide, 10)


# ============================================================
# SLIDE 11: 多算法交叉验证
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, WHITE)
add_section_header(slide, '9. 多算法交叉验证', 'GA vs PSO vs DE × 三种聚类方法 = 9组实验')

add_textbox(slide, Inches(0.8), Inches(1.4), Inches(6), Inches(0.35),
            '为什么交叉验证？', font_size=18, color=DEEP_BLUE, bold=True)

add_bullet_list(slide, Inches(0.8), Inches(1.8), Inches(6), Inches(1.2), [
    '启发式算法不保证全局最优 — 不同算法可能陷入不同局部最优',
    '结果接近 → 增强可信度 (可能都是全局最优)',
    '差异大 → 某些算法陷入局部最优，需要调整参数/策略',
], font_size=12, color=DARK_TEXT)

# Results table (Phase 4)
add_textbox(slide, Inches(0.8), Inches(3.2), Inches(12), Inches(0.35),
            'Phase 4 实验结果 (CB=500, 动态寿命)', font_size=16, color=DEEP_BLUE, bold=True)

phase4_data = [
    ['聚类方法', 'GA LCC(万)', 'PSO LCC(万)', 'DE LCC(万)', '最优算法'],
    ['K-means', '428', '486', '569', 'GA'],
    ['Hierarchical', '416', '413★', '557', 'PSO★'],
    ['DBSCAN', '669', '645', '662', 'PSO'],
]
table = slide.shapes.add_table(4, 5, Inches(0.8), Inches(3.6), Inches(8), Inches(1.7)).table
for r, row_data in enumerate(phase4_data):
    for c, cell_text in enumerate(row_data):
        cell = table.cell(r, c); cell.text = cell_text
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(12); p.font.name = 'Microsoft YaHei'
            p.font.bold = (r == 0 or (r == 2 and c == 2))
            is_best = (r == 2 and c == 2)
            p.font.color.rgb = WHITE if r == 0 else (ACCENT_CORAL if is_best else DARK_TEXT)
            p.alignment = PP_ALIGN.CENTER
        cell.fill.solid()
        if r == 0:
            cell.fill.fore_color.rgb = DEEP_BLUE
        elif r == 2 and c == 2:
            cell.fill.fore_color.rgb = RGBColor(0xFF, 0xEB, 0xEE)
        else:
            cell.fill.fore_color.rgb = OFF_WHITE if r % 2 == 0 else WHITE

# Algorithm avg comparison
add_textbox(slide, Inches(9.5), Inches(3.2), Inches(3.5), Inches(0.35),
            '算法平均性能', font_size=16, color=DEEP_BLUE, bold=True)

avg_data = [
    ['算法', '平均LCC', '耗时'],
    ['GA', '504万', '23min'],
    ['PSO', '515万', '26min'],
    ['DE', '596万', '25min'],
]
table = slide.shapes.add_table(4, 3, Inches(9.5), Inches(3.6), Inches(3.5), Inches(1.7)).table
for r, row_data in enumerate(avg_data):
    for c, cell_text in enumerate(row_data):
        cell = table.cell(r, c); cell.text = cell_text
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(12); p.font.name = 'Microsoft YaHei'
            p.font.bold = (r == 0)
            p.font.color.rgb = WHITE if r == 0 else DARK_TEXT
            p.alignment = PP_ALIGN.CENTER
        cell.fill.solid()
        cell.fill.fore_color.rgb = DEEP_BLUE if r == 0 else (OFF_WHITE if r % 2 == 0 else WHITE)

# Conclusion
add_textbox(slide, Inches(0.8), Inches(5.6), Inches(12), Inches(0.35),
            '结论', font_size=16, color=DEEP_BLUE, bold=True)

add_bullet_list(slide, Inches(0.8), Inches(6.0), Inches(12), Inches(1.2), [
    'GA: 收敛最快、结果最稳定 → 推荐作为默认求解器',
    'PSO: 全局搜索能力最强 → 找到了全局最优 412.91万元',
    'DE: 表现最差 (F=0.8+CR=0.9→近似随机搜索)→ 需重新调参或更换变异策略',
    '跨算法验证的核心价值：单一算法的结果不可信，不是因为算法不好，而是因为问题太复杂',
], font_size=12, color=DARK_TEXT)

add_slide_number(slide, 11)


# ============================================================
# SLIDE 12: 跨区域压力测试
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, WHITE)
add_section_header(slide, '10. 跨区域压力测试', '模型泛化能力验证: 4种气候区域 × 2种聚类方法')

add_textbox(slide, Inches(0.8), Inches(1.4), Inches(6), Inches(0.35),
            '测试设计', font_size=18, color=DEEP_BLUE, bold=True)

add_bullet_list(slide, Inches(0.8), Inches(1.8), Inches(6), Inches(1.0), [
    '基于Kaggle印度光伏数据构建3个合成气候场景',
    '加大庆基线(温带)，共4种气候区域',
    '目的: 验证模型在不同辐照条件下的泛化能力',
], font_size=12, color=DARK_TEXT)

# Results
test_data = [
    ['区域', '气候特征', 'K-means LCC', 'Hierarchical LCC', 'LER'],
    ['Desert(沙漠)', '高辐照>2000kWh/m²', '755万', '142万', '0%'],
    ['Nordic(北欧)', '低辐照<1000kWh/m²', '323万', '425万', '0%'],
    ['Monsoon(季风)', '雨季旱季分明', '448万', '309万', '0%'],
    ['Temperate(温带)', '大庆基线', '526万', '467万', '0%'],
]
table = slide.shapes.add_table(5, 5, Inches(0.8), Inches(2.9), Inches(7.5), Inches(2.2)).table
for r, row_data in enumerate(test_data):
    for c, cell_text in enumerate(row_data):
        cell = table.cell(r, c); cell.text = cell_text
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(11); p.font.name = 'Microsoft YaHei'
            p.font.bold = (r == 0 or c == 4)
            p.font.color.rgb = WHITE if r == 0 else DARK_TEXT
            p.alignment = PP_ALIGN.CENTER
        cell.fill.solid()
        if r == 0:
            cell.fill.fore_color.rgb = DEEP_BLUE
        elif c == 4:
            cell.fill.fore_color.rgb = RGBColor(0xE0, 0xF2, 0xF1)
        else:
            cell.fill.fore_color.rgb = OFF_WHITE if r % 2 == 0 else WHITE

# Right: Key findings
add_textbox(slide, Inches(8.8), Inches(1.4), Inches(4), Inches(0.35),
            '核心发现', font_size=18, color=DEEP_BLUE, bold=True)

finding = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(8.8), Inches(1.9), Inches(4), Inches(3.2))
finding.fill.solid(); finding.fill.fore_color.rgb = RGBColor(0xE0, 0xF2, 0xF1)
finding.line.color.rgb = ACCENT_GREEN; finding.line.width = Pt(1.5)

add_bullet_list(slide, Inches(9.1), Inches(2.1), Inches(3.4), Inches(2.8), [
    '所有6个场景 LER=0%\n→ 模型在各辐照条件下\n均能保证供电可靠性',
    'Desert: LCC范围142-755万\n→ 高辐照场景对聚类方法\n极其敏感',
    'Nordic: 两种方法差异较小\n→ 低辐照场景更依赖电网\n与储能而非光伏',
    'Hierarchical聚类在多变\n场景下表现更优',
], font_size=11, color=DARK_TEXT)

# Bottom: takeaway
add_textbox(slide, Inches(0.8), Inches(5.4), Inches(12), Inches(0.35),
            '结论', font_size=16, color=DEEP_BLUE, bold=True)

add_bullet_list(slide, Inches(0.8), Inches(5.8), Inches(6), Inches(1.2), [
    '优化方法具有跨区域泛化能力，不同气候下均能保证供电可靠性',
    '聚类方法选择对结果影响显著，高辐照区域尤为敏感',
    '建议在实际部署前评估多种聚类方法，选择最适合目标场景的方案',
], font_size=12, color=DARK_TEXT)

add_slide_number(slide, 12)


# ============================================================
# SLIDE 13: 核心结果与选型建议
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, WHITE)
add_section_header(slide, '11. 核心结果与储能选型建议')

# Three big findings
findings = [
    ('发现一', 'LFP锂电池是绝对主力', '所有场景中LFP容量占比 > 99%\n单位能量成本最低(850元/kWh)\n远低于VRB(3800)、H2(5000)',
     DEEP_BLUE),
    ('发现二', '权重分布是隐性关键变量', '聚类方法的权重比聚类质量\n更影响优化结果\n均衡→保守/LCC高\n集中→激进/极端日风险大',
     TEAL),
    ('发现三', '电网交互大幅降低系统成本', '引入电网后LCC从526万降至338万\n↓36%、LFP容量↓60%\n电网充当"无限大储能"',
     ACCENT_GREEN),
]

for i, (label, title, desc, color) in enumerate(findings):
    x = Inches(0.8) + Inches(4.2) * i
    # Card
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(1.4), Inches(3.8), Inches(2.8))
    shape.fill.solid(); shape.fill.fore_color.rgb = WHITE
    shape.line.color.rgb = color; shape.line.width = Pt(2)

    # Header bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, Inches(1.4), Inches(3.8), Inches(0.5))
    bar.fill.solid(); bar.fill.fore_color.rgb = color; bar.line.fill.background()
    add_textbox(slide, x, Inches(1.42), Inches(3.8), Inches(0.5),
                f'{label}: {title}', font_size=14, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)

    add_textbox(slide, x + Inches(0.2), Inches(2.1), Inches(3.4), Inches(1.8),
                desc, font_size=11, color=DARK_TEXT)

# Storage recommendation table
add_textbox(slide, Inches(0.8), Inches(4.5), Inches(12), Inches(0.35),
            '储能选型建议 (基于最优方案: PSO+Hierarchical, LCC=412.91万元)',
            font_size=16, color=DEEP_BLUE, bold=True)

rec_data = [
    ['储能类型', '建议', '推荐配置', '理由'],
    ['LFP锂电池', '★ 主力配置', 'E=1235kWh P=141kW', '成本占比>90%，性价比最优'],
    ['VRB钒液流', '辅助调峰', 'E<12kWh', '仅严格碳预算时需要'],
    ['H2燃料电池', '不建议', '≈0', '投资成本过高(5000元/kWh)'],
    ['SC超级电容', '不建议', '≈0', '15min分辨率无法体现毫秒级响应优势'],
    ['FW飞轮储能', '极少', '<3kWh', '秒级功率支撑需求在15min粒度下无体现'],
    ['主电网', '★ 必须保留', 'P≈276kW', '供电保障，年均购电~136MWh'],
]
table = slide.shapes.add_table(7, 4, Inches(0.8), Inches(4.95), Inches(12), Inches(2.3)).table
for r, row_data in enumerate(rec_data):
    for c, cell_text in enumerate(row_data):
        cell = table.cell(r, c); cell.text = cell_text
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(11); p.font.name = 'Microsoft YaHei'
            p.font.bold = (r == 0)
            is_star = '★' in cell_text
            p.font.color.rgb = WHITE if r == 0 else (ACCENT_CORAL if is_star else DARK_TEXT)
            p.alignment = PP_ALIGN.CENTER
        cell.fill.solid()
        if r == 0:
            cell.fill.fore_color.rgb = DEEP_BLUE
        elif '★' in cell_text:
            cell.fill.fore_color.rgb = RGBColor(0xE0, 0xF2, 0xF1)
        else:
            cell.fill.fore_color.rgb = OFF_WHITE if r % 2 == 0 else WHITE

add_slide_number(slide, 13)


# ============================================================
# SLIDE 14: 成本分析 (NEW)
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, WHITE)
add_section_header(slide, '12. 日均花费与经济性分析', '最优方案: 日均总成本 ≈ 570元/天 · 度电成本 ≈ 0.57元/kWh')

# Cost breakdown
add_textbox(slide, Inches(0.8), Inches(1.4), Inches(5.5), Inches(0.35),
            'LCC成本分解 (20年全寿命)', font_size=18, color=DEEP_BLUE, bold=True)

cost_data = [
    ['成本项', '总金额(万元)', '日均(元/天)', '占比'],
    ['储能投资', '~124', '170', '30%'],
    ['运维费用(20年)', '~22', '30', '5%'],
    ['更换成本(20年)', '~128', '175', '31%'],
    ['残值回收', '~-18', '-25', '-4%'],
    ['20年运行(购电-售电)', '~160', '220', '38%'],
    ['LCC合计', '~416', '570', '100%'],
]
table = slide.shapes.add_table(7, 4, Inches(0.8), Inches(1.85), Inches(5.5), Inches(2.8)).table
for r, row_data in enumerate(cost_data):
    for c, cell_text in enumerate(row_data):
        cell = table.cell(r, c); cell.text = cell_text
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(12); p.font.name = 'Microsoft YaHei'
            p.font.bold = (r == 0 or r == 6)
            p.font.color.rgb = WHITE if r == 0 else (DEEP_BLUE if r == 6 else DARK_TEXT)
            p.alignment = PP_ALIGN.CENTER
        cell.fill.solid()
        if r == 0:
            cell.fill.fore_color.rgb = DEEP_BLUE
        elif r == 6:
            cell.fill.fore_color.rgb = RGBColor(0xE0, 0xF2, 0xF1)
        else:
            cell.fill.fore_color.rgb = OFF_WHITE if r % 2 == 0 else WHITE

# Comparison
add_textbox(slide, Inches(7.2), Inches(1.4), Inches(5.5), Inches(0.35),
            '方案经济性对比', font_size=18, color=DEEP_BLUE, bold=True)

comp_data = [
    ['方案', '日均花费', '度电成本(估)'],
    ['纯电网购电', '~800元/天', '~0.80元/kWh'],
    ['v1全储能', '~718元/天', '~0.72元/kWh'],
    ['本方案(电网+储能)', '~570元/天', '~0.57元/kWh'],
]
table = slide.shapes.add_table(4, 3, Inches(7.2), Inches(1.85), Inches(5.5), Inches(1.3)).table
for r, row_data in enumerate(comp_data):
    for c, cell_text in enumerate(row_data):
        cell = table.cell(r, c); cell.text = cell_text
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(12); p.font.name = 'Microsoft YaHei'
            p.font.bold = (r == 0 or r == 3)
            is_best = r == 3
            p.font.color.rgb = WHITE if r == 0 else (ACCENT_GREEN if is_best else DARK_TEXT)
            p.alignment = PP_ALIGN.CENTER
        cell.fill.solid()
        if r == 0:
            cell.fill.fore_color.rgb = DEEP_BLUE
        elif r == 3:
            cell.fill.fore_color.rgb = RGBColor(0xE0, 0xF2, 0xF1)
        else:
            cell.fill.fore_color.rgb = OFF_WHITE if r % 2 == 0 else WHITE

add_textbox(slide, Inches(7.2), Inches(3.3), Inches(5.5), Inches(0.7),
            '本方案比纯电网便宜 29%\n比v1全储能方案便宜 21%',
            font_size=13, color=ACCENT_GREEN, bold=True)

# Energy sources
add_textbox(slide, Inches(0.8), Inches(5.0), Inches(12), Inches(0.35),
            '主要能量来源分析 (最优方案)', font_size=18, color=DEEP_BLUE, bold=True)

energy_data = [
    ['能源', '角色', '说明'],
    ['光伏(PV)', '★ 主力发电', '峰值~218kW，为主要电源'],
    ['电网购电', '★ 主力补充', '276kW接口，年购电~136MWh'],
    ['LFP锂电池', '★ 主力储能', '1235kWh削峰填谷，赚取TOU价差'],
    ['电网售电', '辅助收入', '年售电~105MWh，光伏多余外卖'],
    ['VRB/H2/SC/FW', '× 几乎不用', '经济性无法与"LFP+电网"竞争'],
]
table = slide.shapes.add_table(6, 3, Inches(0.8), Inches(5.45), Inches(12), Inches(1.8)).table
table.columns[0].width = Inches(2.0)
table.columns[1].width = Inches(1.8)
table.columns[2].width = Inches(8.2)
for r, row_data in enumerate(energy_data):
    for c, cell_text in enumerate(row_data):
        cell = table.cell(r, c); cell.text = cell_text
        for p in cell.text_frame.paragraphs:
            p.font.size = Pt(11); p.font.name = 'Microsoft YaHei'
            p.font.bold = (r == 0)
            is_star = '★' in cell_text
            is_no = '×' in cell_text or '几乎不用' in cell_text
            p.font.color.rgb = WHITE if r == 0 else (ACCENT_GREEN if is_star else (ACCENT_CORAL if is_no else DARK_TEXT))
            p.alignment = PP_ALIGN.CENTER if c < 2 else PP_ALIGN.LEFT
        cell.fill.solid()
        if r == 0:
            cell.fill.fore_color.rgb = DEEP_BLUE
        elif '★' in cell_text:
            cell.fill.fore_color.rgb = RGBColor(0xE0, 0xF2, 0xF1)
        elif '×' in cell_text or '几乎不用' in cell_text:
            cell.fill.fore_color.rgb = RGBColor(0xFD, 0xEB, 0xEE)
        else:
            cell.fill.fore_color.rgb = OFF_WHITE if r % 2 == 0 else WHITE

add_slide_number(slide, 14)


# ============================================================
# SLIDE 15: 可拓展方向
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, WHITE)
add_section_header(slide, '13. 可拓展方向', '方法论 · 应用 · 工程 三个层面')

directions = [
    ('方法论层面', [
        '更高时间分辨率 (1min→体现SC/FW秒级响应优势)',
        '随机规划替代确定性的典型日 (场景树/Monte Carlo)',
        '鲁棒优化 (min-max 针对最差场景)',
        '多目标真帕累托前沿 (放宽电网约束让LER有变化)',
        'DOD加权老化模型 (当前模型DOD_REF定义但未使用)',
    ], DEEP_BLUE),
    ('应用层面', [
        '更多气候区域验证 (热带、高山等)',
        '考虑需求响应 (负载侧弹性，转移负荷提高消纳)',
        '氢储能完整建模 (电解槽+储氢+燃料电池三子系统)',
        '光伏+储能联合规划 (同时优化装机容量和储能)',
        'HDBSCAN替代DBSCAN (+噪声点赋予更高权重)',
    ], TEAL),
    ('工程层面', [
        '实际运行策略 (MPC模型预测控制实时调度)',
        'V2G电动汽车接入 (分布式储能，增加系统灵活性)',
        '多微网互联 (微网间买卖电力，形成能源市场)',
        '超参数自动调优 (Bayesian optimization替代手动搜索)',
        '收敛曲线驱动的自适应停止条件',
    ], ACCENT_GREEN),
]

for col, (title, items, color) in enumerate(directions):
    x = Inches(0.8) + Inches(4.2) * col
    add_textbox(slide, x, Inches(1.5), Inches(3.8), Inches(0.4),
                title, font_size=18, color=color, bold=True)
    add_bullet_list(slide, x, Inches(2.0), Inches(3.8), Inches(4.5),
                    items, font_size=12, color=DARK_TEXT)

add_slide_number(slide, 15)


# ============================================================
# SLIDE 16: 致谢
# ============================================================
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, MIDNIGHT)

shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), W, Inches(0.08))
shape.fill.solid(); shape.fill.fore_color.rgb = TEAL; shape.line.fill.background()

shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), H - Inches(0.08), W, Inches(0.08))
shape.fill.solid(); shape.fill.fore_color.rgb = TEAL; shape.line.fill.background()

add_textbox(slide, Inches(1), Inches(2.0), Inches(11.3), Inches(1.0),
            '感谢聆听', font_size=48, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)

add_textbox(slide, Inches(1), Inches(3.1), Inches(11.3), Inches(0.6),
            '交直流混合微电网储能容量优化配置', font_size=24, color=RGBColor(0xCA, 0xDC, 0xFC), alignment=PP_ALIGN.CENTER)

shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.5), Inches(3.8), Inches(2.3), Inches(0.03))
shape.fill.solid(); shape.fill.fore_color.rgb = TEAL; shape.line.fill.background()

key_results = [
    '全局最优 LCC = 412.91万元 (PSO + Hierarchical)',
    '日均花费 ≈ 570元/天 · 度电成本 ≈ 0.57元/kWh',
    '核心发现: LFP锂电池主导 · 权重分布决定优化结果 · 电网交互降本36%',
]
for i, text in enumerate(key_results):
    add_textbox(slide, Inches(1), Inches(4.2) + Inches(0.45) * i, Inches(11.3), Inches(0.4),
                text, font_size=14, color=RGBColor(0x9C, 0xB4, 0xD0), alignment=PP_ALIGN.CENTER)

# Contact
add_textbox(slide, Inches(1), Inches(6.2), Inches(11.3), Inches(0.4),
            '数据来源: 黑龙江大庆 · 光伏+5种储能 · 双层优化 · TG/DG/DE交叉验证',
            font_size=12, color=GRAY_TEXT, alignment=PP_ALIGN.CENTER)


# ============================================================
# SAVE
# ============================================================
output_path = 'd:/能源互联网综合实验/实验结果_v3/汇报PPT_交直流混合微电网.pptx'
os.makedirs(os.path.dirname(output_path), exist_ok=True)
prs.save(output_path)
print(f'PPT已保存到: {output_path}')
print(f'共 {len(prs.slides)} 张幻灯片')
