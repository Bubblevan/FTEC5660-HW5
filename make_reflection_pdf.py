#!/usr/bin/env python3
"""Render task3_reflection.md to a PDF in the same style as HW4's reflection.

Layout constants below are taken from FTEC5660-HW4/task6_reflection.pdf:
A4, Helvetica/Helvetica-Bold, slate header and footer, teal section headings,
and 9.5pt body text with 13.1pt leading.

Requires reportlab (available in the course environment).
"""
from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "task3_reflection.md"
TARGET = ROOT / "task3_reflection.pdf"

DEFAULT_SUBTITLE = (
    "Guidelines for human-AI collaboration: judgment, evidence, feedback, and independence."
)

INK_DARK = (0.090196, 0.196078, 0.301961)
INK_BODY = (0.149020, 0.215686, 0.274510)
ACCENT = (0.156863, 0.478431, 0.470588)
SLATE = (0.380392, 0.454902, 0.529412)
RULE = (0.843137, 0.882353, 0.909804)

LEFT = 57.02362
RIGHT = 544.252
CONTENT_WIDTH = 481.2283
HEADER_X = 51.02362
TOP_RULE_Y = 788.0315
BOTTOM_RULE_Y = 42.51969
HEADER_Y = 797.9528
FOOTER_Y = 29.76378

TITLE_Y = 743.0236
SUBTITLE_Y = 726.0236
SEPARATOR_Y = 715.0236
FIRST_HEADING_Y = 698.2236
HEADING_TO_BODY = 13.9
BODY_LEADING = 13.1
BODY_TO_HEADING = 5.8


def parse_markdown(path: Path) -> tuple[str, str, list[tuple[str, str]]]:
    """Return (title, subtitle, blocks) from the reflection markdown."""
    lines = path.read_text(encoding="utf-8").splitlines()
    title = lines[0].lstrip("# ").strip() if lines else "Reflection"
    subtitle = DEFAULT_SUBTITLE
    blocks: list[tuple[str, str]] = []
    paragraph: list[str] = []

    def flush() -> None:
        if paragraph:
            blocks.append(("body", " ".join(paragraph)))
            paragraph.clear()

    for line in lines[1:]:
        text = line.strip()
        if not text:
            flush()
        elif text.startswith("### "):
            flush()
            blocks.append(("heading", text[4:].strip()))
        elif text.startswith(">"):
            subtitle = text.lstrip("> ").strip()
        elif text.startswith("# "):
            continue
        else:
            paragraph.append(text)
    flush()
    return title, subtitle, blocks


def build_pdf() -> None:
    title, subtitle, blocks = parse_markdown(SOURCE)
    pdf = canvas.Canvas(str(TARGET), pagesize=A4, pageCompression=1)
    pdf.setTitle(f"{title} - FTEC5660 Homework 5")
    pdf.setAuthor("FTEC5660 student")
    pdf.setSubject(subtitle)
    pdf.setCreator("(unspecified)")

    # Header and footer, matching the HW4 reflection.
    pdf.setStrokeColorRGB(*RULE)
    pdf.setLineWidth(0.7)
    pdf.line(HEADER_X, TOP_RULE_Y, RIGHT, TOP_RULE_Y)
    pdf.setFillColorRGB(*SLATE)
    pdf.setFont("Helvetica-Bold", 7.5)
    pdf.drawString(HEADER_X, HEADER_Y, "FTEC5660 | HOMEWORK 5")
    pdf.drawRightString(RIGHT, HEADER_Y, "TASK 3 REFLECTION")
    pdf.line(HEADER_X, BOTTOM_RULE_Y, RIGHT, BOTTOM_RULE_Y)
    pdf.setFont("Helvetica", 7.5)
    pdf.drawString(HEADER_X, FOOTER_Y, subtitle)
    pdf.drawRightString(RIGHT, FOOTER_Y, "1")

    # Title, subtitle and separator.
    pdf.setFillColorRGB(*INK_DARK)
    title_size = 22
    title_width = pdf.stringWidth(title, "Helvetica-Bold", title_size)
    if title_width > CONTENT_WIDTH:
        title_size *= CONTENT_WIDTH / title_width
    pdf.setFont("Helvetica-Bold", title_size)
    pdf.drawString(LEFT, TITLE_Y, title)
    pdf.setFillColorRGB(*SLATE)
    pdf.setFont("Helvetica", 9)
    pdf.drawString(LEFT, SUBTITLE_Y, subtitle)
    pdf.setStrokeColorRGB(*RULE)
    pdf.setLineWidth(1)
    pdf.line(LEFT, SEPARATOR_Y, LEFT + CONTENT_WIDTH, SEPARATOR_Y)

    y = FIRST_HEADING_Y
    for kind, text in blocks:
        if kind == "heading":
            pdf.setFillColorRGB(*ACCENT)
            pdf.setFont("Helvetica-Bold", 10.8)
            pdf.drawString(LEFT, y, text)
            y -= HEADING_TO_BODY
        else:
            pdf.setFillColorRGB(*INK_BODY)
            pdf.setFont("Helvetica", 9.5)
            lines = simpleSplit(text, "Helvetica", 9.5, CONTENT_WIDTH)
            for index, line in enumerate(lines):
                # Justify all but the last line, as in the HW4 reflection.
                if index < len(lines) - 1 and " " in line:
                    extra = (CONTENT_WIDTH - pdf.stringWidth(
                        line, "Helvetica", 9.5)) / line.count(" ")
                    pdf._code.append(f"{extra:.6f} Tw")
                    pdf.drawString(LEFT, y, line)
                    pdf._code.append("0 Tw")
                else:
                    pdf.drawString(LEFT, y, line)
                y -= BODY_LEADING
            y -= BODY_TO_HEADING

    pdf.showPage()
    pdf.save()
    print(f"Wrote {TARGET}")


if __name__ == "__main__":
    build_pdf()
