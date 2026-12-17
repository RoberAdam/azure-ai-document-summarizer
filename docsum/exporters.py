"""Export the result as TXT or PDF (Polish characters work thanks to the bundled DejaVu font)."""
import os
import re
import tempfile
from datetime import datetime
from xml.sax.saxutils import escape

FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")


def _stamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def export_txt(summary_markdown: str, source_name: str, out_dir: str = None) -> str:
    out_dir = out_dir or tempfile.mkdtemp()
    path = os.path.join(out_dir, f"summary_{_stamp()}.txt")
    text = re.sub(r"^##\s*", "", summary_markdown, flags=re.M)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(f"Source: {source_name}\n\n{text}\n")
    return path


def export_pdf(summary_markdown: str, source_name: str, out_dir: str = None) -> str:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    for name, file in (("DejaVu", "DejaVuSans.ttf"), ("DejaVu-Bold", "DejaVuSans-Bold.ttf")):
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, os.path.join(FONT_DIR, file)))
    title = ParagraphStyle("t", fontName="DejaVu-Bold", fontSize=16, spaceAfter=6)
    head = ParagraphStyle("h", fontName="DejaVu-Bold", fontSize=13, spaceBefore=12, spaceAfter=4)
    body = ParagraphStyle("b", fontName="DejaVu", fontSize=10.5, leading=15)
    bullet = ParagraphStyle("li", parent=body, leftIndent=14, bulletIndent=2)

    out_dir = out_dir or tempfile.mkdtemp()
    path = os.path.join(out_dir, f"summary_{_stamp()}.pdf")
    story = [Paragraph("Document summary", title), Paragraph(f"Source: {escape(source_name)}", body), Spacer(1, 8)]
    for line in summary_markdown.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("##"):
            story.append(Paragraph(escape(line.lstrip("# ").strip()), head))
        elif line.startswith(("-", "*")):
            story.append(Paragraph(escape(line[1:].strip()), bullet, bulletText="•"))
        else:
            story.append(Paragraph(escape(line), body))
    SimpleDocTemplate(path, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm).build(story)
    return path
