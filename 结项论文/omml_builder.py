"""
MathML → OMML 转换器
将 latex2mathml 生成的 MathML 转换为 Word OMML 格式，实现公式正确渲染
"""
import xml.etree.ElementTree as ET
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy
import re

MATHML_NS = 'http://www.w3.org/1998/Math/MathML'
OMML_NS = 'http://schemas.openxmlformats.org/officeDocument/2006/math'

# MathML operator → Unicode mapping for OMML
OPERATOR_MAP = {
    '=': '=',
    '+': '+',
    '−': '−',  # minus sign
    '×': '×',
    '·': '·',
    '≤': '≤',
    '≥': '≥',
    '<': '<',
    '>': '>',
    '−': '−',
}

def _text_in_mathml(elem):
    """Extract all text content from a MathML element"""
    texts = []
    if elem.text:
        texts.append(elem.text)
    for child in elem:
        texts.append(_text_in_mathml(child))
        if child.tail:
            texts.append(child.tail)
    return ''.join(texts)

def _tag(elem):
    """Get local tag name without namespace"""
    tag = elem.tag
    if '}' in tag:
        return tag.split('}', 1)[1]
    return tag

def mathml_to_omml(mathml_str):
    """Convert MathML string to OMML XML element tree"""
    # Parse MathML
    mathml_str = mathml_str.strip()
    # Fix common encoding issues
    mathml_str = mathml_str.replace('&#x0003D;', '=')  # = sign
    mathml_str = mathml_str.replace('&#x0002B;', '+')
    mathml_str = mathml_str.replace('&#x02212;', '−')  # minus
    mathml_str = mathml_str.replace('&#x000D7;', '×')  # multiplication
    mathml_str = mathml_str.replace('&#x022C5;', '·')  # dot
    mathml_str = mathml_str.replace('&#x02264;', '≤')  # leq
    mathml_str = mathml_str.replace('&#x02265;', '≥')  # geq
    mathml_str = mathml_str.replace('&#x02061;', '')

    # Parse XML
    root = ET.fromstring(mathml_str)

    # Check if it's a display math (has mstyle with displaystyle)
    is_display = False

    # Find the actual math content
    math_elem = root
    if _tag(root) == 'math':
        # Find first child that's not semantics
        for child in root:
            if _tag(child) == 'semantics':
                for sc in child:
                    if _tag(sc) == 'mrow':
                        math_elem = sc
                        break
                break
            elif _tag(child) in ('mrow', 'mstyle'):
                math_elem = child
                break
            elif _tag(child) not in ('mprescripts', 'none'):
                math_elem = child
                break

    # Create OMML oMath element
    omml_math = OxmlElement('m:oMath')

    # Convert recursively
    convert_element(math_elem, omml_math)

    return omml_math

def convert_element(ml_elem, omml_parent, is_sub_sup_base=False):
    """Recursively convert MathML element to OMML"""
    tag = _tag(ml_elem)

    if tag == 'mrow':
        # Just a container - convert children directly
        for child in ml_elem:
            convert_element(child, omml_parent)
        return

    elif tag == 'mstyle':
        # Style wrapper - convert children
        for child in ml_elem:
            convert_element(child, omml_parent)
        return

    elif tag == 'mi':
        # Identifier
        text = _text_in_mathml(ml_elem)
        if text:
            r = _make_omml_run(omml_parent, text)

    elif tag == 'mn':
        # Number
        text = _text_in_mathml(ml_elem)
        if text:
            r = _make_omml_run(omml_parent, text)

    elif tag == 'mo':
        # Operator
        text = _text_in_mathml(ml_elem)
        text = text.strip()
        # Normalize operators
        op_map = {
            '=': '=', '+': '+',
            '−': '−', '-': '−',
            '×': '×', '·': '·',
            '≤': '≤', '≥': '≥',
            '<': '<', '>': '>',
            '(': '(', ')': ')',
            '[': '[', ']': ']',
            '{': '{', '}': '}',
            ',': ',', '.': '.',
            '∑': '∑', '∫': '∫',
            '⌈': '⌈', '⌉': '⌉',
        }
        text = op_map.get(text, text)
        if text:
            r = _make_omml_run(omml_parent, text)

    elif tag == 'mtext':
        text = _text_in_mathml(ml_elem)
        if text:
            r = _make_omml_run(omml_parent, text)

    elif tag == 'msub':
        # Subscript: base_sub
        sSub = OxmlElement('m:sSub')
        omml_parent.append(sSub)
        # Base
        base_elem = OxmlElement('m:e')
        sSub.append(base_elem)
        children = list(ml_elem)
        if len(children) >= 1:
            convert_element(children[0], base_elem, is_sub_sup_base=True)
        # Subscript
        sub_elem = OxmlElement('m:sub')
        sSub.append(sub_elem)
        if len(children) >= 2:
            convert_element(children[1], sub_elem)

    elif tag == 'msup':
        # Superscript
        sSup = OxmlElement('m:sSup')
        omml_parent.append(sSup)
        base_elem = OxmlElement('m:e')
        sSup.append(base_elem)
        children = list(ml_elem)
        if len(children) >= 1:
            convert_element(children[0], base_elem, is_sub_sup_base=True)
        sup_elem = OxmlElement('m:sup')
        sSup.append(sup_elem)
        if len(children) >= 2:
            convert_element(children[1], sup_elem)

    elif tag == 'msubsup':
        # Subscript + Superscript
        sSubSup = OxmlElement('m:sSubSup')
        omml_parent.append(sSubSup)
        base_elem = OxmlElement('m:e')
        sSubSup.append(base_elem)
        children = list(ml_elem)
        if len(children) >= 1:
            convert_element(children[0], base_elem, is_sub_sup_base=True)
        sub_elem = OxmlElement('m:sub')
        sSubSup.append(sub_elem)
        if len(children) >= 2:
            convert_element(children[1], sub_elem)
        sup_elem = OxmlElement('m:sup')
        sSubSup.append(sup_elem)
        if len(children) >= 3:
            convert_element(children[2], sup_elem)

    elif tag == 'mfrac':
        # Fraction
        f = OxmlElement('m:f')
        omml_parent.append(f)
        children = list(ml_elem)
        # Numerator
        num = OxmlElement('m:num')
        f.append(num)
        if len(children) >= 1:
            convert_element(children[0], num)
        # Denominator
        den = OxmlElement('m:den')
        f.append(den)
        if len(children) >= 2:
            convert_element(children[1], den)

    elif tag == 'munder':
        # Underscript (used for sums)
        children = list(ml_elem)
        # Check if base is mo with ∑
        is_sum = False
        if len(children) >= 1 and _tag(children[0]) == 'mo':
            txt = _text_in_mathml(children[0]).strip()
            if txt in ('∑', 'Σ'):
                is_sum = True

        if is_sum and len(children) >= 2:
            # Summation: use nary with subscript
            nary = OxmlElement('m:nary')
            omml_parent.append(nary)

            # Nary properties
            naryPr = OxmlElement('m:naryPr')
            nary.append(naryPr)
            chr_elem = OxmlElement('m:chr')
            chr_elem.set(qn('m:val'), '∑')
            naryPr.append(chr_elem)
            limLoc = OxmlElement('m:limLoc')
            limLoc.set(qn('m:val'), 'undOvr')
            naryPr.append(limLoc)

            # Subscript (lower limit)
            sub_elem = OxmlElement('m:sub')
            nary.append(sub_elem)
            convert_element(children[1], sub_elem)

            # Superscript (upper limit)
            sup_elem = OxmlElement('m:sup')
            nary.append(sup_elem)
            if len(children) >= 3:
                convert_element(children[2], sup_elem)
            else:
                # No upper limit, use empty run
                _make_omml_run(sup_elem, '')

            # Base (what's being summed)
            base_elem = OxmlElement('m:e')
            # The base of sum is empty (it's the sum operator itself)
            nary.append(base_elem)
        else:
            # Generic underscript
            limLow = OxmlElement('m:limLow')
            omml_parent.append(limLow)
            base_elem = OxmlElement('m:e')
            limLow.append(base_elem)
            if len(children) >= 1:
                convert_element(children[0], base_elem)
            lim = OxmlElement('m:lim')
            limLow.append(lim)
            if len(children) >= 2:
                convert_element(children[1], lim)

    elif tag == 'mover':
        # Overscript (used for overline/bar)
        children = list(ml_elem)
        if len(children) >= 2 and _tag(children[1]) == 'mo':
            accent_text = _text_in_mathml(children[1]).strip()
            if accent_text in ('¯', '̅', '—'):
                # Bar accent
                acc = OxmlElement('m:acc')
                omml_parent.append(acc)
                accPr = OxmlElement('m:accPr')
                acc.append(accPr)
                chr_e = OxmlElement('m:chr')
                chr_e.set(qn('m:val'), '̅')
                accPr.append(chr_e)
                base_e = OxmlElement('m:e')
                acc.append(base_e)
                if len(children) >= 1:
                    convert_element(children[0], base_e)
            else:
                # Generic
                for child in ml_elem:
                    convert_element(child, omml_parent)
        else:
            for child in ml_elem:
                convert_element(child, omml_parent)

    elif tag == 'mfenced':
        # Parenthesized expression
        d = OxmlElement('m:d')
        omml_parent.append(d)
        dPr = OxmlElement('m:dPr')
        d.append(dPr)
        begChr = OxmlElement('m:begChr')
        begChr.set(qn('m:val'), ml_elem.get('open', '('))
        dPr.append(begChr)
        endChr = OxmlElement('m:endChr')
        endChr.set(qn('m:val'), ml_elem.get('close', ')'))
        dPr.append(endChr)
        # Content
        e = OxmlElement('m:e')
        d.append(e)
        for child in ml_elem:
            convert_element(child, e)

    elif tag == 'mtable':
        # Matrix/array - convert to rows
        for child in ml_elem:
            if _tag(child) == 'mtr':
                for cell in child:
                    convert_element(cell, omml_parent)

    elif tag == 'mtr':
        for child in ml_elem:
            convert_element(child, omml_parent)

    elif tag == 'mtd':
        for child in ml_elem:
            convert_element(child, omml_parent)

    elif tag in ('mspace', 'mprescripts', 'none', 'semantics', 'annotation'):
        # Skip these
        pass

    elif tag == 'math':
        for child in ml_elem:
            if _tag(child) != 'semantics':
                convert_element(child, omml_parent)
            else:
                for sc in child:
                    if _tag(sc) not in ('annotation', 'annotation-xml'):
                        convert_element(sc, omml_parent)

    else:
        # Unknown element - try to convert children
        for child in ml_elem:
            if isinstance(child, ET.Element):
                convert_element(child, omml_parent)

def _make_omml_run(parent, text):
    """Create an OMML run element with text"""
    r = OxmlElement('m:r')
    parent.append(r)
    t = OxmlElement('m:t')
    t.text = str(text)
    # Set xml:space="preserve" for whitespace
    t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    r.append(t)
    return r


def latex_to_omml(latex_str):
    """Convert LaTeX to OMML via latex2mathml"""
    from latex2mathml import converter
    mathml_str = converter.convert(latex_str)
    return mathml_to_omml(mathml_str)


def insert_equation(paragraph, latex_str):
    """Insert a standalone equation (OMML) into a Word paragraph (centered).
    Returns the paragraph for chaining."""
    try:
        omml_elem = latex_to_omml(latex_str)
        # Add as a math run to the paragraph
        run = paragraph.add_run()
        run._element.append(omml_elem)
        return paragraph
    except Exception as e:
        # Fallback: insert as text
        print(f"  [WARNING] Formula conversion failed: {e}")
        print(f"    LaTeX: {latex_str[:80]}...")
        run = paragraph.add_run(f' [{latex_str}] ')
        run.font.size = paragraph.runs[0].font.size if paragraph.runs else None
        return paragraph


def insert_inline_equation(paragraph, latex_str):
    """Insert an inline equation (OMML) into a paragraph at current position.
    Unlike insert_equation, this does NOT change the paragraph alignment.
    Use this for inserting math symbols within body text.
    Returns the Run object for the equation (useful for chaining)."""
    try:
        omml_elem = latex_to_omml(latex_str)
        run = paragraph.add_run()
        run._element.append(omml_elem)
        return run
    except Exception as e:
        # Fallback: insert as italic text
        print(f"  [WARNING] Inline formula failed: {e}, LaTeX: {latex_str[:60]}...")
        run = paragraph.add_run(f' {latex_str} ')
        run.italic = True
        return run


def add_body_with_inline(doc, segments):
    """Add a body paragraph with mixed text and inline equations.

    segments: list of tuples or strings.
        - str: plain text (宋体小四)
        - (latex_str, True): inline OMML equation
    Example:
        add_body_with_inline(doc, [
            '光伏出力具有波动性，时间步长',
            (r'\Delta t = 0.25\text{h}', True),
            '，每日共96个时间点。'
        ])
    """
    from docx.shared import Pt
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    para = doc.add_paragraph()
    # Set paragraph formatting (same as add_body)
    pPr = para._p.get_or_add_pPr()
    spacing_elem = pPr.find(qn('w:spacing'))
    if spacing_elem is None:
        spacing_elem = OxmlElement('w:spacing')
        pPr.append(spacing_elem)
    spacing_elem.set(qn('w:line'), str(int(1.2 * 240)))
    spacing_elem.set(qn('w:lineRule'), 'auto')
    ind = pPr.find(qn('w:ind'))
    if ind is None:
        ind = OxmlElement('w:ind')
        pPr.append(ind)
    ind.set(qn('w:firstLine'), '480')
    para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for seg in segments:
        if isinstance(seg, str):
            # Plain text
            run = para.add_run(seg)
            run.font.name = '宋体'
            run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
            run.font.size = Pt(12)
        elif isinstance(seg, tuple) and len(seg) == 2:
            latex_str, is_math = seg
            if is_math:
                insert_inline_equation(para, latex_str)
            else:
                run = para.add_run(latex_str)
                run.font.name = '宋体'
                run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
                run.font.size = Pt(12)
    return para
