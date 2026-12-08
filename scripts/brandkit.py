"""Brand tokens, font registration and vector helpers for the MERIDIAN kit.

Unit convention: every public helper takes millimetres; type sizes are given in
points so they read the way a designer writes them. Internally the helpers
convert millimetres to PDF points (1 mm = 2.8346 pt) and keep the layout in
points, which is what ReportLab draws with.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from reportlab.lib.colors import CMYKColor, HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT = Path(__file__).resolve().parents[1]
TOKENS = json.loads((ROOT / "brand" / "brand-tokens.json").read_text(encoding="utf-8"))

FONT_CJK = "KitCJK"
FONT_CJK_BOLD = "KitCJKBold"
FONT_SONG = "KitSong"
FONT_LATIN = "KitLatin"
FONT_LATIN_BOLD = "KitLatinBold"

_FONT_FILES = {
    FONT_CJK: ["msyh.ttc", "NotoSansCJK-Regular.ttc", "NotoSansSC-Regular.otf", "PingFang.ttc", "DejaVuSans.ttf"],
    FONT_CJK_BOLD: ["msyhbd.ttc", "NotoSansCJK-Bold.ttc", "NotoSansSC-Bold.otf"],
    FONT_SONG: ["simsun.ttc", "Songti.ttc", "NotoSerifCJK-Regular.ttc", "DejaVuSerif.ttf"],
    FONT_LATIN: ["arial.ttf", "LiberationSans-Regular.ttf", "DejaVuSans.ttf"],
    FONT_LATIN_BOLD: ["arialbd.ttf", "LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
}


def _font_dirs() -> list[Path]:
    """Directories searched for the font files; KIT_FONT_DIR takes precedence."""
    dirs: list[Path] = []
    extra = os.environ.get("KIT_FONT_DIR")
    if extra:
        dirs.append(Path(extra))
    windir = os.environ.get("WINDIR")
    if windir:
        dirs.append(Path(windir) / "Fonts")
    dirs.extend(
        [
            Path("/usr/share/fonts"),
            Path("/usr/local/share/fonts"),
            Path("/System/Library/Fonts"),
            Path.home() / "Library" / "Fonts",
        ]
    )
    return [d for d in dirs if d.is_dir()]


def _locate(filename: str) -> Path | None:
    for directory in _font_dirs():
        direct = directory / filename
        if direct.is_file():
            return direct
        for hit in directory.rglob(filename):
            if hit.is_file():
                return hit
    return None


_registered = False


def register_fonts() -> dict[str, str]:
    """Register the five brand faces with ReportLab; raises with the missing file names."""
    global _registered
    if _registered:
        return {name: name for name in _FONT_FILES}
    missing: list[str] = []
    for name, candidates in _FONT_FILES.items():
        path = None
        for candidate in candidates:
            path = _locate(candidate)
            if path is not None:
                break
        if path is None:
            missing.append(f"{name} ({candidates[0]})")
            continue
        if path.suffix.lower() == ".ttc":
            pdfmetrics.registerFont(TTFont(name, str(path), subfontIndex=0))
        else:
            pdfmetrics.registerFont(TTFont(name, str(path)))
    if missing:
        raise FileNotFoundError("missing brand font files: " + "; ".join(missing))
    _registered = True
    return {name: name for name in _FONT_FILES}


def brand(key: str) -> str:
    return TOKENS["brand"][key]


def grid(key: str):
    return TOKENS["grid"][key]


def color(key: str) -> HexColor:
    return HexColor(TOKENS["colors"][key])


def cmyk(key: str) -> CMYKColor:
    return CMYKColor(*TOKENS["colors"]["cmyk"][key])


def envelope_spec(kind: str) -> dict:
    return TOKENS["envelopes"][kind]


def envelope_page_mm(kind: str) -> tuple[float, float]:
    spec = envelope_spec(kind)
    trim_w, trim_h = spec["trim_mm"]
    bleed = spec["bleed_mm"]
    return (trim_w + 2 * bleed, trim_h + 2 * bleed)


def _tracked_width_pt(text: str, size_pt: float, tracking_pt: float, font: str) -> float:
    if not text:
        return 0.0
    width = sum(pdfmetrics.stringWidth(ch, font, size_pt) for ch in text)
    return width + tracking_pt * (len(text) - 1)


def _tracked_text_pt(c, text: str, x_pt: float, y_pt: float, size_pt: float, tracking_pt: float, font: str) -> float:
    c.setFont(font, size_pt)
    cursor = x_pt
    for ch in text:
        c.drawString(cursor, y_pt, ch)
        cursor += pdfmetrics.stringWidth(ch, font, size_pt) + tracking_pt
    return cursor - tracking_pt


def tracked_width_mm(text: str, size_pt: float, tracking_mm: float, font: str = FONT_LATIN) -> float:
    """Width of letterspaced text in millimetres."""
    return _tracked_width_pt(text, size_pt, tracking_mm * mm, font) / mm


def tracked_text(c, text: str, x_mm: float, y_mm: float, size_pt: float, tracking_mm: float, font: str = FONT_LATIN) -> float:
    """Draw letterspaced text at a millimetre position; returns the right edge in mm."""
    right_pt = _tracked_text_pt(c, text, x_mm * mm, y_mm * mm, size_pt, tracking_mm * mm, font)
    return right_pt / mm


def draw_mark(c, x_mm: float, y_mm: float, size_mm: float, ink=None, gold=None) -> None:
    """Square monogram: outlined square with an M polyline and a gold foot mark."""
    ink = ink if ink is not None else color("ink")
    gold = gold if gold is not None else color("gold")
    x, y, size = x_mm * mm, y_mm * mm, size_mm * mm
    c.saveState()
    c.setStrokeColor(ink)
    c.setLineWidth(size * 0.075)
    c.roundRect(x, y, size, size, size * 0.10, stroke=1, fill=0)
    path = c.beginPath()
    path.moveTo(x + size * 0.22, y + size * 0.30)
    path.lineTo(x + size * 0.22, y + size * 0.70)
    path.lineTo(x + size * 0.50, y + size * 0.44)
    path.lineTo(x + size * 0.78, y + size * 0.70)
    path.lineTo(x + size * 0.78, y + size * 0.30)
    c.drawPath(path)
    c.setFillColor(gold)
    c.rect(x + size * 0.22, y + size * 0.155, size * 0.12, size * 0.05, stroke=0, fill=1)
    c.restoreState()


def _latin_pt(height_mm: float) -> float:
    return height_mm * 0.55 * mm


def wordmark_size(height_mm: float) -> tuple[float, float]:
    """Overall (width_mm, height_mm) of the horizontal lockup."""
    register_fonts()
    latin_pt = _latin_pt(height_mm)
    tracking_pt = latin_pt * 0.16
    latin_w = _tracked_width_pt("MERIDIAN", latin_pt, tracking_pt, FONT_LATIN_BOLD) / mm
    cjk_w = height_mm * 0.42 * 4
    width = height_mm + height_mm * 0.38 + latin_w + height_mm * 0.36 + height_mm * 0.30 + cjk_w
    return width, height_mm


def draw_wordmark(c, x_mm: float, y_mm: float, height_mm: float, ink=None, gold=None) -> tuple[float, float]:
    """Draw the horizontal wordmark lockup; returns (width_mm, height_mm)."""
    register_fonts()
    ink = ink if ink is not None else color("ink")
    gold = gold if gold is not None else color("gold")
    width, height = wordmark_size(height_mm)
    x, y = x_mm * mm, y_mm * mm
    h = height_mm * mm
    draw_mark(c, x_mm, y_mm, height_mm, ink, gold)
    latin_pt = _latin_pt(height_mm)
    tracking_pt = latin_pt * 0.16
    cursor = x + h + h * 0.38
    c.setFillColor(ink)
    latin_end = _tracked_text_pt(c, "MERIDIAN", cursor, y + h * 0.33, latin_pt, tracking_pt, FONT_LATIN_BOLD)
    c.setStrokeColor(gold)
    c.setLineWidth(h * 0.026)
    divider = latin_end + h * 0.36
    c.line(divider, y + h * 0.10, divider, y + h * 0.90)
    c.setFillColor(ink)
    c.setFont(FONT_CJK, h * 0.42)
    c.drawString(divider + h * 0.30, y + h * 0.28, brand("cjk"))
    return width, height


def draw_seal(c, cx_mm: float, cy_mm: float, radius_mm: float, ink=None, gold=None) -> None:
    """Circular seal mark used on the envelope flap."""
    ink = ink if ink is not None else color("ink")
    gold = gold if gold is not None else color("gold")
    cx, cy, radius = cx_mm * mm, cy_mm * mm, radius_mm * mm
    c.saveState()
    c.setFillColor(cmyk("paper"))
    c.circle(cx, cy, radius, stroke=0, fill=1)
    c.setStrokeColor(gold)
    c.setLineWidth(radius * 0.09)
    c.circle(cx, cy, radius, stroke=1, fill=0)
    draw_mark(c, cx_mm - radius_mm * 0.52, cy_mm - radius_mm * 0.52, radius_mm * 1.04, ink, gold)
    c.restoreState()


def draw_crop_marks(c, page_w_mm: float, page_h_mm: float, trim_w_mm: float, trim_h_mm: float, bleed_mm: float) -> None:
    """Corner crop marks that live strictly inside the bleed area."""
    c.saveState()
    c.setStrokeColor(cmyk("black"))
    c.setLineWidth(0.25)
    x0, y0 = bleed_mm, bleed_mm
    x1, y1 = bleed_mm + trim_w_mm, bleed_mm + trim_h_mm
    ext = bleed_mm - 0.8
    for x_mm, y_mm, sx, sy in ((x0, y0, -1, -1), (x1, y0, 1, -1), (x0, y1, -1, 1), (x1, y1, 1, 1)):
        x, y = x_mm * mm, y_mm * mm
        c.line(x + sx * 0.8 * mm, y, x + sx * ext * mm, y)
        c.line(x, y + sy * 0.8 * mm, x, y + sy * ext * mm)
    c.restoreState()
