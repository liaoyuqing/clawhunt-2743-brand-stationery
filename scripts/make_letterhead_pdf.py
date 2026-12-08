"""Build the print-ready A4 letterhead PDF (page 1 first page, page 2 continuation)."""
from __future__ import annotations

from pathlib import Path

from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from brandkit import (
    ROOT,
    TOKENS,
    brand,
    color,
    draw_mark,
    draw_wordmark,
    register_fonts,
    tracked_text,
    FONT_CJK,
    FONT_LATIN,
    FONT_SONG,
)

OUT = ROOT / "out" / "letterhead_a4_print.pdf"
PAGE_W_MM, PAGE_H_MM = 210.0, 297.0
CONTACT_LEFT_MM, CONTACT_RIGHT_MM = 20.0, 190.0


def _footer_rule(sheet) -> None:
    sheet.setStrokeColor(color("gold_soft"))
    sheet.setLineWidth(0.4)
    sheet.line(CONTACT_LEFT_MM * mm, 21.2 * mm, CONTACT_RIGHT_MM * mm, 21.2 * mm)


def _header_rule(sheet) -> None:
    sheet.setStrokeColor(color("gold_soft"))
    sheet.setLineWidth(0.5)
    sheet.line(CONTACT_LEFT_MM * mm, 266.6 * mm, CONTACT_RIGHT_MM * mm, 266.6 * mm)


def _first_page(sheet) -> None:
    draw_wordmark(sheet, 20.0, 272.4, 7.5, color("ink"), color("gold"))
    _header_rule(sheet)
    _footer_rule(sheet)
    contacts = TOKENS["contacts"]
    line = (
        contacts["address"]
        + "  ·  电话 "
        + contacts["phone"]
        + "  ·  "
        + contacts["email"]
        + "  ·  "
        + contacts["site"]
    )
    sheet.setFillColor(color("ink_soft"))
    sheet.setFont(FONT_SONG, 8.0)
    sheet.drawString(CONTACT_LEFT_MM * mm, 15.2 * mm, line)
    sheet.setFillColor(color("gold"))
    tracked_text(sheet, brand("descriptor"), CONTACT_LEFT_MM, 11.0, 5.8, 0.55, FONT_LATIN)


def _continuation_page(sheet) -> None:
    draw_mark(sheet, 20.0, 275.6, 9.0, color("ink"), color("gold"))
    sheet.setFillColor(color("ink_soft"))
    sheet.setFont(FONT_CJK, 8.5)
    sheet.drawRightString(CONTACT_RIGHT_MM * mm, 279.4 * mm, "第 2 页 / 共 2 页")
    _header_rule(sheet)
    _footer_rule(sheet)


def build_letterhead() -> Path:
    register_fonts()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet = canvas.Canvas(str(OUT), pagesize=(PAGE_W_MM * mm, PAGE_H_MM * mm))
    sheet.setTitle("MERIDIAN A4 letterhead - print ready")
    sheet.setAuthor("MERIDIAN Brand Office")
    sheet.setSubject("A4 210 x 297 mm letterhead, first page and continuation page")
    _first_page(sheet)
    sheet.showPage()
    _continuation_page(sheet)
    sheet.showPage()
    sheet.save()
    return OUT


if __name__ == "__main__":
    print(build_letterhead())
