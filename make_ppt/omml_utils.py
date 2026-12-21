#!/usr/bin/env python3
"""
omml_utils.py - OMML (Office Math Markup Language) formula injection utilities

Pipeline: LaTeX -> MathML (via latex2mathml) -> OMML (via MML2OMML.XSL XSLT)
          -> inject into python-pptx slide as native editable PowerPoint formula.

Usage:
    from omml_utils import add_formula
    add_formula(slide, Inches(1), Inches(2), Inches(8), Inches(0.8), r"a^2+b^2=c^2")
"""

import copy
import latex2mathml.converter
from lxml import etree

# ===== Namespace constants =====
A14_NS = "http://schemas.microsoft.com/office/drawing/2010/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"

# ===== Load XSLT transform (do this once at module load) =====
_XSL_PATH = r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL"
_xsl_doc = etree.parse(_XSL_PATH)
_xsl_transform = etree.XSLT(_xsl_doc)


def latex_to_omml(latex_str):
    """Convert a LaTeX string to an OMML XML element (m:oMath or m:oMathPara).

    Args:
        latex_str: LaTeX formula, e.g. r"a^2 + b^2 = c^2"

    Returns:
        lxml etree Element: the <m:oMath> or <m:oMathPara> element (deep copy)
    """
    # LaTeX -> MathML
    mathml_str = latex2mathml.converter.convert(latex_str)
    mathml_doc = etree.fromstring(mathml_str.encode("utf-8"))

    # MathML -> OMML via XSLT
    omml_result = _xsl_transform(mathml_doc)
    omml_root = omml_result.getroot()

    return copy.deepcopy(omml_root)


def add_formula_to_paragraph(p_elem, latex_str):
    """Add an OMML formula to a paragraph element (<a:p>).

    Args:
        p_elem: the <a:p> lxml element (e.g. text_frame.paragraphs[0]._p)
        latex_str: LaTeX formula string

    Returns:
        The created <a14:m> element
    """
    omml_elem = latex_to_omml(latex_str)

    # Create <a14:m> wrapper and append OMML content
    a14_m = etree.SubElement(p_elem, "{%s}m" % A14_NS)
    a14_m.append(omml_elem)

    return a14_m


def add_formula(slide, left, top, width, height, latex_str, font_size=14,
                align="center"):
    """Create a textbox on the slide containing an OMML formula.

    Args:
        slide: python-pptx Slide object
        left, top, width, height: position and size (EMU or Inches)
        latex_str: LaTeX formula string
        font_size: font size in points (for surrounding text, not the formula itself)
        align: "center", "left", or "right"

    Returns:
        The created textbox Shape
    """
    from pptx.enum.text import PP_ALIGN

    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True

    # Remove default margins for tighter layout
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0

    p = tf.paragraphs[0]
    if align == "center":
        p.alignment = PP_ALIGN.CENTER
    elif align == "right":
        p.alignment = PP_ALIGN.RIGHT

    p_elem = p._p
    add_formula_to_paragraph(p_elem, latex_str)

    return txBox


def add_formula_run(text_frame, latex_str, first_paragraph=False):
    """Add a formula to an existing text frame (append to current paragraph
    or create a new one).

    Args:
        text_frame: python-pptx TextFrame
        latex_str: LaTeX formula string
        first_paragraph: if True, use the first (existing) paragraph;
                         if False, add a new paragraph
    """
    if first_paragraph and len(text_frame.paragraphs) > 0:
        p = text_frame.paragraphs[0]
    else:
        p = text_frame.add_paragraph()

    p_elem = p._p
    add_formula_to_paragraph(p_elem, latex_str)

    return p


def add_mixed_paragraph(text_frame, text_before, latex_str, text_after="",
                        first_paragraph=False):
    """Add a paragraph with text + formula + text (inline formula).

    Args:
        text_frame: python-pptx TextFrame
        text_before: text before the formula
        latex_str: LaTeX formula string
        text_after: text after the formula
        first_paragraph: if True, use the first paragraph
    """
    from pptx.util import Pt

    if first_paragraph and len(text_frame.paragraphs) > 0:
        p = text_frame.paragraphs[0]
    else:
        p = text_frame.add_paragraph()

    # Add text before formula
    if text_before:
        run = p.add_run()
        run.text = text_before

    # Add formula
    p_elem = p._p
    add_formula_to_paragraph(p_elem, latex_str)

    # Add text after formula
    if text_after:
        run = p.add_run()
        run.text = text_after

    return p
