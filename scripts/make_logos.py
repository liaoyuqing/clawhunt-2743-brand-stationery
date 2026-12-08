"""Render the wordmark and monogram to 600 dpi PNG for the DOCX headers."""
from __future__ import annotations

from pathlib import Path

import fitz
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from brandkit import ROOT, draw_mark, draw_wordmark, wordmark_size

ASSETS = ROOT / "out" / "assets"


def _export_pdf(pdf_path: Path, draw, width_mm: float, height_mm: float) -> None:
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    sheet = canvas.Canvas(str(pdf_path), pagesize=(width_mm * mm, height_mm * mm))
    draw(sheet)
    sheet.save()


def _pdf_to_png(pdf_path: Path, png_path: Path, dpi: int = 600) -> tuple[int, int]:
    with fitz.open(pdf_path) as document:
        pixmap = document[0].get_pixmap(dpi=dpi)
        pixmap.save(str(png_path))
        return pixmap.width, pixmap.height


def build_logos() -> dict[str, tuple[int, int]]:
    """Write out/assets/*.png and return their pixel sizes."""
    ASSETS.mkdir(parents=True, exist_ok=True)
    height = 12.0
    width, _ = wordmark_size(height)
    wordmark_pdf = ASSETS / "wordmark.pdf"
    _export_pdf(wordmark_pdf, lambda c: draw_wordmark(c, 0, 0, height), width, height)
    wordmark_png = ASSETS / "wordmark-600dpi.png"
    wordmark_px = _pdf_to_png(wordmark_pdf, wordmark_png, 600)

    mark_size = 12.0
    mark_pdf = ASSETS / "mark.pdf"
    _export_pdf(mark_pdf, lambda c: draw_mark(c, 0, 0, mark_size), mark_size, mark_size)
    mark_png = ASSETS / "mark-600dpi.png"
    mark_px = _pdf_to_png(mark_pdf, mark_png, 600)

    return {"wordmark": wordmark_px, "mark": mark_px}


if __name__ == "__main__":
    print(build_logos())
