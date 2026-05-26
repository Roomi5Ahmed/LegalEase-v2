import io
import os
import re
import unicodedata
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)

# ── Unicode font registration ──────────────────────────────────────────
_UNICODE_FONT_NAME = "Helvetica"  # fallback
_UNICODE_FONT_BOLD = "Helvetica-Bold"
_UNICODE_FONT_OBLIQUE = "Helvetica-Oblique"

try:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    # Map of font family → {weight: file}
    _font_weights = {
        "Arial": {
            "": r"C:\Windows\Fonts\arial.ttf",
            "-Bold": r"C:\Windows\Fonts\arialbd.ttf",
            "-Oblique": r"C:\Windows\Fonts\ariali.ttf",
        },
        "Calibri": {
            "": r"C:\Windows\Fonts\calibri.ttf",
            "-Bold": r"C:\Windows\Fonts\calibrib.ttf",
            "-Oblique": r"C:\Windows\Fonts\calibrii.ttf",
        },
        "DejaVuSans": {
            "": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "-Bold": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "-Oblique": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
        },
    }
    for _family, _weights in _font_weights.items():
        if all(os.path.isfile(fp) for fp in _weights.values()):
            try:
                for _suffix, _fp in _weights.items():
                    pdfmetrics.registerFont(TTFont(f"UnicodeFont{_suffix}", _fp))
                _UNICODE_FONT_NAME = "UnicodeFont"
                _UNICODE_FONT_BOLD = "UnicodeFont-Bold"
                _UNICODE_FONT_OBLIQUE = "UnicodeFont-Oblique"
            except Exception:
                # Reset on failure
                _UNICODE_FONT_NAME = "Helvetica"
                _UNICODE_FONT_BOLD = "Helvetica-Bold"
                _UNICODE_FONT_OBLIQUE = "Helvetica-Oblique"
            break
except ImportError:
    pass


def _xml_escape(text: str) -> str:
    """Escape text for safe rendering in ReportLab Paragraph, preserving Unicode."""
    if not text:
        return ""
    # Strip control characters (preserve \t, \n, \r)
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    # Escape XML special characters
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
    # Convert newlines to line breaks for ReportLab
    text = text.replace('\r\n', '<br/>')
    text = text.replace('\n', '<br/>')
    text = text.replace('\r', '<br/>')
    return text


def _ascii_transliterate(text: str) -> str:
    """Fallback: replace common Unicode punctuation with ASCII equivalents."""
    if not text:
        return ""
    replacements = {
        '\u2013': '-',    # en-dash
        '\u2014': '--',   # em-dash
        '\u2018': "'",    # left single quote
        '\u2019': "'",    # right single quote
        '\u201c': '"',    # left double quote
        '\u201d': '"',    # right double quote
        '\u2022': '*',    # bullet
        '\u2026': '...',  # ellipsis
        '\u00a0': ' ',    # non-breaking space
        '\u00a9': '(c)',  # copyright
        '\u00ae': '(r)',  # registered
        '\u2122': '(tm)', # trademark
        '\u20ac': 'EUR',  # euro
        '\u00a3': 'GBP',  # pound
        '\u00a5': 'JPY',  # yen
        '\u2190': '<-',   # left arrow
        '\u2192': '->',   # right arrow
        '\u2194': '<->',  # left-right arrow
    }
    for char, repl in replacements.items():
        text = text.replace(char, repl)
    # Decompose accented characters (é → e + combining accent)
    text = unicodedata.normalize('NFKD', text)
    # Remove combining diacritical marks, keep base ASCII
    text = text.encode('ascii', 'ignore').decode('ascii')
    return text


def strip_markdown(text: str) -> str:
    if not text:
        return ""
    # Remove code blocks (triple backtick)
    text = re.sub(r'```[\s\S]*?```', '', text)
    # Remove inline code
    text = re.sub(r'`[^`]+`', '', text)
    # Remove bold/italic ** ** and * *
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    # Remove bold/italic __ __ and _ _
    text = re.sub(r'__(.+?)__', r'\1', text)
    text = re.sub(r'_(.+?)_', r'\1', text)
    # Remove strikethrough
    text = re.sub(r'~~(.+?)~~', r'\1', text)
    # Replace markdown links [text](url) with just text
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    # Remove headers
    text = re.sub(r'^#+\s*', '', text, flags=re.MULTILINE)
    # Remove blockquotes
    text = re.sub(r'^>\s?', '', text, flags=re.MULTILINE)
    # Remove horizontal rules
    text = re.sub(r'^[-*_]{3,}\s*$', '', text, flags=re.MULTILINE)
    # Remove list markers
    text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\s*\d+\.\s+', '', text, flags=re.MULTILINE)
    # Collapse multiple blank lines
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def sanitize_text(text: str, preserve_newlines: bool = False) -> str:
    if not text:
        return ""
    # Strip control characters
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    # Transliterate Unicode to ASCII-safe equivalents
    text = _ascii_transliterate(text)
    if not preserve_newlines:
        # Collapse whitespace for single-line contexts (table cells, headings)
        text = re.sub(r'\s+', ' ', text).strip()
    return text


def generate_redline_pdf(
    document_name: str,
    jurisdiction: str,
    fairness_before: int,
    fairness_after: int | None,
    changes: list[dict],
) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=50,
        leftMargin=50,
        topMargin=50,
        bottomMargin=50,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontSize=20,
        spaceAfter=6,
        textColor=colors.HexColor("#1a1a2e"),
        fontName=_UNICODE_FONT_BOLD,
    )
    subtitle_style = ParagraphStyle(
        "CustomSubtitle",
        parent=styles["Normal"],
        fontSize=11,
        textColor=colors.HexColor("#555555"),
        spaceAfter=15,
        fontName=_UNICODE_FONT_NAME,
    )
    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontSize=14,
        spaceBefore=15,
        spaceAfter=10,
        textColor=colors.HexColor("#1a1a2e"),
        fontName=_UNICODE_FONT_BOLD,
    )
    body_style = ParagraphStyle(
        "CustomBody",
        parent=styles["Normal"],
        fontSize=9,
        spaceAfter=4,
        fontName=_UNICODE_FONT_NAME,
        leading=12,
    )
    red_style = ParagraphStyle(
        "RedText",
        parent=body_style,
        textColor=colors.red,
        fontName=_UNICODE_FONT_OBLIQUE,
    )
    green_style = ParagraphStyle(
        "GreenText",
        parent=body_style,
        textColor=colors.HexColor("#006600"),
        fontName=_UNICODE_FONT_BOLD,
    )
    disclaimer_style = ParagraphStyle(
        "Disclaimer",
        parent=body_style,
        fontSize=8,
        textColor=colors.HexColor("#888888"),
        spaceBefore=20,
        fontName=_UNICODE_FONT_OBLIQUE,
    )

    # ── inline table helper ────────────────────────────────────────────
    _cell_style = ParagraphStyle(
        "CellText",
        parent=styles["Normal"],
        fontSize=7,
        fontName=_UNICODE_FONT_NAME,
        leading=9,
    )

    def _cell(text: str) -> Paragraph:
        return Paragraph(_xml_escape(sanitize_text(strip_markdown(text))), _cell_style)

    elements = []

    # Header
    elements.append(Paragraph("LegalEase Redlined Document", title_style))
    elements.append(Spacer(1, 4))
    elements.append(Paragraph(f"Document: {sanitize_text(document_name)}", subtitle_style))
    elements.append(Paragraph(f"Date: {datetime.utcnow().strftime('%B %d, %Y')}", subtitle_style))
    elements.append(Paragraph(f"Jurisdiction: {sanitize_text(jurisdiction).replace('_', ' ').title()}", subtitle_style))
    elements.append(Spacer(1, 10))

    # Score
    arrow = "-->" if _UNICODE_FONT_NAME == "Helvetica" else "\u2192"
    score_text = f"Fairness Score: {fairness_before}/100"
    if fairness_after is not None:
        score_text += f" {arrow} {fairness_after}/100 (after revisions)"
    elements.append(Paragraph(score_text, body_style))
    elements.append(Spacer(1, 15))

    # Summary Table
    elements.append(Paragraph("Summary of Changes", heading_style))

    table_data = [["Ref", "Original (Struck)", "Replacement (Inserted)"]]
    for change in changes:
        orig = sanitize_text(strip_markdown(change.get("original", "")))
        repl = sanitize_text(strip_markdown(change.get("replacement", "")))
        ref = sanitize_text(change.get("clause_ref", "N/A"))

        orig_short = (orig[:120] + "...") if len(orig) > 120 else orig
        repl_short = (repl[:120] + "...") if len(repl) > 120 else repl

        table_data.append([ref, orig_short, repl_short])

    col_widths = [0.8 * inch, 2.8 * inch, 2.8 * inch]
    # Use Paragraphs inside table for proper word-wrap
    table_flowable_data = []
    for row in table_data:
        table_flowable_data.append([_cell(c) for c in row])

    table = Table(table_flowable_data, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1a2e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("FONTNAME", (0, 0), (-1, 0), _UNICODE_FONT_BOLD),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
        ("TOPPADDING", (0, 0), (-1, 0), 6),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f9f9f9")),
        ("FONTSIZE", (0, 1), (-1, -1), 7),
        ("TEXTCOLOR", (1, 1), (1, -1), colors.red),
        ("TEXTCOLOR", (2, 1), (2, -1), colors.HexColor("#006600")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEADING", (0, 0), (-1, -1), 9),
    ]))

    elements.append(table)

    if not changes:
        elements.append(Spacer(1, 20))
    else:
        elements.append(PageBreak())

    # Detailed Redline
    elements.append(Paragraph("Detailed Redline", heading_style))

    if not changes:
        elements.append(Paragraph("No changes to display.", body_style))
    else:
        for i, change in enumerate(changes):
            orig = _xml_escape(strip_markdown(change.get("original", "")))
            repl = _xml_escape(strip_markdown(change.get("replacement", "")))
            ref = sanitize_text(change.get("clause_ref", "Unknown"))

            elements.append(Paragraph(f"{i+1}. Clause Reference: {ref}", styles["Heading3"]))
            elements.append(Spacer(1, 4))
            label_style = ParagraphStyle("Label", parent=body_style, fontName=_UNICODE_FONT_BOLD, fontSize=8)
            elements.append(Paragraph("Original:", label_style))
            elements.append(Paragraph(orig, red_style))
            elements.append(Spacer(1, 4))
            elements.append(Paragraph("Replacement:", label_style))
            elements.append(Paragraph(repl, green_style))
            elements.append(Spacer(1, 12))

    elements.append(Spacer(1, 20))
    elements.append(Paragraph(
        "DISCLAIMER: This document was generated by LegalEase, an AI-assisted analysis tool. "
        "It does not constitute legal advice. Consult a qualified attorney before relying on "
        "any content herein.",
        disclaimer_style,
    ))

    try:
        doc.build(elements)
    except Exception:
        # Fallback: Minimal text-only PDF
        buffer = io.BytesIO()
        doc_simple = SimpleDocTemplate(buffer, pagesize=letter)
        simple_elements = [
            Paragraph("LegalEase Redline Export (Simplified)", title_style),
            Spacer(1, 10),
            Paragraph(f"Document: {sanitize_text(document_name)}", body_style),
            Paragraph(f"Date: {datetime.utcnow().strftime('%Y-%m-%d')}", body_style),
            Spacer(1, 10),
            Paragraph("Changes:", heading_style),
        ]
        for change in changes:
            ref = sanitize_text(change.get("clause_ref", "N/A"))
            orig = _xml_escape(strip_markdown(change.get("original", "")))
            repl = _xml_escape(strip_markdown(change.get("replacement", "")))
            simple_elements.append(Paragraph(f"Ref: {ref}", body_style))
            simple_elements.append(Paragraph(f"Original: {orig[:600]}", red_style))
            simple_elements.append(Paragraph(f"New: {repl[:600]}", green_style))
            simple_elements.append(Spacer(1, 5))
        doc_simple.build(simple_elements)

    buffer.seek(0)
    return buffer.getvalue()
