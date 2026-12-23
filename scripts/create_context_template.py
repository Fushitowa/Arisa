"""Rebuild the Word style template. Requires python-docx only for this task."""

from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

document = Document()
section = document.sections[0]
section.top_margin = section.bottom_margin = Inches(1)
section.left_margin = section.right_margin = Inches(1)
for name in ("Normal", "Title", "Heading 1", "Heading 2", "List Bullet"):
    style = document.styles[name]
    style.font.name = "Times New Roman"
    style.font.color.rgb = RGBColor.from_string("000000")
    style.font.size = Pt(12)
    fonts = style.element.get_or_add_rPr().rFonts
    for attribute in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        fonts.attrib.pop(qn("w:" + attribute), None)
document.styles["Title"].font.size = Pt(18)
document.styles["Heading 1"].font.size = Pt(15)
document.styles["Heading 2"].font.size = Pt(13)
normal = document.styles["Normal"].paragraph_format
normal.line_spacing = 1.1
normal.space_after = Pt(6)
for border in document.styles["Title"].element.xpath("./w:pPr/w:pBdr"):
    border.getparent().remove(border)
target = Path(__file__).resolve().parent / "templates" / "arisa-context.docx"
target.parent.mkdir(parents=True, exist_ok=True)
document.save(target)
