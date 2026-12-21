#!/usr/bin/env python3
"""
generate_ppt.py - 严格按 双层架构.md / for_workbuddy.md 制作PPT

共9页：
1. 封面
2. 数据清洗：Z-score(Z=4) + 3σ
3. 聚类方法对比：K-means / DBSCAN / 层次聚类
4. 双层优化框架 — 架构流程图（双层架构.md）
5. 目标函数 LCC 分解（双层架构.md）
6. 约束处理 + 关键参数速查（双层架构.md）
7. 电池老化建模（for_workbuddy.md 详细规格）
8. 多目标优化（for_workbuddy.md 详细规格）
9. 致谢

公式使用原生OMML（PowerPoint可编辑公式对象）。
每页底部留白供粘贴图片，仅在右下角浅色小字标注。
"""

import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style_utils import *
from omml_utils import add_formula, add_formula_to_paragraph

OUTPUT_PATH = r"D:\能源互联网综合实验\中期汇报PPT_双层优化配置_v2.pptx"
TOTAL_PAGES = 9

prs = Presentation()
prs.slide_width = SLIDE_W
prs.slide_height = SLIDE_H


def new_slide(bg=WHITE):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_bg(slide, bg)
    return slide


def make_header(slide, title, subtitle=None):
    return add_section_header(slide, title, subtitle)


def add_image_placeholder(slide, left, top, width, height, img_name):
    """留出图片空白区域，仅在右下角用浅色小字标注图名（不画框）。"""
    add_textbox(slide, left, top + height - Inches(0.22), width, Inches(0.2),
                f"← 粘贴：{img_name}", font_size=8, color=LIGHT_TEXT,
                alignment=PP_ALIGN.RIGHT)


# ============================================================
# SLIDE 1: 封面
# ============================================================
def slide_01_title():
    slide = new_slide(BLUE_MAIN)

    for y in [0, SLIDE_H - Inches(0.08)]:
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, y, SLIDE_W, Inches(0.08))
        bar.fill.solid(); bar.fill.fore_color.rgb = RGBColor(0xF4, 0xD3, 0x5E)
        bar.line.fill.background()

    add_textbox(slide, Inches(1.5), Inches(1.8), Inches(10.3), Inches(1.8),
                "含多类型储能的光伏微电网\n双层优化配置", font_size=40,
                color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)

    add_textbox(slide, Inches(1.5), Inches(3.8), Inches(10.3), Inches(0.6),
                "基于双层优化框架与多算法交叉验证的全寿命周期成本最小化研究",
                font_size=18, color=RGBColor(0xCA, 0xDC, 0xFC), alignment=PP_ALIGN.CENTER)

    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.5), Inches(4.6), Inches(2.3), Inches(0.03))
    ln.fill.solid(); ln.fill.fore_color.rgb = RGBColor(0xF4, 0xD3, 0x5E)
    ln.line.fill.background()

    add_textbox(slide, Inches(1.5), Inches(4.9), Inches(10.3), Inches(0.5),
                "黑龙江大庆  |  5种储能  |  GA/PSO/DE  |  碳约束  |  老化模型  |  中期答辩",
                font_size=14, color=RGBColor(0x9C, 0xB4, 0xD0), alignment=PP_ALIGN.CENTER)


# ============================================================
# SLIDE 2: 数据清洗：Z-score(Z=4) + 3σ
# ============================================================
def slide_02_cleaning():
    slide = new_slide()
    make_header(slide, "数据清洗：Z-score 阈值选择 + 3σ 方法对比")

    # ===== 左半：Z-score =====
    add_textbox(slide, Inches(0.6), Inches(1.2), Inches(5.8), Inches(0.35),
                "Z-score 清洗（选择 Z=4）", font_size=15, color=BLUE_MAIN, bold=True)

    add_multiline_text(slide, Inches(0.6), Inches(1.6), Inches(5.8), Inches(2.2), [
        ("选择 Z=4 的理由：", {"size": 12, "color": DARK_TEXT, "bold": True}),
        ("• Z=4：夜间钳位值减少 124 个夜间异常点，日间插值仅 3 个", {"size": 10}),
        ("", {"size": 4}),
        ("不选 Z=5：", {"size": 11, "color": ORANGE, "bold": True}),
        ("• 夜间钳位值减少太多了，减少了 124 个夜间异常点", {"size": 10}),
        ("• 日间插值从 3 个降到 1 个，过度修复", {"size": 10}),
        ("", {"size": 4}),
        ("不选 Z=2：", {"size": 11, "color": RED, "bold": True}),
        ("• 日间插值太多了，修了 463 个", {"size": 10}),
        ("• 但这个数据是真实存在的，比如一片云飘过，", {"size": 10}),
        ("  光伏出力从 200kW 掉到 80kW，15min 后恢复正常", {"size": 10}),
        ("", {"size": 4}),
        ("结论：Z=4 是相对平均的值", {"size": 11, "color": GREEN_MAIN, "bold": True}),
    ], font_size=10)

    # 图片空白位
    add_image_placeholder(slide, Inches(0.6), Inches(4.2), Inches(5.8), Inches(2.8),
                          "M_A_zscore_threshold.png")

    # ===== 右半：3σ =====
    add_textbox(slide, Inches(7.0), Inches(1.2), Inches(5.8), Inches(0.35),
                "3σ 清洗方法", font_size=15, color=BLUE_MAIN, bold=True)

    add_multiline_text(slide, Inches(7.0), Inches(1.6), Inches(5.8), Inches(2.2), [
        ("计算方式：", {"size": 12, "color": DARK_TEXT, "bold": True}),
        ("• 针对每天的总能量去计算（一天 96 个点求和）", {"size": 10}),
        ("• 日能量均值和日能量标准差，拿所有天数累加", {"size": 10}),
        ("  起来做均值和做标准差", {"size": 10}),
        ("• 然后拿着去判断：", {"size": 10}),
        ("  abs(某天能量 − 均值) > 3σ，这一天全部删除", {"size": 10, "bold": True}),
        ("", {"size": 4}),
        ("不选 1.5 倍：", {"size": 11, "color": ORANGE, "bold": True}),
        ("• 删掉的就是极端天气了", {"size": 10}),
        ("• 但是这个是后面聚类需要保留的", {"size": 10}),
        ("", {"size": 4}),
        ("结论：3σ 保留极端天气日，供后续聚类使用", {"size": 11, "color": GREEN_MAIN, "bold": True}),
    ], font_size=10)

    # 图片空白位
    add_image_placeholder(slide, Inches(7.0), Inches(4.2), Inches(5.8), Inches(2.8),
                          "M_B_3sigma_threshold.png")

    add_slide_number(slide, 2, TOTAL_PAGES)


# ============================================================
# SLIDE 3: 聚类方法对比
# ============================================================
def slide_03_clustering():
    slide = new_slide()
    make_header(slide, "聚类方法对比：K-means / DBSCAN / 层次聚类")

    # ===== K-means =====
    add_textbox(slide, Inches(0.6), Inches(1.2), Inches(3.8), Inches(0.35),
                "K-means", font_size=15, color=BLUE_MAIN, bold=True)

    add_multiline_text(slide, Inches(0.6), Inches(1.6), Inches(3.8), Inches(2.5), [
        ("• k=3 时轮廓系数最高", {"size": 10}),
        ("• k=4 时轮廓系数下降，但尚可接受，", {"size": 10}),
        ("  可解释为四种典型日", {"size": 10}),
        ("• k=5 时轮廓系数有所回升，", {"size": 10}),
        ("  但最小族天数只有一天", {"size": 10}),
        ("  → 这些天应该解释为极端天", {"size": 10}),
        ("  → 出现了孤族", {"size": 10, "color": RED}),
        ("", {"size": 4}),
        ("换 random-state 验证：", {"size": 10, "bold": True}),
        ("• 这个值变不变？结果发现是变的", {"size": 10}),
        ("• 不同天都有可能被拉出来做孤簇", {"size": 10}),
        ("• 甚至还有可能没有孤簇", {"size": 10}),
        ("→ 说明该方案不可行", {"size": 10, "color": RED, "bold": True}),
    ], font_size=10)

    add_image_placeholder(slide, Inches(0.6), Inches(4.3), Inches(3.8), Inches(2.7),
                          "M_K_singleton_instability.png")

    # ===== DBSCAN =====
    add_textbox(slide, Inches(4.8), Inches(1.2), Inches(3.8), Inches(0.35),
                "DBSCAN", font_size=15, color=BLUE_MAIN, bold=True)

    add_multiline_text(slide, Inches(4.8), Inches(1.6), Inches(3.8), Inches(2.5), [
        ("eps 参数的三种情况：", {"size": 11, "bold": True}),
        ("", {"size": 4}),
        ("• eps 太大", {"size": 10}),
        ("  → 所有点聚为一类", {"size": 10, "color": MED_TEXT}),
        ("  → 失去场景削减意义", {"size": 10, "color": RED}),
        ("", {"size": 4}),
        ("• eps 太小", {"size": 10}),
        ("  → 大量点被判为噪声", {"size": 10, "color": MED_TEXT}),
        ("  → 典型日数量不足", {"size": 10, "color": RED}),
        ("", {"size": 4}),
        ("• eps 中等", {"size": 10}),
        ("  → 能识别极端天气日", {"size": 10, "color": GREEN_MAIN}),
        ("  → 但权重分布集中在少数日", {"size": 10, "color": ORANGE}),
        ("  → 存在 DBSCAN 悖论", {"size": 10, "color": RED, "bold": True}),
    ], font_size=10)

    add_image_placeholder(slide, Inches(4.8), Inches(4.3), Inches(3.8), Inches(2.7),
                          "M_L_dbscan_three_regions.png")

    # ===== 层次聚类 =====
    add_textbox(slide, Inches(9.0), Inches(1.2), Inches(3.8), Inches(0.35),
                "层次聚类", font_size=15, color=BLUE_MAIN, bold=True)

    add_multiline_text(slide, Inches(9.0), Inches(1.6), Inches(3.8), Inches(2.5), [
        ("问题：", {"size": 11, "bold": True}),
        ("", {"size": 4}),
        ("• 孤簇占比权重太小", {"size": 10}),
        ("  → 在 LCC 中无意义", {"size": 10, "color": RED, "bold": True}),
        ("", {"size": 4}),
        ("举例：", {"size": 11, "bold": True}),
        ("• 某个簇只有 0.3% 的天数权重", {"size": 10}),
        ("• 即使该典型日运行成本很高", {"size": 10}),
        ("• 乘以 0.3% 后对 LCC 几乎无贡献", {"size": 10}),
        ("", {"size": 4}),
        ("结论：", {"size": 11, "bold": True}),
        ("• 层次聚类产生的极端小簇", {"size": 10}),
        ("  无法在 LCC 目标函数中体现", {"size": 10}),
        ("• 优化器会忽视这些极端场景", {"size": 10, "color": ORANGE}),
    ], font_size=10)

    add_image_placeholder(slide, Inches(9.0), Inches(4.3), Inches(3.8), Inches(2.7),
                          "M_O_hierarchical_bottom2.png")

    add_slide_number(slide, 3, TOTAL_PAGES)


# ============================================================
# SLIDE 4: 双层优化框架 — 架构流程图（严格按 双层架构.md）
# ============================================================
def slide_04_arch():
    slide = new_slide()
    make_header(slide, "双层优化框架：外层定容量 + 内层定调度",
                "11 维决策变量（5E + 5P + 1 P_grid）的双层分解迭代")

    # 居中流程图区域
    cx = Inches(2.2)       # 流程图左边
    cw = Inches(8.9)       # 流程图宽度

    # ===== 模块1：外层容量配置（蓝色框）=====
    add_card(slide, cx, Inches(1.25), cw, Inches(1.35), BLUE_LIGHT,
             border_color=BLUE_MAIN)
    add_accent_bar(slide, cx, Inches(1.25), cw, Inches(0.06), BLUE_MAIN)
    add_textbox(slide, cx + Inches(0.2), Inches(1.32), cw, Inches(0.32),
                "模块1（外层）：容量配置优化", font_size=14, color=BLUE_MAIN, bold=True)
    add_textbox(slide, cx + Inches(0.2), Inches(1.65), cw, Inches(0.22),
                "搜索 E、P、P_grid 的最优组合", font_size=10, color=MED_TEXT)
    add_multiline_text(slide, cx + Inches(0.2), Inches(1.9), cw, Inches(0.6), [
        "决策变量（11维）：",
        "  E_LFP, E_VRB, E_H2, E_SC, E_FW  (五种储能容量, kWh)",
        "  P_LFP, P_VRB, P_H2, P_SC, P_FW  (五种储能功率, kW)    P_grid  (电网接口容量, kW)",
    ], font_size=9)

    # 箭头1
    add_arrow(slide, cx + Inches(4.05), Inches(2.65), Inches(0.8), Inches(0.28), BLUE_MAIN)
    add_textbox(slide, cx + Inches(2.0), Inches(2.65), Inches(4.9), Inches(0.25),
                "给定容量配置 {E, P, P_grid}", font_size=9, color=BLUE_MAIN,
                alignment=PP_ALIGN.CENTER)

    # ===== 模块2：内层最优调度（绿色框）=====
    add_card(slide, cx, Inches(2.98), cw, Inches(1.55), GREEN_LIGHT,
             border_color=GREEN_MAIN)
    add_accent_bar(slide, cx, Inches(2.98), cw, Inches(0.06), GREEN_MAIN)
    add_textbox(slide, cx + Inches(0.2), Inches(3.05), cw, Inches(0.32),
                "模块2（内层）：最优调度（线性规划）", font_size=14, color=GREEN_MAIN, bold=True)
    add_textbox(slide, cx + Inches(0.2), Inches(3.38), cw, Inches(0.22),
                "每 15 分钟做一次最优调度决策", font_size=10, color=MED_TEXT)
    add_multiline_text(slide, cx + Inches(0.2), Inches(3.62), cw, Inches(0.85), [
        "决策变量：",
        "  5 种储能各自充多少 / 放多少    |    从电网买多少电 / 卖多少电    |    光伏弃多少光 / 负载缺多少电",
        "约束条件：",
        "  s.t. 功率平衡  |  SOC 上下界  |  C-rate 约束  |  碳预算约束",
    ], font_size=9)

    # 箭头2
    add_arrow(slide, cx + Inches(4.05), Inches(4.58), Inches(0.8), Inches(0.28), GREEN_MAIN)
    add_textbox(slide, cx + Inches(1.0), Inches(4.58), Inches(6.9), Inches(0.25),
                "返回各典型日 {运行成本, 失电率 LER, 碳排放量}", font_size=9,
                color=GREEN_MAIN, alignment=PP_ALIGN.CENTER)

    # ===== 模块3：外层计算LCC→优化迭代（蓝色框）=====
    add_card(slide, cx, Inches(4.9), cw, Inches(1.1), BLUE_LIGHT,
             border_color=BLUE_MAIN)
    add_accent_bar(slide, cx, Inches(4.9), cw, Inches(0.06), BLUE_MAIN)
    add_textbox(slide, cx + Inches(0.2), Inches(4.97), cw, Inches(0.32),
                "模块3（外层）：计算目标函数 → 优化迭代", font_size=14, color=BLUE_MAIN, bold=True)
    add_multiline_text(slide, cx + Inches(0.2), Inches(5.3), cw, Inches(0.65), [
        "• 根据内层返回的运行指标，计算全寿命周期成本 LCC",
        "• 判断约束是否满足（LER ≤ 1%、碳预算等），不满足则施加惩罚",
        "• 箭头回到模块1：更新容量配置，进入下一代",
    ], font_size=9)

    # 闭合循环标注
    add_textbox(slide, cx, Inches(6.02), cw, Inches(0.25),
                "↻ 三个模块之间形成闭合循环，表示双层迭代全过程",
                font_size=9, color=MED_TEXT, alignment=PP_ALIGN.CENTER)

    # ===== 黄色标注框：为什么必须双层 =====
    add_highlight_box(slide, Inches(0.6), Inches(6.35), Inches(12.13), Inches(0.55),
                      "为什么必须双层？  若单层优化：容量变量 + 调度变量 ≈ 11 + 5×2×96×365 ≈ 35 万维，计算不可行，必须分解",
                      bg_color=YELLOW_BG, border_color=ORANGE, font_size=10, bold=True)

    # 留白区标注（底部）
    add_textbox(slide, Inches(10.5), Inches(7.15), Inches(2.2), Inches(0.2),
                "← 粘贴：架构示意图", font_size=8, color=LIGHT_TEXT,
                alignment=PP_ALIGN.RIGHT)

    add_slide_number(slide, 4, TOTAL_PAGES)


# ============================================================
# SLIDE 5: 目标函数 LCC 分解（严格按 双层架构.md）
# ============================================================
def slide_05_lcc():
    slide = new_slide()
    make_header(slide, "目标函数：全寿命周期成本 LCC",
                "LCC = C_INV + C_OM + C_REP − C_RES + C_RUN")

    # ===== 顶部 LCC 公式（OMML，居中放大）=====
    add_formula(slide, Inches(2.0), Inches(1.15), Inches(9.3), Inches(0.5),
                r"LCC = C_{INV} + C_{OM} + C_{REP} - C_{RES} + C_{RUN}",
                font_size=18)

    # ===== 5 个分项卡片：两列布局 =====
    col_w = Inches(5.9)
    col1_x = Inches(0.6)
    col2_x = Inches(6.8)

    # --- C_INV (左列) ---
    add_card(slide, col1_x, Inches(1.8), col_w, Inches(1.25), WHITE,
             border_color=BLUE_MAIN, border_width=Pt(1.5))
    add_accent_bar(slide, col1_x, Inches(1.8), Inches(0.08), Inches(1.25), BLUE_MAIN)
    add_textbox(slide, col1_x + Inches(0.2), Inches(1.85), col_w, Inches(0.3),
                "C_INV  （一次性投资成本）", font_size=12, color=BLUE_MAIN, bold=True)
    add_multiline_text(slide, col1_x + Inches(0.2), Inches(2.18), col_w, Inches(0.8), [
        "• 5 种储能容量 × 容量单价 (850~10000 元/kWh)",
        "• + 5 种储能功率 × 功率单价 (500~3000 元/kW)",
        "• + 电网接口 P_grid × 800 元/kW",
    ], font_size=9)

    # --- C_OM (右列) ---
    add_card(slide, col2_x, Inches(1.8), col_w, Inches(1.25), WHITE,
             border_color=BLUE_MAIN, border_width=Pt(1.5))
    add_accent_bar(slide, col2_x, Inches(1.8), Inches(0.08), Inches(1.25), BLUE_MAIN)
    add_textbox(slide, col2_x + Inches(0.2), Inches(1.85), col_w, Inches(0.3),
                "C_OM  （20 年运维成本）", font_size=12, color=BLUE_MAIN, bold=True)
    add_multiline_text(slide, col2_x + Inches(0.2), Inches(2.18), col_w, Inches(0.8), [
        "• 各储能日运维费率 × 安装容量 × 365 天 × 20 年",
        "• + 电网年运维费 × 20 年",
    ], font_size=9)

    # --- C_REP (左列) ---
    add_card(slide, col1_x, Inches(3.15), col_w, Inches(1.4), WHITE,
             border_color=GREEN_MAIN, border_width=Pt(1.5))
    add_accent_bar(slide, col1_x, Inches(3.15), Inches(0.08), Inches(1.4), GREEN_MAIN)
    add_textbox(slide, col1_x + Inches(0.2), Inches(3.2), col_w, Inches(0.3),
                "C_REP  （设备更换成本）", font_size=12, color=GREEN_MAIN, bold=True)
    add_multiline_text(slide, col1_x + Inches(0.2), Inches(3.53), col_w, Inches(0.95), [
        "寿命不足 20 年的设备需在项目周期内更换：",
        "• LFP 寿命 10 年 → 第 10 年更换 1 次（花费初投的 80%）",
        "• VRB 寿命 15 年 → 更换 1 次",
        "• H2 / SC / FW 寿命 20 年 → 不需更换",
    ], font_size=9)

    # --- C_RES (右列) ---
    add_card(slide, col2_x, Inches(3.15), col_w, Inches(1.4), WHITE,
             border_color=GREEN_MAIN, border_width=Pt(1.5))
    add_accent_bar(slide, col2_x, Inches(3.15), Inches(0.08), Inches(1.4), GREEN_MAIN)
    add_textbox(slide, col2_x + Inches(0.2), Inches(3.2), col_w, Inches(0.3),
                "C_RES  （残值回收，负项）", font_size=12, color=GREEN_MAIN, bold=True)
    add_multiline_text(slide, col2_x + Inches(0.2), Inches(3.53), col_w, Inches(0.95), [
        "• 项目结束时设备剩余价值按比例折现回收",
        "• 作为负项，抵消部分 LCC 成本",
    ], font_size=9)

    # --- C_RUN (整行，占主体) ---
    add_card(slide, Inches(0.6), Inches(4.65), Inches(12.13), Inches(2.0), WHITE,
             border_color=ORANGE, border_width=Pt(1.5))
    add_accent_bar(slide, Inches(0.6), Inches(4.65), Inches(0.08), Inches(2.0), ORANGE)
    add_textbox(slide, Inches(0.8), Inches(4.7), Inches(11), Inches(0.3),
                "C_RUN  （20 年总运行成本，占 LCC 主体）", font_size=12, color=ORANGE, bold=True)

    # C_RUN 求和公式（OMML）
    add_formula(slide, Inches(0.8), Inches(5.05), Inches(11), Inches(0.4),
                r"C_{RUN} = \sum_{td} w_{td} \cdot C_{daily}(td) \cdot 365 \times 20",
                font_size=13)

    add_multiline_text(slide, Inches(0.8), Inches(5.5), Inches(11.5), Inches(1.1), [
        "含：向电网购电费用（TOU 分时电价）",
        "    − 向电网售电收入（0.30 元/kWh，低于谷时购电）",
        "    + 碳排放税（0.05 元/kgCO₂ × 购电碳排放量）",
        "    + 失电惩罚（缺电 10 元/kWh）",
        "    + 弃光惩罚（弃光 0.1 元/kWh）",
    ], font_size=9)

    # 留白区标注
    add_textbox(slide, Inches(10.5), Inches(7.15), Inches(2.2), Inches(0.2),
                "← 粘贴：LCC构成图", font_size=8, color=LIGHT_TEXT,
                alignment=PP_ALIGN.RIGHT)

    add_slide_number(slide, 5, TOTAL_PAGES)


# ============================================================
# SLIDE 6: 约束处理 + 关键参数速查（严格按 双层架构.md）
# ============================================================
def slide_06_constraints():
    slide = new_slide()
    make_header(slide, "约束处理与关键参数速查")

    # ===== 左栏：约束处理表 =====
    add_textbox(slide, Inches(0.6), Inches(1.2), Inches(5.5), Inches(0.35),
                "约束处理", font_size=15, color=BLUE_MAIN, bold=True)

    constraint_data = [
        ["约束", "含义", "处理方式"],
        ["LER ≤ 1%", "年失电率不超过 1%", "惩罚函数：\n超出则 LCC 大幅增加"],
        ["碳排放 ≤ CB", "日购电碳排放不超过\n碳预算上限", "内层硬约束"],
        ["SOC 范围", "储能不能过充或过放", "内层硬约束"],
        ["C-rate", "充放电功率不超过\n储能物理极限", "内层硬约束"],
    ]
    add_table(slide, Inches(0.6), Inches(1.65), Inches(5.5), constraint_data,
              col_widths=[Inches(1.2), Inches(2.3), Inches(2.0)],
              font_size=10, row_height=Inches(0.5))

    # ===== 右栏：关键参数速查表 =====
    add_textbox(slide, Inches(6.6), Inches(1.2), Inches(6.2), Inches(0.35),
                "关键参数速查表", font_size=15, color=BLUE_MAIN, bold=True)

    param_data = [
        ["参数", "值", "含义"],
        ["Δt", "0.25 h (15 min)", "时间步长，每日 96 点"],
        ["T_proj", "20 年", "项目全寿命周期"],
        ["典型日", "3 类（K-means）", "权重 28% / 44% / 28%"],
        ["TOU 电价", "谷 0.35 / 平 0.70 / 峰 1.20 元/kWh", "分时购电价格"],
        ["售电价", "0.30 元/kWh", "低于谷时购电，防止套利"],
        ["碳排放因子", "0.785 kgCO₂/kWh", "每度网购电的碳排放"],
        ["碳税", "0.05 元/kgCO₂", "碳排放价格"],
        ["LER 阈值", "1%", "最大允许年失电率"],
        ["决策变量维数", "11 维", "5 E + 5 P + 1 P_grid"],
        ["每日时间点数", "96", "24h ÷ 0.25h"],
        ["项目地点", "黑龙江大庆", "光伏+负荷数据来源"],
    ]
    add_table(slide, Inches(6.6), Inches(1.65), Inches(6.2), param_data,
              col_widths=[Inches(1.5), Inches(2.7), Inches(2.0)],
              font_size=9, row_height=Inches(0.34))

    # ===== 底部信息条 =====
    add_info_bar(slide, "11 维容量决策  |  每日 96 点 × 3 典型日  |  20 年全寿命周期  |  双层分解避免 35 万维联合优化",
                 top=Inches(6.2), font_size=11)

    # 留白区标注
    add_textbox(slide, Inches(10.5), Inches(7.15), Inches(2.2), Inches(0.2),
                "← 粘贴：参数对比图", font_size=8, color=LIGHT_TEXT,
                alignment=PP_ALIGN.RIGHT)

    add_slide_number(slide, 6, TOTAL_PAGES)


# ============================================================
# SLIDE 7: 电池老化建模（严格按 for_workbuddy.md 规格）
# ============================================================
def slide_07_aging():
    slide = new_slide()
    make_header(slide, "电池老化建模：固定寿命 vs 动态寿命 — 更换成本 C_REP 的计算方式")

    # 核心问题引入
    add_textbox(slide, Inches(0.6), Inches(1.15), Inches(12.13), Inches(0.3),
                "核心问题：储能设备的更换成本 C_REP 如何计算？→ 两种模型：固定寿命（只看日历年限）vs 动态寿命（看实际使用强度）",
                font_size=11, color=MED_TEXT)

    # ===== 左栏：固定寿命模型（蓝色） =====
    left_x = Inches(0.6)
    left_w = Inches(5.9)

    add_card(slide, left_x, Inches(1.55), left_w, Inches(5.2), BLUE_LIGHT,
             border_color=BLUE_MAIN)
    add_accent_bar(slide, left_x, Inches(1.55), left_w, Inches(0.45), BLUE_MAIN)
    add_textbox(slide, left_x + Inches(0.15), Inches(1.6), left_w, Inches(0.35),
                "固定寿命模型 (Fixed Lifetime)", font_size=13, color=BLUE_MAIN, bold=True)

    # 基本假设
    add_textbox(slide, left_x + Inches(0.15), Inches(2.1), left_w, Inches(0.25),
                "基本假设：按标称日历寿命 L_cal 更换，不考虑实际使用强度（循环次数、放电深度）",
                font_size=9, color=DARK_TEXT)

    # 更换次数公式
    add_textbox(slide, left_x + Inches(0.15), Inches(2.45), left_w, Inches(0.22),
                "更换次数：", font_size=10, color=DARK_TEXT, bold=True)
    add_formula(slide, left_x + Inches(0.15), Inches(2.7), left_w, Inches(0.5),
                r"N_{repl}(ess) = \max\left(0, \left\lceil\frac{T_{proj}}{L_{cal}(ess)}\right\rceil - 1\right)",
                font_size=12)

    add_multiline_text(slide, left_x + Inches(0.15), Inches(3.25), left_w, Inches(0.5), [
        "T_proj = 20年（项目全寿命周期）  |  L_cal(ess)：标称日历寿命（年）",
        "⌈·⌉：向上取整  |  N_repl：20年内需要更换的次数",
    ], font_size=8)

    # 更换成本公式
    add_textbox(slide, left_x + Inches(0.15), Inches(3.8), left_w, Inches(0.22),
                "更换成本：", font_size=10, color=DARK_TEXT, bold=True)
    add_formula(slide, left_x + Inches(0.15), Inches(4.05), left_w, Inches(0.5),
                r"C_{REP}^{fixed} = \sum_{ess} C_{rep}^{ratio}(ess) \cdot \Big[C_{inv}^E(ess) \cdot E(ess) + C_{inv}^P(ess) \cdot P(ess)\Big] \cdot N_{repl}(ess)",
                font_size=11)

    add_multiline_text(slide, left_x + Inches(0.15), Inches(4.6), left_w, Inches(0.4), [
        "C_rep^ratio：更换成本比例（只换电芯/电堆，PCS/BMS可复用，如LFP=0.80）",
        "C_inv^E·E：容量投资  |  C_inv^P·P：功率投资",
    ], font_size=8)

    # 参数表
    add_textbox(slide, left_x + Inches(0.15), Inches(5.15), left_w, Inches(0.22),
                "参数表：", font_size=10, color=DARK_TEXT, bold=True)
    param_data = [
        ["储能", "L_cal(年)", "C_rep^ratio", "N_repl(20年)", "说明"],
        ["LFP", "10", "0.80", "1次(第10年)", "换电芯，PCS复用"],
        ["VRB", "15", "0.70", "1次", "换电解液+电堆翻新"],
        ["H2", "20", "0.60", "0次", "寿命=项目周期"],
        ["SC", "20", "0.90", "0次", "无化学反应，不老化"],
        ["FW", "20", "0.75", "0次", "换轴承+电机翻新"],
    ]
    add_table(slide, left_x + Inches(0.15), Inches(5.4), Inches(5.6), param_data,
              col_widths=[Inches(0.9), Inches(1.0), Inches(1.2), Inches(1.3), Inches(1.2)],
              font_size=8, row_height=Inches(0.22))

    # 问题
    add_highlight_box(slide, left_x + Inches(0.15), Inches(6.45), Inches(5.6), Inches(0.3),
                      "❌ 不管LFP每天循环0.5次还是2.0次，寿命都固定为10年 — 低估了高频使用场景的更换需求",
                      bg_color=RGBColor(0xFD, 0xEB, 0xEE), border_color=RED,
                      font_size=8, text_color=RED, bold=True)

    # ===== 右栏：动态寿命模型（绿色） =====
    right_x = Inches(6.8)
    right_w = Inches(5.9)

    add_card(slide, right_x, Inches(1.55), right_w, Inches(5.2), GREEN_LIGHT,
             border_color=GREEN_MAIN)
    add_accent_bar(slide, right_x, Inches(1.55), right_w, Inches(0.45), GREEN_MAIN)
    add_textbox(slide, right_x + Inches(0.15), Inches(1.6), right_w, Inches(0.35),
                "动态寿命模型 (Dynamic Lifetime)", font_size=13, color=GREEN_MAIN, bold=True)

    # 基本假设
    add_textbox(slide, right_x + Inches(0.15), Inches(2.1), right_w, Inches(0.25),
                "基本假设：寿命取决于实际使用强度，取「循环寿命」和「日历寿命」的较小值",
                font_size=9, color=DARK_TEXT)

    # 五步计算流程
    add_textbox(slide, right_x + Inches(0.15), Inches(2.45), right_w, Inches(0.22),
                "五步计算流程：", font_size=10, color=DARK_TEXT, bold=True)

    steps = [
        ("步1 可用容量", r"E_{usable}(ess) = E(ess) \times \big(SOC_{max} - SOC_{min}\big)"),
        ("步2 日等效循环次数", r"N_{cycles}^{daily} = \frac{\sum_t P_d(ess,t) \cdot \Delta t}{E(ess) \cdot (SOC_{max} - SOC_{min})}"),
        ("步3 年循环次数", r"N_{cycles}^{annual} = N_{cycles}^{daily} \times 365"),
        ("步4 循环寿命(年)", r"L_{cycle}(ess) = \frac{N_{cycle}(ess)}{N_{cycles}^{annual}(ess)}"),
        ("步5 动态寿命", r"L_{dyn}(ess) = \min\big(L_{cycle}(ess),\; L_{cal}(ess)\big)"),
    ]
    for i, (label, latex) in enumerate(steps):
        y = Inches(2.7) + Inches(0.4) * i
        add_textbox(slide, right_x + Inches(0.15), y, Inches(1.7), Inches(0.22),
                    label, font_size=8, color=GREEN_MAIN, bold=True)
        add_formula(slide, right_x + Inches(1.9), y - Inches(0.03), Inches(3.8), Inches(0.35),
                    latex, font_size=9)

    add_textbox(slide, right_x + Inches(0.15), Inches(4.75), right_w, Inches(0.2),
                "其中 P_d(ess,t) 来自内层 LP 的调度结果；N_cycle(ess) 为标称循环寿命（如 LFP=3000次）",
                font_size=8, color=MED_TEXT)

    # 数值示例
    add_textbox(slide, right_x + Inches(0.15), Inches(5.0), right_w, Inches(0.22),
                "数值示例（LFP：N_cycle=3000, L_cal=10年）：", font_size=9, color=DARK_TEXT, bold=True)
    example_data = [
        ["使用强度", "日循环(次)", "年循环(次)", "L_cycle(年)", "L_dyn(年)", "更换次数"],
        ["轻度", "0.5", "182.5", "16.4", "10(日历限制)", "1次"],
        ["中度", "1.0", "365", "8.2", "8.2", "2次"],
        ["重度", "2.0", "730", "4.1", "4.1", "4次"],
    ]
    add_table(slide, right_x + Inches(0.15), Inches(5.25), Inches(5.6), example_data,
              col_widths=[Inches(0.9), Inches(0.95), Inches(0.95), Inches(1.0), Inches(1.0), Inches(0.8)],
              font_size=8, row_height=Inches(0.2))

    # 内层LP老化感知
    add_textbox(slide, right_x + Inches(0.15), Inches(6.05), right_w, Inches(0.22),
                "内层 LP 如何感知老化：", font_size=9, color=DARK_TEXT, bold=True)
    add_formula(slide, right_x + Inches(0.15), Inches(6.3), right_w, Inches(0.35),
                r"C_{run}^{daily} = \cdots + \sum_{ess}\sum_{t=0}^{95} \big(P_c + P_d\big) \cdot \big(0.01 + \alpha_{aging}(ess)\big) \cdot \Delta t",
                font_size=9)

    # 底部：实验验证表
    add_textbox(slide, Inches(0.6), Inches(6.9), Inches(7.0), Inches(0.25),
                "实验验证：", font_size=10, color=DARK_TEXT, bold=True)
    val_data = [
        ["聚类方法", "固定寿命 LCC(万元)", "动态寿命 LCC(万元)", "增幅"],
        ["K-means", "515.01", "615.37", "+19.5%"],
        ["DBSCAN", "616.29", "721.74", "+17.1%"],
    ]
    add_table(slide, Inches(1.8), Inches(6.9), Inches(5.8), val_data,
              col_widths=[Inches(1.5), Inches(1.6), Inches(1.6), Inches(1.1)],
              font_size=8, row_height=Inches(0.2))

    # 重要前提
    add_highlight_box(slide, Inches(7.8), Inches(6.9), Inches(4.9), Inches(0.5),
                      "结论：动态寿命普遍导致 LCC 上升 17-20%，但 LFP 仍是最优储能类型。固定寿命模型是合理且保守的近似。后续所有工作基于固定寿命 + PSO",
                      bg_color=YELLOW_BG, border_color=ORANGE, font_size=9, bold=True)

    add_slide_number(slide, 7, TOTAL_PAGES)


# ============================================================
# SLIDE 8: 多目标优化（严格按 for_workbuddy.md 规格）
# ============================================================
def slide_08_multiobj():
    slide = new_slide()
    make_header(slide, "多目标优化：加权和法 + PSO 求解 Pareto 前沿")

    # ===== 第一段：三目标优化问题 =====
    add_textbox(slide, Inches(0.6), Inches(1.1), Inches(6), Inches(0.3),
                "第一段：三目标优化问题", font_size=12, color=BLUE_MAIN, bold=True)
    add_textbox(slide, Inches(0.6), Inches(1.4), Inches(12), Inches(0.25),
                "将单目标 LCC 最小化扩展为三维同时优化：", font_size=10, color=DARK_TEXT)

    # 三目标公式
    add_formula(slide, Inches(1.5), Inches(1.7), Inches(10), Inches(0.5),
                r"\min_{\mathbf{E}, \mathbf{P}, P_{grid}} \quad \begin{cases} f_1 = LCC(\mathbf{E}, \mathbf{P}, P_{grid}) & \text{全寿命周期成本 (元)} \\ f_2 = E_{CO_2}^{annual}(\mathbf{E}, \mathbf{P}, P_{grid}) & \text{年碳排放量 (kg/yr)} \\ f_3 = LER(\mathbf{E}, \mathbf{P}, P_{grid}) & \text{年失电率} \end{cases}",
                font_size=12)

    # 约束
    add_formula(slide, Inches(1.0), Inches(2.3), Inches(11), Inches(0.4),
                r"\text{s.t.} \quad LER \leq 1\% \text{ (惩罚函数)}, \quad SOC_{min} \leq SOC(t) \leq SOC_{max}, \quad P_c(t) \leq E \cdot CR_{max}, \quad P_d(t) \leq E \cdot DR_{max}, \quad \text{功率平衡 (每15min)}",
                font_size=10)

    add_textbox(slide, Inches(0.6), Inches(2.75), Inches(12), Inches(0.22),
                "决策变量：11 维（E_LFP ~ E_FW, P_LFP ~ P_FW, P_grid）",
                font_size=9, color=MED_TEXT)

    # 分隔线
    ln1 = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.6), Inches(3.05), Inches(12.13), Inches(0.02))
    ln1.fill.solid(); ln1.fill.fore_color.rgb = GRAY_BORDER; ln1.line.fill.background()

    # ===== 第二段：加权和法 — 三步建模 =====
    add_textbox(slide, Inches(0.6), Inches(3.15), Inches(8), Inches(0.3),
                "第二段：加权和法 — 三步建模", font_size=12, color=GREEN_MAIN, bold=True)

    # Step 1
    add_textbox(slide, Inches(0.6), Inches(3.5), Inches(2), Inches(0.22),
                "Step 1：计算三个原始目标值", font_size=10, color=DARK_TEXT, bold=True)
    add_textbox(slide, Inches(0.6), Inches(3.72), Inches(12), Inches(0.2),
                "外层给定 {E, P, P_grid} → 内层 LP 返回调度结果 → 外层计算：",
                font_size=9, color=MED_TEXT)

    add_formula(slide, Inches(0.6), Inches(3.95), Inches(4.0), Inches(0.35),
                r"f_1 = C_{INV} + C_{OM} + C_{REP} - C_{RES} + C_{RUN}",
                font_size=9)

    add_formula(slide, Inches(4.8), Inches(3.95), Inches(4.0), Inches(0.35),
                r"f_2 = \sum_{td=0}^{2} w_{td} \cdot \left( \sum_{t=0}^{95} P_{buy}(t) \cdot 0.785 \cdot 0.25 \right) \cdot 365",
                font_size=9)

    add_formula(slide, Inches(9.0), Inches(3.95), Inches(3.8), Inches(0.35),
                r"f_3 = \sum_{td=0}^{2} w_{td} \cdot \frac{\sum_{t} P_{short}(t) \cdot 0.25}{\sum_{t} Load(t) \cdot 0.25}",
                font_size=9)

    add_textbox(slide, Inches(0.6), Inches(4.35), Inches(12), Inches(0.2),
                "其中 Δt = 0.25h, CO₂ 排放因子 = 0.785 kgCO₂/kWh, w_td = {0.281, 0.441, 0.278}（三个典型日权重）",
                font_size=8, color=MED_TEXT)

    # Step 2
    add_textbox(slide, Inches(0.6), Inches(4.6), Inches(4), Inches(0.22),
                "Step 2：归一化到 [0, 1]（三目标量纲不同，必须归一化）", font_size=10, color=DARK_TEXT, bold=True)

    # 三个归一化公式并排（加框）
    norm_formulas = [
        (r"f_1^{norm} = \frac{LCC - 2600000}{6000000 - 2600000} = \frac{LCC - 260\text{万}}{340\text{万}}", "LCC: 260~600万元"),
        (r"f_2^{norm} = \frac{E_{CO_2}^{annual} - 0}{140000 - 0} = \frac{E_{CO_2}^{annual}}{140000 \text{ (kg/yr)}}", "CO₂: 0~140000 kg/yr"),
        (r"f_3^{norm} = \frac{LER - 0}{0.05 - 0} = \frac{LER}{0.05}", "LER: 0~5%"),
    ]
    for i, (latex, desc) in enumerate(norm_formulas):
        x = Inches(0.6) + Inches(4.3) * i
        add_card(slide, x, Inches(4.9), Inches(4.0), Inches(0.9), GREEN_LIGHT,
                 border_color=GREEN_MAIN, border_width=Pt(1), shadow=False)
        add_formula(slide, x + Inches(0.1), Inches(4.95), Inches(3.8), Inches(0.45),
                    latex, font_size=10)
        add_textbox(slide, x + Inches(0.1), Inches(5.45), Inches(3.8), Inches(0.2),
                    desc, font_size=8, color=MED_TEXT, alignment=PP_ALIGN.CENTER)

    add_textbox(slide, Inches(0.6), Inches(5.85), Inches(12), Inches(0.2),
                "归一化基准来源：CB 扫描 12 点的经验范围（LCC 260~600 万元, CO₂ 0~140 t/yr = 0~140000 kg/yr, LER 0~5%）",
                font_size=8, color=MED_TEXT)

    # Step 3
    add_textbox(slide, Inches(0.6), Inches(6.1), Inches(4), Inches(0.22),
                "Step 3：线性加权求和", font_size=10, color=DARK_TEXT, bold=True)

    add_formula(slide, Inches(1.0), Inches(6.35), Inches(11), Inches(0.4),
                r"\min_{\mathbf{E}, \mathbf{P}, P_{grid}} \; F(w_1, w_2, w_3) = w_1 \cdot f_1^{norm} + w_2 \cdot f_2^{norm} + w_3 \cdot f_3^{norm}",
                font_size=13)

    add_formula(slide, Inches(1.0), Inches(6.75), Inches(11), Inches(0.3),
                r"\text{s.t.} \quad w_1 + w_2 + w_3 = 1.0, \quad w_i \in \{0.0,\; 0.2,\; 0.4,\; 0.6,\; 0.8,\; 1.0\}",
                font_size=10)

    # 底部关键参数条
    add_info_bar(slide, "21 组权重  |  每组 PSO pop=15 gen=15  |  6 进程并行  |  归一化基准来自 CB 先验扫描  |  外层 11 维 + 内层 LP 不变",
                 top=Inches(7.1), font_size=10)

    add_slide_number(slide, 8, TOTAL_PAGES)


# ============================================================
# SLIDE 9: 致谢
# ============================================================
def slide_09_thanks():
    slide = new_slide(BLUE_MAIN)

    for y in [0, SLIDE_H - Inches(0.08)]:
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, y, SLIDE_W, Inches(0.08))
        bar.fill.solid(); bar.fill.fore_color.rgb = RGBColor(0xF4, 0xD3, 0x5E)
        bar.line.fill.background()

    add_textbox(slide, Inches(1), Inches(2.5), Inches(11.3), Inches(1.0),
                "感谢聆听", font_size=48, color=WHITE, bold=True, alignment=PP_ALIGN.CENTER)

    add_textbox(slide, Inches(1), Inches(3.8), Inches(11.3), Inches(0.6),
                "含多类型储能的光伏微电网双层优化配置", font_size=22,
                color=RGBColor(0xCA, 0xDC, 0xFC), alignment=PP_ALIGN.CENTER)

    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(5.5), Inches(4.6), Inches(2.3), Inches(0.03))
    ln.fill.solid(); ln.fill.fore_color.rgb = RGBColor(0xF4, 0xD3, 0x5E)
    ln.line.fill.background()

    add_textbox(slide, Inches(1), Inches(5.0), Inches(11.3), Inches(0.4),
                "请各位老师批评指正", font_size=16,
                color=RGBColor(0x9C, 0xB4, 0xD0), alignment=PP_ALIGN.CENTER)


def main():
    print("Generating PPT (9页, 双层架构拆3页)...")

    slide_01_title()
    print("  Slide 1: 封面 - OK")
    slide_02_cleaning()
    print("  Slide 2: 数据清洗 Z-score + 3σ - OK")
    slide_03_clustering()
    print("  Slide 3: 聚类方法对比 - OK")
    slide_04_arch()
    print("  Slide 4: 双层架构流程图 - OK")
    slide_05_lcc()
    print("  Slide 5: LCC分解 - OK")
    slide_06_constraints()
    print("  Slide 6: 约束+参数 - OK")
    slide_07_aging()
    print("  Slide 7: 电池老化建模 - OK")
    slide_08_multiobj()
    print("  Slide 8: 多目标优化 - OK")
    slide_09_thanks()
    print("  Slide 9: 致谢 - OK")

    prs.save(OUTPUT_PATH)
    print(f"\nPPT saved to: {OUTPUT_PATH}")
    print(f"Total slides: {len(prs.slides)}")
    print(f"File size: {os.path.getsize(OUTPUT_PATH):,} bytes")


if __name__ == "__main__":
    main()
