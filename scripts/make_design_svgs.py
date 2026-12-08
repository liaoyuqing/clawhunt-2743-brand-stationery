"""Vector design sources (SVG) that mirror the print artwork and open in Figma.

Figma imports SVG as editable vectors, so the four artworks and both letterhead
pages ship as millimetre-sized SVG files: 1 SVG user unit = 1 mm, width/height
carry the mm suffix, colours come from brand/brand-tokens.json.
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

from brandkit import ROOT, TOKENS

DESIGN = ROOT / "design"

C = TOKENS["colors"]
CONTACTS = TOKENS["contacts"]
BRAND = TOKENS["brand"]

SANS = "Microsoft YaHei, PingFang SC, Noto Sans SC, sans-serif"
SERIF = "SimSun, Songti SC, Noto Serif SC, serif"
LATIN = "Arial, Helvetica, Liberation Sans, sans-serif"


def _fmt(value: float) -> str:
    return ("%.2f" % value).rstrip("0").rstrip(".")


def _text(x: float, y: float, content: str, size: float, fill: str, family: str = SERIF,
          anchor: str = "start", weight: str = "normal", tracking: float = 0) -> str:
    attrs = [
        'x="%s"' % _fmt(x),
        'y="%s"' % _fmt(y),
        'font-family="%s"' % family,
        'font-size="%s"' % _fmt(size),
        'fill="%s"' % fill,
        'text-anchor="%s"' % anchor,
    ]
    if weight != "normal":
        attrs.append('font-weight="%s"' % weight)
    if tracking:
        attrs.append('letter-spacing="%s"' % _fmt(tracking))
    return "<text " + " ".join(attrs) + ">" + escape(content) + "</text>"


def _doc(width: float, height: float, title: str, body: list[str]) -> str:
    head = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="%smm" height="%smm" '
        'viewBox="0 0 %s %s" role="img">' % (_fmt(width), _fmt(height), _fmt(width), _fmt(height))
    )
    return "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            head,
            "<title>" + escape(title) + "</title>",
        ]
        + body
        + ["</svg>", ""]
    )


def _mark(x: float, y: float, size: float, ink: str, gold: str) -> list[str]:
    """Rounded-square monogram with the M polyline and the gold foot mark."""
    stroke = size * 0.075
    inner = 0.10 * size
    pts = [
        (x + size * 0.22, y + size * 0.30),
        (x + size * 0.22, y + size * 0.70),
        (x + size * 0.50, y + size * 0.44),
        (x + size * 0.78, y + size * 0.70),
        (x + size * 0.78, y + size * 0.30),
    ]
    path = "M " + " L ".join("%s %s" % (_fmt(px), _fmt(py)) for px, py in pts)
    return [
        '<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="none" stroke="%s" stroke-width="%s"/>'
        % (_fmt(x), _fmt(y), _fmt(size), _fmt(size), _fmt(inner), ink, _fmt(stroke)),
        '<path d="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linejoin="round"/>'
        % (path, ink, _fmt(stroke)),
        '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>'
        % (_fmt(x + size * 0.22), _fmt(y + size * 0.845), _fmt(size * 0.12), _fmt(size * 0.05), gold),
    ]


def _wordmark(x: float, top: float, height: float) -> list[str]:
    """Horizontal lockup: monogram, MERIDIAN, hairline divider, CJK word."""
    parts = _mark(x, top, height, C["ink"], C["gold"])
    latin_size = height * 0.55
    latin_y = top + height * 0.70
    latin_x = x + height * 1.38
    parts.append(_text(latin_x, latin_y, "MERIDIAN", latin_size, C["ink"], LATIN, weight="bold", tracking=latin_size * 0.16))
    divider = latin_x + latin_size * 4.6
    parts.append('<rect x="%s" y="%s" width="0.26" height="%s" fill="%s"/>'
                 % (_fmt(divider), _fmt(top + height * 0.10), _fmt(height * 0.80), C["gold"]))
    parts.append(_text(divider + height * 0.30, top + height * 0.72, BRAND["cjk"], height * 0.42, C["ink"], SANS))
    return parts


def letterhead_first() -> str:
    body = _wordmark(20, 12, 7.5)
    body.append('<rect x="20" y="30.4" width="170" height="0.23" fill="%s"/>' % C["rule"])
    body.append(_text(20, 288.4, CONTACTS["address"], 8, C["ink_soft"], SERIF))
    body.append(_text(20, 292.6, "电话 " + CONTACTS["phone"] + "  ·  " + CONTACTS["email"] + "  ·  " + CONTACTS["site"],
                      8, C["ink_soft"], SERIF))
    body.append(_text(20, 296.2, "M E M B E R   S P A C E   P L A T F O R M", 5.8, C["gold"], SANS, tracking=1.2))
    body.append('<rect x="20" y="2" width="170" height="1.2" fill="none"/>')
    return _doc(210, 297, "MERIDIAN A4 信纸 · 首页", body)


def letterhead_continuation() -> str:
    body = _mark(20, 12, 9, C["ink"], C["gold"])
    body.append(_text(190, 18.4, "第 2 页 / 共 2 页", 8.5, C["ink_soft"], SANS, anchor="end"))
    body.append('<rect x="20" y="30.4" width="170" height="0.23" fill="%s"/>' % C["rule"])
    body.append('<rect x="20" y="285.8" width="170" height="0.23" fill="%s"/>' % C["rule"])
    return _doc(210, 297, "MERIDIAN A4 信纸 · 续页", body)


def _contacts_block(x: float, bottom: float, size: float) -> list[str]:
    lines = [
        BRAND["name"],
        CONTACTS["address"],
        "电话 " + CONTACTS["phone"],
        CONTACTS["email"] + "  ·  " + CONTACTS["site"],
    ]
    parts = []
    for index, line in enumerate(lines):
        baseline = bottom - (len(lines) - 1 - index) * size * 1.55
        parts.append(_text(x, baseline, line, size, C["ink"], SERIF))
    return parts


def envelope_front(kind: str) -> str:
    spec = TOKENS["envelopes"][kind]
    width, height = spec["trim_mm"]
    strip = spec["design"]["strip_mm"]
    body = ['<rect x="0" y="0" width="%s" height="%s" fill="%s"/>' % (_fmt(width), _fmt(height), C["paper"])]
    body.append('<rect x="0" y="0" width="%s" height="%s" fill="%s"/>' % (_fmt(strip), _fmt(height), C["ink"]))
    body += _wordmark(spec["design"]["logo_x_mm"], spec["design"]["logo_top_mm"], spec["design"]["logo_h_mm"])
    body += _contacts_block(spec["design"]["logo_x_mm"], height - spec["design"]["block_bottom_mm"], 6.2)
    body.append(_text(width - 12, height - spec["design"]["block_bottom_mm"] + 1.4,
                      "MEMBER SPACE PLATFORM", 5.6, C["gold"], SANS, anchor="end", tracking=1.4))
    return _doc(width, height, "MERIDIAN " + kind + " 信封 · 正面", body)


def envelope_back(kind: str) -> str:
    spec = TOKENS["envelopes"][kind]
    width, height = spec["trim_mm"]
    flap = spec["design"]["flap_mm"]
    body = ['<rect x="0" y="0" width="%s" height="%s" fill="%s"/>' % (_fmt(width), _fmt(height), C["paper"])]
    body.append('<path d="M 0 0 L %s %s L %s 0" fill="none" stroke="%s" stroke-width="0.4"/>'
                % (_fmt(width / 2), _fmt(flap), _fmt(width), C["gold_soft"]))
    seal_size = spec["design"]["seal_mm"]
    cx, cy = width / 2, flap
    body.append('<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="%s" stroke-width="0.7"/>'
                % (_fmt(cx), _fmt(cy), _fmt(seal_size), C["paper"], C["gold"]))
    body += _mark(cx - seal_size * 0.52, cy - seal_size * 0.52, seal_size * 1.04, C["ink"], C["gold"])
    body.append(_text(width / 2, height - 8, "M E M B E R   S P A C E", 5.6, C["gold"], SANS, anchor="middle", tracking=1.4))
    return _doc(width, height, "MERIDIAN " + kind + " 信封 · 背面", body)


BUILDERS = {
    "letterhead-first.svg": letterhead_first,
    "letterhead-continuation.svg": letterhead_continuation,
    "envelope-dl-front.svg": lambda: envelope_front("DL"),
    "envelope-dl-back.svg": lambda: envelope_back("DL"),
    "envelope-c4-front.svg": lambda: envelope_front("C4"),
    "envelope-c4-back.svg": lambda: envelope_back("C4"),
}


def build_design_sources() -> list[Path]:
    DESIGN.mkdir(parents=True, exist_ok=True)
    written = []
    for name, builder in BUILDERS.items():
        target = DESIGN / name
        target.write_text(builder(), encoding="utf-8")
        written.append(target)
    return written


if __name__ == "__main__":
    for path in build_design_sources():
        print(path.name)
