"""Build the DL and C4 envelope print PDFs: 3 mm bleed, crop marks, TrimBox."""
from __future__ import annotations

from pathlib import Path

from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from brandkit import (
    ROOT,
    TOKENS,
    brand,
    cmyk,
    draw_crop_marks,
    draw_seal,
    draw_wordmark,
    envelope_page_mm,
    envelope_spec,
    register_fonts,
    tracked_text,
    tracked_width_mm,
    wordmark_size,
    FONT_CJK_BOLD,
    FONT_LATIN,
    FONT_SONG,
)
from pdf_tools import set_print_boxes

OUT = ROOT / "out"

def _paper(sheet, page_w: float, page_h: float) -> None:
    sheet.setFillColor(cmyk("paper"))
    sheet.rect(0, 0, page_w * mm, page_h * mm, stroke=0, fill=1)


def _front(sheet, kind: str) -> None:
    spec = envelope_spec(kind)
    design = spec["design"]
    bleed = spec["bleed_mm"]
    page_w, page_h = envelope_page_mm(kind)

    _paper(sheet, page_w, page_h)
    sheet.setFillColor(cmyk("gold"))
    sheet.rect(0, 0, design["strip_mm"] * mm, page_h * mm, stroke=0, fill=1)

    logo_h = design["logo_h_mm"]
    draw_wordmark(
        sheet,
        bleed + design["logo_x_mm"],
        page_h - bleed - design["logo_top_mm"] - logo_h,
        logo_h,
        cmyk("ink"),
        cmyk("gold"),
    )

    contacts = TOKENS["contacts"]
    lines = [
        (brand("name"), FONT_CJK_BOLD, 7.2, cmyk("ink")),
        (contacts["address"], FONT_SONG, 6.6, cmyk("ink_soft")),
        ("电话 " + contacts["phone"] + "  ·  " + contacts["email"], FONT_SONG, 6.6, cmyk("ink_soft")),
        (contacts["site"], FONT_SONG, 6.4, cmyk("ink_soft")),
    ]
    step = 4.8
    baseline = bleed + design["block_bottom_mm"] + step * (len(lines) - 1)
    for text, font, size, fill in lines:
        sheet.setFillColor(fill)
        sheet.setFont(font, size)
        sheet.drawString((bleed + design["logo_x_mm"]) * mm, baseline * mm, text)
        baseline -= step

    descriptor = brand("descriptor")
    descriptor_w = tracked_width_mm(descriptor, 5.4, 0.5, FONT_LATIN)
    sheet.setFillColor(cmyk("gold"))
    tracked_text(
        sheet,
        descriptor,
        page_w - bleed - design["logo_x_mm"] - descriptor_w,
        bleed + design["block_bottom_mm"],
        5.4,
        0.5,
        FONT_LATIN,
    )


def _back(sheet, kind: str) -> None:
    spec = envelope_spec(kind)
    design = spec["design"]
    bleed = spec["bleed_mm"]
    page_w, page_h = envelope_page_mm(kind)

    _paper(sheet, page_w, page_h)
    apex_x = page_w / 2.0
    apex_y = page_h - bleed - design["flap_mm"]
    sheet.setStrokeColor(cmyk("gold"))
    sheet.setLineWidth(0.7)
    sheet.line(bleed * mm, (page_h - bleed) * mm, apex_x * mm, apex_y * mm)
    sheet.line((page_w - bleed) * mm, (page_h - bleed) * mm, apex_x * mm, apex_y * mm)
    sheet.setLineWidth(0.3)
    sheet.line(bleed * mm, (page_h - bleed) * mm, (page_w - bleed) * mm, (page_h - bleed) * mm)

    draw_seal(sheet, apex_x, apex_y, design["seal_mm"], cmyk("ink"), cmyk("gold"))

    bottom_h = 5.0
    bottom_w, _ = wordmark_size(bottom_h)
    draw_wordmark(
        sheet,
        (page_w - bottom_w) / 2.0,
        bleed + 10.0,
        bottom_h,
        cmyk("ink"),
        cmyk("gold"),
    )


def build_envelope(kind: str) -> Path:
    register_fonts()
    spec = envelope_spec(kind)
    page_w, page_h = envelope_page_mm(kind)
    target = OUT / ("envelope_" + kind.lower() + "_print.pdf")
    target.parent.mkdir(parents=True, exist_ok=True)
    sheet = canvas.Canvas(str(target), pagesize=(page_w * mm, page_h * mm))
    sheet.setTitle("MERIDIAN " + kind + " envelope - print ready, 3 mm bleed")
    sheet.setAuthor("MERIDIAN Brand Office")
    sheet.setSubject(
        kind
        + ": trim "
        + str(spec["trim_mm"][0])
        + " x "
        + str(spec["trim_mm"][1])
        + " mm, page "
        + str(page_w)
        + " x "
        + str(page_h)
        + " mm"
    )
    _front(sheet, kind)
    draw_crop_marks(sheet, page_w, page_h, spec["trim_mm"][0], spec["trim_mm"][1], spec["bleed_mm"])
    sheet.showPage()
    _back(sheet, kind)
    draw_crop_marks(sheet, page_w, page_h, spec["trim_mm"][0], spec["trim_mm"][1], spec["bleed_mm"])
    sheet.showPage()
    sheet.save()

    bleed = spec["bleed_mm"]
    set_print_boxes(
        target,
        (bleed, bleed, bleed + spec["trim_mm"][0], bleed + spec["trim_mm"][1]),
    )
    return target


def build_envelopes() -> list[Path]:
    return [build_envelope(kind) for kind in ("DL", "C4")]


if __name__ == "__main__":
    for path in build_envelopes():
        print(path.name)
