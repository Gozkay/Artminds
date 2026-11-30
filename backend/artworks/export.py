"""Download artwork details as PDF or Word documents."""
import io

from django.http import HttpResponse
from PIL import Image as PILImage


def _rows(artwork):
    return [
        ("Artist", artwork.artist.name),
        ("Category", artwork.category.name),
        ("Style", artwork.style),
        ("Surface type", artwork.surface),
        ("Colour medium", artwork.medium),
        ("Dominant colours", ", ".join(c["hex"] for c in artwork.dominant_colors) or "n/a"),
        ("Tags", ", ".join(artwork.tags.values_list("name", flat=True)) or "n/a"),
    ]


def build_pdf(artwork):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=artwork.title, leftMargin=2 * cm, rightMargin=2 * cm)
    styles = getSampleStyleSheet()
    story = [Paragraph(artwork.title, styles["Title"]), Spacer(1, 8)]
    if artwork.image:
        with PILImage.open(artwork.image.path) as im:
            w, h = im.size
        max_w, max_h = 12 * cm, 12 * cm
        scale = min(max_w / w, max_h / h)
        story += [Image(artwork.image.path, width=w * scale, height=h * scale), Spacer(1, 12)]
    table = Table(_rows(artwork), colWidths=[4 * cm, 12 * cm])
    table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                               ("GRID", (0, 0), (-1, -1), 0.25, "#999999")]))
    story += [table, Spacer(1, 12), Paragraph("Description", styles["Heading2"]),
              Paragraph(artwork.description or "No description available.", styles["BodyText"])]
    if artwork.ai_summary:
        label = "AI-generated summary" if artwork.ai_summary_source == "llm" else "Summary (template-generated)"
        story += [Spacer(1, 8), Paragraph(label, styles["Heading2"]), Paragraph(artwork.ai_summary, styles["BodyText"])]
    story += [Spacer(1, 16), Paragraph("Exported from ArtMind", styles["Italic"])]
    doc.build(story)
    return buf.getvalue()


def build_docx(artwork):
    from docx import Document
    from docx.shared import Inches

    doc = Document()
    doc.add_heading(artwork.title, level=0)
    if artwork.image:
        doc.add_picture(artwork.image.path, width=Inches(4.5))
    table = doc.add_table(rows=0, cols=2)
    table.style = "Light Grid Accent 1"
    for key, value in _rows(artwork):
        cells = table.add_row().cells
        cells[0].text, cells[1].text = key, str(value)
    doc.add_heading("Description", level=1)
    doc.add_paragraph(artwork.description or "No description available.")
    if artwork.ai_summary:
        label = "AI-generated summary" if artwork.ai_summary_source == "llm" else "Summary (template-generated)"
        doc.add_heading(label, level=1)
        doc.add_paragraph(artwork.ai_summary)
    doc.add_paragraph("Exported from ArtMind").italic = True
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def export_response(artwork, kind):
    safe = "".join(c if c.isalnum() else "_" for c in artwork.title).strip("_") or "artwork"
    if kind == "pdf":
        return _attachment(build_pdf(artwork), f"{safe}.pdf", "application/pdf")
    return _attachment(
        build_docx(artwork), f"{safe}.docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document")


def _attachment(data, filename, content_type):
    response = HttpResponse(data, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
