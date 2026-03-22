"""
generator.py
------------
AeroVision M-06 — Report Download (PDF + DOCX Generator).

Generates downloadable PDF and Word (.docx) reports containing:
    - Cover page
    - Original + annotated image (side by side)
    - Land-feature percentage table
    - GPT-4 suggestions (pros, cons, recommendations)
    - Footer on all pages: AeroVision | Generated on [date] | Page X of Y

Per PRD Section 4.6.

Usage:
    from reports.generator import generate_pdf_report, generate_docx_report

Called by M-03 REST API at:
    GET /api/download/pdf
    GET /api/download/docx
"""

import os
from datetime import datetime
from pathlib import Path
from PIL import Image as PILImage

from model_runtime import ACTIVE_MODEL_CONFIG

# ── ReportLab (PDF) ────────────────────────────────────────────────────────────
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    Image as RLImage, PageBreak, HRFlowable,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate

# ── python-docx (DOCX) ────────────────────────────────────────────────────────
from docx import Document
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ══════════════════════════════════════════════════════════════════════════════
# COLOUR CONSTANTS  — matching PRD Section 4.2.2 land-feature palette
# ══════════════════════════════════════════════════════════════════════════════

CLASS_COLOURS_HEX = {
    class_name: "#{:02X}{:02X}{:02X}".format(*rgb)
    for class_name, rgb in ACTIVE_MODEL_CONFIG["class_colours"].items()
}

BRAND_BLUE  = colors.HexColor("#2980B9")
BRAND_DARK  = colors.HexColor("#2C3E50")
BRAND_LIGHT = colors.HexColor("#ECF0F1")


# ══════════════════════════════════════════════════════════════════════════════
# SHARED UTILITIES
# ══════════════════════════════════════════════════════════════════════════════

def _resize_image_for_embed(
    image_path: str,
    max_width:  int = 400,
    max_height: int = 300,
) -> str:
    """
    Resize an image using Pillow and save to a temp file for embedding.

    Per PRD Section 4.6.2 — uses Pillow for resizing before embedding.

    Args:
        image_path (str): Path to the source image.
        max_width  (int): Maximum width in pixels.
        max_height (int): Maximum height in pixels.

    Returns:
        str: Path to the resized temp image file.
    """
    if not image_path or not os.path.exists(image_path):
        return ""

    img      = PILImage.open(image_path).convert("RGB")
    img.thumbnail((max_width, max_height), PILImage.LANCZOS)

    temp_path = image_path.replace(".png", "_resized.png").replace(".jpg", "_resized.jpg")
    img.save(temp_path, "PNG")
    return temp_path


def _hex_to_rgb(hex_colour: str) -> tuple:
    """
    Convert hex colour string to (R, G, B) tuple.

    Args:
        hex_colour (str): Hex colour string e.g. '#E74C3C'.

    Returns:
        Tuple[int, int, int]: (R, G, B) values 0–255.
    """
    h = hex_colour.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


# ══════════════════════════════════════════════════════════════════════════════
# PDF REPORT GENERATOR
# ══════════════════════════════════════════════════════════════════════════════

class _FooterCanvas:
    """Mixin-style page drawing for ReportLab footer on every page."""

    def __init__(self, filename, image_filename, *args, **kwargs):
        self._image_filename = image_filename
        self._doc_filename   = filename

    @staticmethod
    def _draw_footer(canvas, doc, image_filename):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#7F8C8D"))

        footer_text = (
            f"AeroVision  |  Generated on {datetime.now().strftime('%d %B %Y')}  "
            f"|  File: {image_filename}  |  Page {doc.page}"
        )
        canvas.drawCentredString(letter[0] / 2, 0.4 * inch, footer_text)

        # Thin rule above footer
        canvas.setStrokeColor(colors.HexColor("#BDC3C7"))
        canvas.setLineWidth(0.5)
        canvas.line(inch, 0.6 * inch, letter[0] - inch, 0.6 * inch)
        canvas.restoreState()


def generate_pdf_report(
    predictions:          dict,
    suggestions:          dict,
    original_image_path:  str,
    annotated_image_path: str,
    image_filename:       str,
    output_dir:           str,
) -> str:
    """
    Generate a formatted PDF analysis report.

    Report sections (per PRD Section 4.6.3):
        Cover page  : Title, date, image filename
        Section 1   : Original + annotated image side by side
        Section 2   : Land-feature percentage table with colour swatches
        Section 3   : AI Suggestions — pros, cons, recommendations table
        Footer      : AeroVision | date | Page X

    Args:
        predictions          (dict): {class_name: percentage} from M-01.
        suggestions          (dict): {pros, cons, recommendations} from M-05.
        original_image_path  (str):  Path to original uploaded aerial image.
        annotated_image_path (str):  Path to annotated PNG from M-02.
        image_filename       (str):  Original filename for display in report.
        output_dir           (str):  Directory to save the PDF.

    Returns:
        str: Absolute path to the generated PDF file.
    """
    os.makedirs(output_dir, exist_ok=True)
    pdf_path  = os.path.join(output_dir, "aerovision_report.pdf")
    styles    = getSampleStyleSheet()
    story     = []

    # ── Custom styles ──────────────────────────────────────────────────────────
    title_style = ParagraphStyle(
        "AeroTitle",
        parent    = styles["Title"],
        fontSize  = 28,
        textColor = BRAND_DARK,
        spaceAfter= 8,
        alignment = TA_CENTER,
    )
    subtitle_style = ParagraphStyle(
        "AeroSubtitle",
        parent    = styles["Normal"],
        fontSize  = 12,
        textColor = colors.HexColor("#7F8C8D"),
        alignment = TA_CENTER,
        spaceAfter= 4,
    )
    heading_style = ParagraphStyle(
        "AeroHeading",
        parent    = styles["Heading1"],
        fontSize  = 14,
        textColor = BRAND_BLUE,
        spaceBefore= 16,
        spaceAfter = 8,
        borderPad  = 4,
    )
    body_style = ParagraphStyle(
        "AeroBody",
        parent    = styles["Normal"],
        fontSize  = 10,
        leading   = 14,
        spaceAfter= 4,
    )

    # ══ COVER PAGE ═════════════════════════════════════════════════════════════
    story.append(Spacer(1, 1.5 * inch))
    story.append(Paragraph("AEROVISION", title_style))
    story.append(Paragraph("Aerial Intelligence Platform", subtitle_style))
    story.append(Paragraph("Urban &amp; Rural Planning Report", subtitle_style))
    story.append(Spacer(1, 0.3 * inch))
    story.append(HRFlowable(width="80%", thickness=2, color=BRAND_BLUE, spaceAfter=12))
    story.append(Spacer(1, 0.2 * inch))

    meta_data = [
        ["Generated On:", datetime.now().strftime("%d %B %Y, %H:%M")],
        ["Image File:",   image_filename or "aerial_image.png"],
        ["Report Version:", "1.0"],
        ["Classification:", "Internal / Confidential"],
    ]
    meta_table = Table(meta_data, colWidths=[2 * inch, 4 * inch])
    meta_table.setStyle(TableStyle([
        ("FONTNAME",  (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE",  (0, 0), (-1, -1), 10),
        ("FONTNAME",  (0, 0), (0, -1), "Helvetica-Bold"),
        ("TEXTCOLOR", (0, 0), (0, -1), BRAND_DARK),
        ("TEXTCOLOR", (1, 0), (1, -1), colors.HexColor("#555555")),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [BRAND_LIGHT, colors.white]),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
    ]))
    story.append(meta_table)
    story.append(PageBreak())

    # ══ SECTION 1 — IMAGES ═════════════════════════════════════════════════════
    story.append(Paragraph("Section 1 — Aerial Image Analysis", heading_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BRAND_LIGHT))
    story.append(Spacer(1, 0.15 * inch))

    img_cells = []

    if original_image_path and os.path.exists(original_image_path):
        orig_resized = _resize_image_for_embed(original_image_path, 280, 220)
        if orig_resized:
            img_cells.append([
                Paragraph("<b>Original Image</b>", body_style),
                RLImage(orig_resized, width=2.8 * inch, height=2.2 * inch),
            ])

    if annotated_image_path and os.path.exists(annotated_image_path):
        ann_resized = _resize_image_for_embed(annotated_image_path, 280, 220)
        if ann_resized:
            img_cells.append([
                Paragraph("<b>Annotated Image</b>", body_style),
                RLImage(ann_resized, width=2.8 * inch, height=2.2 * inch),
            ])

    if img_cells:
        headers = [Paragraph("<b>Original Image</b>", body_style),
                   Paragraph("<b>Annotated Image</b>", body_style)]
        orig_img = RLImage(_resize_image_for_embed(original_image_path, 280, 220),
                           width=2.8*inch, height=2.2*inch) if (original_image_path and os.path.exists(original_image_path)) else Paragraph("No image", body_style)
        ann_img  = RLImage(_resize_image_for_embed(annotated_image_path, 280, 220),
                           width=2.8*inch, height=2.2*inch) if (annotated_image_path and os.path.exists(annotated_image_path)) else Paragraph("No image", body_style)

        img_table = Table(
            [headers, [orig_img, ann_img]],
            colWidths=[3.2 * inch, 3.2 * inch],
        )
        img_table.setStyle(TableStyle([
            ("ALIGN",       (0, 0), (-1, -1), "CENTER"),
            ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
            ("FONTNAME",    (0, 0), (-1, 0),  "Helvetica-Bold"),
            ("BACKGROUND",  (0, 0), (-1, 0),  BRAND_LIGHT),
            ("TOPPADDING",  (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING",(0,0), (-1, -1), 6),
            ("BOX",         (0, 0), (-1, -1), 0.5, colors.HexColor("#BDC3C7")),
            ("INNERGRID",   (0, 0), (-1, -1), 0.5, colors.HexColor("#BDC3C7")),
        ]))
        story.append(img_table)
    else:
        story.append(Paragraph("Images not available.", body_style))

    story.append(Spacer(1, 0.2 * inch))

    # ══ SECTION 2 — LAND FEATURE TABLE ═════════════════════════════════════════
    story.append(Paragraph("Section 2 — Land Feature Composition", heading_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BRAND_LIGHT))
    story.append(Spacer(1, 0.1 * inch))

    table_data  = [["Land Feature Class", "Percentage (%)", "Distribution"]]
    table_style = [
        ("BACKGROUND",    (0, 0), (-1, 0),  BRAND_DARK),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  colors.white),
        ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 10),
        ("ALIGN",         (1, 0), (2, -1),  "CENTER"),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 10),
        ("BOX",           (0, 0), (-1, -1), 0.5, colors.HexColor("#BDC3C7")),
        ("INNERGRID",     (0, 0), (-1, -1), 0.5, colors.HexColor("#BDC3C7")),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [colors.white, BRAND_LIGHT]),
    ]

    for i, (class_name, pct) in enumerate(predictions.items(), start=1):
        bar       = "█" * int(pct / 5)
        hex_color = CLASS_COLOURS_HEX.get(class_name, "#555555")
        table_data.append([class_name, f"{pct:.2f}%", bar])
        r, g, b   = _hex_to_rgb(hex_color)
        table_style.append(
            ("TEXTCOLOR", (2, i), (2, i), colors.HexColor(hex_color))
        )

    pred_table = Table(table_data, colWidths=[2.5*inch, 1.5*inch, 2.5*inch])
    pred_table.setStyle(TableStyle(table_style))
    story.append(pred_table)
    story.append(PageBreak())

    # ══ SECTION 3 — AI SUGGESTIONS ══════════════════════════════════════════════
    story.append(Paragraph("Section 3 — AI Planning Suggestions", heading_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=BRAND_LIGHT))
    story.append(Spacer(1, 0.1 * inch))

    # Pros
    story.append(Paragraph("✅ Strengths &amp; Opportunities", ParagraphStyle(
        "SubHead", parent=styles["Heading2"], fontSize=11,
        textColor=colors.HexColor("#27AE60"), spaceBefore=8,
    )))
    for pro in suggestions.get("pros", []):
        story.append(Paragraph(f"• {pro}", body_style))

    story.append(Spacer(1, 0.1 * inch))

    # Cons
    story.append(Paragraph("⚠️ Risks &amp; Challenges", ParagraphStyle(
        "SubHead2", parent=styles["Heading2"], fontSize=11,
        textColor=colors.HexColor("#E74C3C"), spaceBefore=8,
    )))
    for con in suggestions.get("cons", []):
        story.append(Paragraph(f"• {con}", body_style))

    story.append(Spacer(1, 0.15 * inch))

    # Recommendations table
    story.append(Paragraph("📋 Recommendations", ParagraphStyle(
        "SubHead3", parent=styles["Heading2"], fontSize=11,
        textColor=BRAND_BLUE, spaceBefore=8,
    )))

    rec_data = [["Land Feature", "Suggestion", "Priority"]]
    priority_colours = {"High": "#E74C3C", "Medium": "#F1C40F", "Low": "#27AE60"}

    for rec in suggestions.get("recommendations", []):
        suggestion_text = rec.get("suggestion", "")
        # Wrap suggestion text in Paragraph for proper word wrapping
        suggestion_para = Paragraph(suggestion_text, ParagraphStyle(
            "SuggestionBody",
            parent=body_style,
            fontSize=9,
        ))
        rec_data.append([
            rec.get("feature",    ""),
            suggestion_para,
            rec.get("priority",   ""),
        ])

    rec_table = Table(rec_data, colWidths=[1.2*inch, 4.5*inch, 0.8*inch])
    rec_style = TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),  BRAND_DARK),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  colors.white),
        ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, -1), 9),
        ("ALIGN",         (0, 0), (0, -1),  "LEFT"),
        ("ALIGN",         (1, 0), (1, -1),  "LEFT"),
        ("ALIGN",         (2, 0), (2, -1),  "CENTER"),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING",    (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING",   (0, 0), (-1, -1), 6),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 6),
        ("BOX",           (0, 0), (-1, -1), 0.5, colors.HexColor("#BDC3C7")),
        ("INNERGRID",     (0, 0), (-1, -1), 0.5, colors.HexColor("#BDC3C7")),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [colors.white, BRAND_LIGHT]),
    ])

    for i, rec in enumerate(suggestions.get("recommendations", []), start=1):
        priority  = rec.get("priority", "Medium")
        hex_color = priority_colours.get(priority, "#555555")
        rec_style.add("TEXTCOLOR", (2, i), (2, i), colors.HexColor(hex_color))
        rec_style.add("FONTNAME",  (2, i), (2, i), "Helvetica-Bold")

    rec_table.setStyle(rec_style)
    story.append(rec_table)

    # ── Build PDF with footer ─────────────────────────────────────────────────
    def _on_page(canvas, doc):
        _FooterCanvas._draw_footer(canvas, doc, image_filename)

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize     = letter,
        rightMargin  = inch,
        leftMargin   = inch,
        topMargin    = inch,
        bottomMargin = 0.8 * inch,
    )
    doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)

    print(f"[Report] ✅ PDF saved: {pdf_path}")
    return pdf_path


# ══════════════════════════════════════════════════════════════════════════════
# DOCX REPORT GENERATOR
# ══════════════════════════════════════════════════════════════════════════════

def _add_footer(doc: Document, image_filename: str) -> None:
    """
    Add a footer to all sections of the Word document.

    Footer text: AeroVision | Generated on [date] | Page X

    Args:
        doc            (Document): python-docx Document object.
        image_filename (str):      Original image filename for footer.
    """
    for section in doc.sections:
        footer    = section.footer
        footer_p  = footer.paragraphs[0]
        footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = footer_p.add_run(
            f"AeroVision  |  Generated on {datetime.now().strftime('%d %B %Y')}  "
            f"|  {image_filename}"
        )
        run.font.size   = Pt(8)
        run.font.color.rgb = RGBColor(0x7F, 0x8C, 0x8D)


def _set_cell_bg(cell, hex_colour: str) -> None:
    """
    Set background colour of a table cell in python-docx.

    Args:
        cell       : docx TableCell object.
        hex_colour (str): Hex colour string without '#'.
    """
    tc_pr = cell._tc.get_or_add_tcPr()
    shd   = OxmlElement("w:shd")
    shd.set(qn("w:val"),   "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"),  hex_colour.lstrip("#"))
    tc_pr.append(shd)


def generate_docx_report(
    predictions:          dict,
    suggestions:          dict,
    original_image_path:  str,
    annotated_image_path: str,
    image_filename:       str,
    output_dir:           str,
) -> str:
    """
    Generate a formatted Word (.docx) analysis report.

    Report sections (per PRD Section 4.6.3):
        Cover page  : Title, date, image filename
        Section 1   : Original + annotated image side by side
        Section 2   : Land-feature percentage table
        Section 3   : AI Suggestions — pros, cons, recommendations table
        Footer      : AeroVision | date | filename

    Args:
        predictions          (dict): {class_name: percentage} from M-01.
        suggestions          (dict): {pros, cons, recommendations} from M-05.
        original_image_path  (str):  Path to original uploaded aerial image.
        annotated_image_path (str):  Path to annotated PNG from M-02.
        image_filename       (str):  Original filename for display in report.
        output_dir           (str):  Directory to save the DOCX.

    Returns:
        str: Absolute path to the generated DOCX file.
    """
    os.makedirs(output_dir, exist_ok=True)
    docx_path = os.path.join(output_dir, "aerovision_report.docx")

    doc = Document()

    # Page margins
    for section in doc.sections:
        section.top_margin    = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin   = Cm(2.5)
        section.right_margin  = Cm(2.5)

    # ══ COVER PAGE ═════════════════════════════════════════════════════════════
    cover_title = doc.add_heading("AEROVISION", level=0)
    cover_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cover_title.runs[0].font.color.rgb = RGBColor(0x2C, 0x3E, 0x50)

    subtitle = doc.add_paragraph("Aerial Intelligence Platform")
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.runs[0].font.size  = Pt(14)
    subtitle.runs[0].font.color.rgb = RGBColor(0x7F, 0x8C, 0x8D)

    sub2 = doc.add_paragraph("Urban & Rural Planning Report")
    sub2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub2.runs[0].font.size  = Pt(12)
    sub2.runs[0].font.color.rgb = RGBColor(0x7F, 0x8C, 0x8D)

    doc.add_paragraph()

    meta_table = doc.add_table(rows=4, cols=2)
    meta_table.style = "Table Grid"
    meta_rows = [
        ("Generated On",    datetime.now().strftime("%d %B %Y, %H:%M")),
        ("Image File",      image_filename or "aerial_image.png"),
        ("Report Version",  "1.0"),
        ("Classification",  "Internal / Confidential"),
    ]
    for i, (label, value) in enumerate(meta_rows):
        meta_table.rows[i].cells[0].text = label
        meta_table.rows[i].cells[1].text = value
        meta_table.rows[i].cells[0].paragraphs[0].runs[0].bold = True
        _set_cell_bg(meta_table.rows[i].cells[0], "ECF0F1")

    doc.add_page_break()

    # ══ SECTION 1 — IMAGES ═════════════════════════════════════════════════════
    h1 = doc.add_heading("Section 1 — Aerial Image Analysis", level=1)
    h1.runs[0].font.color.rgb = RGBColor(0x29, 0x80, 0xB9)

    img_table = doc.add_table(rows=2, cols=2)
    img_table.alignment = WD_TABLE_ALIGNMENT.CENTER

    img_table.rows[0].cells[0].text = "Original Image"
    img_table.rows[0].cells[1].text = "Annotated Image"
    for cell in img_table.rows[0].cells:
        cell.paragraphs[0].runs[0].bold = True
        _set_cell_bg(cell, "ECF0F1")

    if original_image_path and os.path.exists(original_image_path):
        orig_resized = _resize_image_for_embed(original_image_path, 300, 240)
        if orig_resized:
            para = img_table.rows[1].cells[0].paragraphs[0]
            run  = para.add_run()
            run.add_picture(orig_resized, width=Inches(2.8))

    if annotated_image_path and os.path.exists(annotated_image_path):
        ann_resized = _resize_image_for_embed(annotated_image_path, 300, 240)
        if ann_resized:
            para = img_table.rows[1].cells[1].paragraphs[0]
            run  = para.add_run()
            run.add_picture(ann_resized, width=Inches(2.8))

    doc.add_paragraph()

    # ══ SECTION 2 — LAND FEATURE TABLE ═════════════════════════════════════════
    h2 = doc.add_heading("Section 2 — Land Feature Composition", level=1)
    h2.runs[0].font.color.rgb = RGBColor(0x29, 0x80, 0xB9)

    pred_table = doc.add_table(rows=1 + len(predictions), cols=3)
    pred_table.style = "Table Grid"

    # Header row
    headers = ["Land Feature Class", "Percentage (%)", "Colour"]
    for j, header in enumerate(headers):
        cell = pred_table.rows[0].cells[j]
        cell.text = header
        cell.paragraphs[0].runs[0].bold = True
        _set_cell_bg(cell, "2C3E50")
        cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)

    for i, (class_name, pct) in enumerate(predictions.items(), start=1):
        row       = pred_table.rows[i]
        hex_color = CLASS_COLOURS_HEX.get(class_name, "#555555").lstrip("#")
        row.cells[0].text = class_name
        row.cells[1].text = f"{pct:.2f}%"
        row.cells[1].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        _set_cell_bg(row.cells[2], hex_color)

    doc.add_paragraph()
    doc.add_page_break()

    # ══ SECTION 3 — AI SUGGESTIONS ══════════════════════════════════════════════
    h3 = doc.add_heading("Section 3 — AI Planning Suggestions", level=1)
    h3.runs[0].font.color.rgb = RGBColor(0x29, 0x80, 0xB9)

    # Pros
    pros_heading = doc.add_heading("Strengths & Opportunities", level=2)
    pros_heading.runs[0].font.color.rgb = RGBColor(0x27, 0xAE, 0x60)

    for pro in suggestions.get("pros", []):
        p    = doc.add_paragraph(style="List Bullet")
        run  = p.add_run(pro)
        run.font.size = Pt(10)

    doc.add_paragraph()

    # Cons
    cons_heading = doc.add_heading("Risks & Challenges", level=2)
    cons_heading.runs[0].font.color.rgb = RGBColor(0xE7, 0x4C, 0x3C)

    for con in suggestions.get("cons", []):
        p   = doc.add_paragraph(style="List Bullet")
        run = p.add_run(con)
        run.font.size = Pt(10)

    doc.add_paragraph()

    # Recommendations table
    rec_heading = doc.add_heading("Recommendations", level=2)
    rec_heading.runs[0].font.color.rgb = RGBColor(0x29, 0x80, 0xB9)

    recs     = suggestions.get("recommendations", [])
    rec_tbl  = doc.add_table(rows=1 + len(recs), cols=3)
    rec_tbl.style = "Table Grid"

    rec_headers = ["Land Feature", "Suggestion", "Priority"]
    for j, header in enumerate(rec_headers):
        cell = rec_tbl.rows[0].cells[j]
        cell.text = header
        cell.paragraphs[0].runs[0].bold = True
        _set_cell_bg(cell, "2C3E50")
        cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)

    priority_colours_hex = {"High": "E74C3C", "Medium": "F39C12", "Low": "27AE60"}

    for i, rec in enumerate(recs, start=1):
        row      = rec_tbl.rows[i]
        priority = rec.get("priority", "Medium")
        row.cells[0].text = rec.get("feature",    "")
        row.cells[1].text = rec.get("suggestion", "")
        row.cells[2].text = priority
        row.cells[2].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        _set_cell_bg(row.cells[2], priority_colours_hex.get(priority, "555555"))
        row.cells[2].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        row.cells[2].paragraphs[0].runs[0].bold = True

        if i % 2 == 0:
            _set_cell_bg(row.cells[0], "ECF0F1")
            _set_cell_bg(row.cells[1], "ECF0F1")

    # ── Footer ────────────────────────────────────────────────────────────────
    _add_footer(doc, image_filename)

    doc.save(docx_path)
    print(f"[Report] ✅ DOCX saved: {docx_path}")
    return docx_path


# ══════════════════════════════════════════════════════════════════════════════
# STANDALONE TEST
# ══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    mock_predictions = {
        "Building": 22.4,
        "Land": 31.7,
        "Vegetation": 28.8,
        "Water": 10.2,
        "Road": 6.9,
    }
    mock_suggestions = {
        "pros": [
            "Vegetation coverage supports ecological balance and cooling.",
            "Open land leaves room for phased development or managed agriculture.",
            "Water presence creates options for irrigation and stormwater planning.",
        ],
        "cons": [
            "High built-up coverage may stress roads, drainage, and utilities.",
            "Large unlabeled areas reduce confidence for high-stakes planning decisions.",
            "Open land can be vulnerable to erosion if unmanaged.",
        ],
        "recommendations": [
            {"feature": "Building", "suggestion": "Audit drainage and transport capacity around dense built-up zones.", "priority": "High"},
            {"feature": "Land", "suggestion": "Reserve suitable open land for controlled future development and soil protection.", "priority": "Medium"},
            {"feature": "Vegetation", "suggestion": "Protect continuous vegetation corridors and limit fragmentation.", "priority": "High"},
            {"feature": "Water", "suggestion": "Establish setback buffers and runoff controls near water bodies.", "priority": "Medium"},
            {"feature": "Road", "suggestion": "Review road hierarchy, access control, and pedestrian safety near busy paved corridors.", "priority": "Low"},
        ],
    }

    OUTPUT_DIR = r"D:\MajorProject\outputs"

    pdf  = generate_pdf_report(mock_predictions, mock_suggestions, "", "", "test_image.png", OUTPUT_DIR)
    docx = generate_docx_report(mock_predictions, mock_suggestions, "", "", "test_image.png", OUTPUT_DIR)

    print(f"\nPDF  → {pdf}")
    print(f"DOCX → {docx}")
