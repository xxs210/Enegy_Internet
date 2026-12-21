#!/usr/bin/env python3
"""
style_utils.py - Visual style and layout utilities for PPT generation

Provides color constants, card/table/textbox helpers with the academic style
specified in for_workbuddy.md: blue #2166AC primary, green #27AE60 secondary.
"""

from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
import os

# ===== Color Palette (from for_workbuddy.md) =====
BLUE_MAIN   = RGBColor(0x21, 0x66, 0xAC)   # #2166AC - primary blue
GREEN_MAIN  = RGBColor(0x27, 0xAE, 0x60)   # #27AE60 - secondary green
WHITE       = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT_BG    = RGBColor(0xF5, 0xF7, 0xFA)   # #F5F7FA - light gray background
CARD_BG     = RGBColor(0xFF, 0xFF, 0xFF)   # white card
DARK_TEXT   = RGBColor(0x1E, 0x29, 0x3B)   # #1E293B - dark text
MED_TEXT    = RGBColor(0x47, 0x55, 0x69)   # #475569 - medium text
LIGHT_TEXT  = RGBColor(0x94, 0xA3, 0xB8)   # #94A3B8 - light text
BLUE_LIGHT  = RGBColor(0xE3, 0xF2, 0xFD)   # light blue card bg
GREEN_LIGHT = RGBColor(0xE8, 0xF5, 0xE9)   # light green card bg
BLUE_DARK   = RGBColor(0x1A, 0x4B, 0x8C)   # darker blue
ORANGE      = RGBColor(0xD9, 0x77, 0x06)   # warning orange
RED         = RGBColor(0xDC, 0x26, 0x26)   # alert red
YELLOW_BG   = RGBColor(0xFF, 0xF8, 0xE1)   # highlight yellow bg
GRAY_BORDER = RGBColor(0xD1, 0xD5, 0xDB)   # table border gray

# Slide dimensions (16:9)
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

# Fonts
FONT_CN = "Microsoft YaHei"
FONT_EN = "Calibri"
FONT_MONO = "Consolas"


def set_bg(slide, color=WHITE):
    """Set slide background color."""
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_top_bar(slide, color=BLUE_MAIN, height=Inches(0.06)):
    """Add a thin colored bar at the top of the slide."""
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape


def add_section_header(slide, title, subtitle=None, title_color=BLUE_MAIN):
    """Add a standard section header: top bar + title + optional subtitle.

    Returns the y-position after the header (where content can start).
    """
    add_top_bar(slide, BLUE_MAIN)

    txBox = slide.shapes.add_textbox(Inches(0.6), Inches(0.25), Inches(12), Inches(0.65))
    p = txBox.text_frame.paragraphs[0]
    run = p.add_run()
    run.text = title
    run.font.size = Pt(28)
    run.font.color.rgb = title_color
    run.font.bold = True
    run.font.name = FONT_CN

    y_after = Inches(0.95)
    if subtitle:
        txBox2 = slide.shapes.add_textbox(Inches(0.6), Inches(0.85), Inches(12), Inches(0.35))
        p2 = txBox2.text_frame.paragraphs[0]
        run2 = p2.add_run()
        run2.text = subtitle
        run2.font.size = Pt(13)
        run2.font.color.rgb = MED_TEXT
        run2.font.name = FONT_CN
        y_after = Inches(1.25)

    return y_after


def add_card(slide, left, top, width, height, fill_color=CARD_BG,
             border_color=None, border_width=Pt(1.5), shadow=True,
             corner_radius=None):
    """Add a rounded rectangle card with optional shadow and border.

    Returns the shape.
    """
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color

    if border_color:
        shape.line.color.rgb = border_color
        shape.line.width = border_width
    else:
        shape.line.fill.background()

    # Shadow
    if shadow:
        sp = shape._element.spPr
        effectLst = sp.makeelement(qn("a:effectLst"), {})
        outerShdw = effectLst.makeelement(qn("a:outerShdw"), {
            "blurRad": "40000",
            "dist": "20000",
            "dir": "5400000",
            "rotWithShape": "0"
        })
        clr = outerShdw.makeelement(qn("a:srgbClr"), {"val": "000000"})
        alpha = clr.makeelement(qn("a:alpha"), {"val": "20000"})
        clr.append(alpha)
        outerShdw.append(clr)
        effectLst.append(outerShdw)
        sp.append(effectLst)

    # Corner radius
    if corner_radius is not None:
        shape.adjustments[0] = corner_radius

    return shape


def add_accent_bar(slide, left, top, width, height, color=BLUE_MAIN):
    """Add a small accent rectangle (e.g. left border accent on a card)."""
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape


def add_textbox(slide, left, top, width, height, text, font_size=14,
                color=DARK_TEXT, bold=False, font_name=FONT_CN,
                alignment=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP,
                line_spacing=None):
    """Add a simple textbox with single-style text.

    Returns the textbox shape.
    """
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(2)
    tf.margin_right = Pt(2)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)
    tf.vertical_anchor = valign

    p = tf.paragraphs[0]
    p.alignment = alignment
    if line_spacing:
        p.space_after = Pt(line_spacing)

    run = p.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.name = font_name

    return txBox


def add_multiline_text(slide, left, top, width, height, lines,
                       font_size=12, color=DARK_TEXT, font_name=FONT_CN,
                       alignment=PP_ALIGN.LEFT, line_spacing=1.15):
    """Add a textbox with multiple lines, each line is (text, opts_dict).

    lines: list of strings OR list of (text, opts) tuples
           opts can have: bold, color, size, font_name
    """
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(3)
    tf.margin_right = Pt(3)
    tf.margin_top = Pt(3)
    tf.margin_bottom = Pt(3)

    for i, item in enumerate(lines):
        if isinstance(item, str):
            text, opts = item, {}
        else:
            text, opts = item

        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()

        p.alignment = alignment
        p.space_after = Pt(font_size * (line_spacing - 1))

        run = p.add_run()
        run.text = text
        run.font.size = Pt(opts.get("size", font_size))
        run.font.color.rgb = opts.get("color", color)
        run.font.bold = opts.get("bold", False)
        run.font.name = opts.get("font_name", font_name)

    return txBox


def add_rich_text(slide, left, top, width, height, segments,
                  alignment=PP_ALIGN.LEFT, line_spacing=1.15, font_size=12):
    """Add a textbox with rich text (multiple runs in one paragraph).

    segments: list of (text, opts) tuples for inline runs
    """
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(3)
    tf.margin_right = Pt(3)

    p = tf.paragraphs[0]
    p.alignment = alignment
    p.space_after = Pt(font_size * (line_spacing - 1))

    for text, opts in segments:
        run = p.add_run()
        run.text = text
        run.font.size = Pt(opts.get("size", font_size))
        run.font.color.rgb = opts.get("color", DARK_TEXT)
        run.font.bold = opts.get("bold", False)
        run.font.name = opts.get("font_name", FONT_CN)

    return txBox


def add_table(slide, left, top, width, data, col_widths=None,
              header_color=BLUE_MAIN, header_text_color=WHITE,
              font_size=11, row_height=Inches(0.32),
              alt_row_colors=(WHITE, LIGHT_BG),
              highlight_rows=None, highlight_color=GREEN_LIGHT):
    """Add an editable table with styled header and alternating rows.

    Args:
        data: 2D list of strings (first row = header)
        col_widths: list of widths (Inches) for each column
        header_color: background color of header row
        font_size: font size for body cells
        row_height: height of each row
        alt_row_colors: tuple of (even_row_color, odd_row_color)
        highlight_rows: set of row indices (0-based, excluding header) to highlight
        highlight_color: color for highlighted rows
    """
    nrows = len(data)
    ncols = len(data[0]) if data else 0
    height = row_height * nrows

    table_shape = slide.shapes.add_table(nrows, ncols, left, top, width, height)
    table = table_shape.table

    # Set column widths
    if col_widths:
        for i, w in enumerate(col_widths):
            table.columns[i].width = w

    # Set row heights
    for i in range(nrows):
        table.rows[i].height = row_height

    if highlight_rows is None:
        highlight_rows = set()

    for r, row_data in enumerate(data):
        for c, cell_text in enumerate(row_data):
            cell = table.cell(r, c)
            cell.text = cell_text
            for p in cell.text_frame.paragraphs:
                p.font.size = Pt(font_size if r > 0 else font_size)
                p.font.name = FONT_CN
                p.font.bold = (r == 0)
                p.font.color.rgb = header_text_color if r == 0 else DARK_TEXT
                p.alignment = PP_ALIGN.CENTER

            # Cell fill
            cell.fill.solid()
            if r == 0:
                cell.fill.fore_color.rgb = header_color
            elif (r - 1) in highlight_rows:
                cell.fill.fore_color.rgb = highlight_color
            else:
                cell.fill.fore_color.rgb = alt_row_colors[r % 2]

            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Pt(4)
            cell.margin_right = Pt(4)
            cell.margin_top = Pt(2)
            cell.margin_bottom = Pt(2)

    # Remove default table style banding
    tbl = table._tbl
    tblPr = tbl.find(qn("a:tblPr"))
    if tblPr is not None:
        tblPr.set("firstRow", "0")
        tblPr.set("bandRow", "0")

    return table_shape


def add_image(slide, image_path, left, top, width=None, height=None):
    """Add an image to the slide. Returns the picture shape."""
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found: {image_path}")
    if width and height:
        return slide.shapes.add_picture(image_path, left, top, width, height)
    elif width:
        return slide.shapes.add_picture(image_path, left, top, width=width)
    elif height:
        return slide.shapes.add_picture(image_path, left, top, height=height)
    else:
        return slide.shapes.add_picture(image_path, left, top)


def add_info_bar(slide, text, left=Inches(0.6), top=None, width=Inches(12.13),
                 height=Inches(0.42), bg_color=BLUE_MAIN, text_color=WHITE,
                 font_size=11, bottom=True):
    """Add an info bar at the bottom (or specified position) of the slide."""
    if top is None:
        top = SLIDE_H - height - Inches(0.15)

    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = bg_color
    shape.line.fill.background()

    tf = shape.text_frame
    tf.margin_left = Pt(8)
    tf.margin_right = Pt(8)
    tf.margin_top = Pt(2)
    tf.margin_bottom = Pt(2)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.color.rgb = text_color
    run.font.name = FONT_CN

    return shape


def add_highlight_box(slide, left, top, width, height, text,
                      bg_color=YELLOW_BG, border_color=ORANGE,
                      font_size=11, text_color=DARK_TEXT, bold=False):
    """Add a highlighted info box (e.g. for key insights)."""
    shape = add_card(slide, left, top, width, height,
                     fill_color=bg_color, border_color=border_color,
                     border_width=Pt(1), shadow=False)

    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Pt(6)
    tf.margin_right = Pt(6)
    tf.margin_top = Pt(4)
    tf.margin_bottom = Pt(4)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE

    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = text
    run.font.size = Pt(font_size)
    run.font.color.rgb = text_color
    run.font.bold = bold
    run.font.name = FONT_CN

    return shape


def add_arrow(slide, left, top, width, height=Inches(0.3), color=BLUE_MAIN,
              direction="down"):
    """Add an arrow shape (down by default)."""
    if direction == "down":
        shape = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, left, top, width, height)
    elif direction == "right":
        shape = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, left, top, width, height)
    else:
        shape = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, left, top, width, height)

    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    return shape


def add_slide_number(slide, num, total=18):
    """Add a slide number at the bottom right."""
    txBox = slide.shapes.add_textbox(
        SLIDE_W - Inches(1.2), SLIDE_H - Inches(0.4), Inches(1), Inches(0.3))
    p = txBox.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    run = p.add_run()
    run.text = f"{num}/{total}"
    run.font.size = Pt(9)
    run.font.color.rgb = LIGHT_TEXT
    run.font.name = FONT_EN
    return txBox
