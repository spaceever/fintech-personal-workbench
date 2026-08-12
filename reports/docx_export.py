from io import BytesIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt


def _format_run(run, size, bold=False):
    run.font.name = "Microsoft YaHei"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")
    run.font.size = Pt(size)
    run.bold = bold


def export_outline_docx(outline):
    if outline.has_missing_data:
        raise ValueError("报告仍有待补数据，不能正式导出。")
    document = Document()
    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _format_run(title.add_run(outline.title), 18, True)
    for section in outline.sections:
        heading = document.add_paragraph()
        _format_run(heading.add_run(section.heading), 16, True)
        for text in section.paragraphs:
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.line_spacing = 1.5
            paragraph.paragraph_format.first_line_indent = Pt(24)
            _format_run(paragraph.add_run(text), 12)
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()
