"""Acceptance checks for the MERIDIAN stationery kit (AC1-AC4 plus print specs).

Every check returns Result rows carrying the measured value, the expectation and
the tolerance, so the same functions feed the docs/checks logs, the pytest
suite and the review package. Checks take explicit paths so the negative tests
can point them at broken fixtures.
"""
from __future__ import annotations

import posixpath
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import fitz
from lxml import etree
from PIL import Image

MM_PER_PT = 25.4 / 72.0
EMU_PER_MM = 36000.0
SIZE_TOL_MM = 0.3
BLEED_MM = 3.0

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"

CONTACT_PHRASE = "示例大道 88 号"
RECIPIENT = "示例科技有限公司"
SIGNER = "张三（虚构）"

# Names that must never appear in a kit that is supposed to be entirely fictional.
REAL_ENTITIES = (
    "腾讯", "阿里巴巴", "百度", "字节跳动", "华为", "小米", "京东", "美团",
    "中国工商银行", "招商银行", "中国银行", "建设银行", "平安保险",
    "Apple", "Google", "Microsoft", "Amazon", "Meta",
)


@dataclass
class Result:
    """One row of evidence: what was measured, what was expected, pass or fail."""

    name: str
    ok: bool
    detail: str

    def line(self) -> str:
        return ("PASS " if self.ok else "FAIL ") + self.name + "  " + self.detail


@dataclass
class DocxImage:
    part: str
    width_mm: float
    height_mm: float
    pixels: tuple[int, int]
    dpi: float


@dataclass
class HeaderFooter:
    kind: str
    part: str
    text: str
    images: list[DocxImage] = field(default_factory=list)
    fields: list[str] = field(default_factory=list)
    bottom_border: bool = False
    top_border: bool = False


def _read_parts(path: Path) -> dict[str, bytes]:
    with zipfile.ZipFile(path) as archive:
        return {info.filename: archive.read(info.filename) for info in archive.infolist()}


def _rels(parts: dict[str, bytes], part: str) -> dict[str, str]:
    folder, name = posixpath.split(part)
    rels_name = posixpath.join(folder, "_rels", name + ".rels")
    if rels_name not in parts:
        return {}
    root = etree.fromstring(parts[rels_name])
    return {rel.get("Id"): rel.get("Target") for rel in root}


def _part_text(root) -> str:
    chunks = []
    for node in root.iter(W + "t"):
        chunks.append(node.text or "")
    return "".join(chunks)


def _resolve_target(part: str, target: str) -> str:
    folder = posixpath.dirname(part)
    return posixpath.normpath(posixpath.join(folder, target))


def _images(parts: dict[str, bytes], part: str, root) -> list[DocxImage]:
    rels = _rels(parts, part)
    found: list[DocxImage] = []
    for drawing in root.iter(W + "drawing"):
        extent = drawing.find(".//" + WP + "extent")
        if extent is None:
            continue
        width_mm = int(extent.get("cx")) / EMU_PER_MM
        height_mm = int(extent.get("cy")) / EMU_PER_MM
        blip = drawing.find(".//" + A + "blip")
        target = rels.get(blip.get(R + "embed")) if blip is not None else None
        if target is None:
            continue
        media = _resolve_target(part, target)
        blob = parts.get(media, b"")
        try:
            width_px, height_px = Image.open(__import__("io").BytesIO(blob)).size
        except Exception:
            width_px, height_px = 0, 0
        dpi = (width_px / (width_mm / 25.4)) if width_mm else 0.0
        found.append(DocxImage(media, round(width_mm, 2), round(height_mm, 2), (width_px, height_px), round(dpi, 1)))
    return found


def _story(parts: dict[str, bytes], part: str) -> HeaderFooter:
    root = etree.fromstring(parts[part])
    fields = [(node.text or "").strip() for node in root.iter(W + "instrText")]
    kind = "header" if "/header" in part else "footer"
    return HeaderFooter(
        kind=kind,
        part=part,
        text=_part_text(root).strip(),
        images=_images(parts, part, root),
        fields=[value for value in fields if value],
        bottom_border=root.find(".//" + W + "pBdr/" + W + "bottom") is not None,
        top_border=root.find(".//" + W + "pBdr/" + W + "top") is not None,
    )


def docx_report(path: Path) -> dict:
    """Structural report: section geometry, headers and footers by Word role."""
    parts = _read_parts(path)
    document = etree.fromstring(parts["word/document.xml"])
    sect = document.find(".//" + W + "body/" + W + "sectPr")
    if sect is None:
        raise ValueError("no sectPr in " + path.name)
    rels = _rels(parts, "word/document.xml")
    header_refs: dict[str, str] = {}
    footer_refs: dict[str, str] = {}
    for node in sect.findall(W + "headerReference"):
        target = rels.get(node.get(R + "id"))
        if target:
            header_refs[node.get(W + "type") or "default"] = _resolve_target("word/document.xml", target)
    for node in sect.findall(W + "footerReference"):
        target = rels.get(node.get(R + "id"))
        if target:
            footer_refs[node.get(W + "type") or "default"] = _resolve_target("word/document.xml", target)
    page_size = sect.find(W + "pgSz")
    margins = sect.find(W + "pgMar")
    fonts = _font_fallbacks(parts)
    styles = _style_summary(parts)
    return {
        "titlePg": sect.find(W + "titlePg") is not None,
        "sections": len(document.findall(".//" + W + "sectPr")),
        "page_mm": (
            round(int(page_size.get(W + "w")) / 20.0, 2),
            round(int(page_size.get(W + "h")) / 20.0, 2),
        ),
        "margins_twips": {key: int(margins.get(W + key)) for key in ("top", "right", "bottom", "left", "header", "footer")},
        "headers": {kind: _story(parts, part) for kind, part in header_refs.items()},
        "footers": {kind: _story(parts, part) for kind, part in footer_refs.items()},
        "font_fallbacks": fonts,
        "styles": styles,
    }


def _font_fallbacks(parts: dict[str, bytes]) -> dict[str, str]:
    if "word/fontTable.xml" not in parts:
        return {}
    root = etree.fromstring(parts["word/fontTable.xml"])
    fallbacks: dict[str, str] = {}
    for font in root.findall(W + "font"):
        alt = font.find(W + "altName")
        if alt is not None:
            fallbacks[font.get(W + "name")] = alt.get(W + "val")
    return fallbacks


def _style_summary(parts: dict[str, bytes]) -> dict[str, dict]:
    if "word/styles.xml" not in parts:
        return {}
    root = etree.fromstring(parts["word/styles.xml"])
    summary: dict[str, dict] = {}
    for style in root.findall(W + "style"):
        name = style.find(W + "name")
        if name is None:
            continue
        fonts = style.find(".//" + W + "rFonts")
        size = style.find(".//" + W + "sz")
        summary[name.get(W + "val")] = {
            "eastAsia": fonts.get(W + "eastAsia") if fonts is not None else None,
            "ascii": fonts.get(W + "ascii") if fonts is not None else None,
            "size_pt": round(int(size.get(W + "val")) / 2.0, 2) if size is not None else None,
        }
    return summary


def _page_sizes_mm(pdf: Path) -> list[tuple[float, float]]:
    with fitz.open(pdf) as document:
        return [(round(page.rect.width * MM_PER_PT, 2), round(page.rect.height * MM_PER_PT, 2)) for page in document]


def _page_trim_mm(pdf: Path) -> list[tuple[float, float, float, float]]:
    boxes = []
    with fitz.open(pdf) as document:
        for page in document:
            box = page.trimbox
            boxes.append(tuple(round(value * MM_PER_PT, 2) for value in (box.x0, box.y0, box.x1, box.y1)))
    return boxes


def _bleed_segments(pdf: Path, bleed_mm: float = BLEED_MM) -> list[int]:
    """Number of line segments that sit outside the trim area but inside the page."""
    counts = []
    with fitz.open(pdf) as document:
        for page in document:
            width = page.rect.width * MM_PER_PT
            height = page.rect.height * MM_PER_PT
            count = 0
            for drawing in page.get_drawings():
                for item in drawing["items"]:
                    if item[0] != "l":
                        continue
                    start, end = item[1], item[2]
                    x = (start.x + end.x) / 2.0 * MM_PER_PT
                    y = (start.y + end.y) / 2.0 * MM_PER_PT
                    if x < bleed_mm or x > width - bleed_mm or y < bleed_mm or y > height - bleed_mm:
                        count += 1
            counts.append(count)
    return counts


def _pdf_texts(pdf: Path) -> list[str]:
    with fitz.open(pdf) as document:
        return [page.get_text("text") for page in document]


def _close(value: float, expected: float, tol: float = SIZE_TOL_MM) -> bool:
    return abs(value - expected) <= tol


# --------------------------------------------------------------------------- AC1
def check_ac1(template: Path, renders: Path) -> list[Result]:
    """AC1: the first page header/footer must differ from the continuation one."""
    report = docx_report(template)
    results: list[Result] = []
    results.append(Result("ac1.titlePg", report["titlePg"], "w:titlePg present=" + str(report["titlePg"])))
    first = report["headers"].get("first")
    default = report["headers"].get("default")
    results.append(Result("ac1.both_headers", first is not None and default is not None,
                          "header parts first/default = " + str(sorted(report["headers"]))))
    if first is None or default is None:
        return results
    results.append(Result("ac1.first_distinct", first.part != default.part,
                          "first=" + first.part + " default=" + default.part))
    first_logo = first.images[0] if first.images else None
    results.append(Result("ac1.first_logo_60mm", bool(first_logo) and _close(first_logo.width_mm, 60.0),
                          "first logo width=%s mm (expect 60.0 +-0.3)" % (first_logo.width_mm if first_logo else "none")))
    results.append(Result("ac1.first_no_page_field", not first.fields,
                          "first header fields=" + repr(first.fields)))
    default_logo = default.images[0] if default.images else None
    results.append(Result("ac1.default_logo_9mm", bool(default_logo) and _close(default_logo.width_mm, 9.0),
                          "continuation logo width=%s mm (expect 9.0 +-0.3)" % (default_logo.width_mm if default_logo else "none")))
    results.append(Result("ac1.default_page_fields",
                          {"PAGE", "NUMPAGES"}.issubset({value.split()[0] for value in default.fields if value.split()}),
                          "continuation header fields=" + repr(default.fields)))
    least_dpi = min((image.dpi for image in list(first.images) + list(default.images)), default=0.0)
    results.append(Result("ac1.logo_dpi_300", least_dpi >= 300.0,
                          "effective logo dpi=%s (expect >=300, bitmap at 2x)" % least_dpi))
    first_footer = report["footers"].get("first")
    default_footer = report["footers"].get("default")
    results.append(Result("ac1.first_footer_contacts",
                          bool(first_footer) and CONTACT_PHRASE in first_footer.text,
                          "first footer text=" + (first_footer.text[:40] if first_footer else "none")))
    results.append(Result("ac1.continuation_footer_empty",
                          bool(default_footer) and CONTACT_PHRASE not in default_footer.text,
                          "continuation footer text=" + repr(default_footer.text if default_footer else "none")))
    p1, p2 = renders / "letterhead-docx-p1.png", renders / "letterhead-docx-p2.png"
    same = p1.exists() and p2.exists() and p1.read_bytes() == p2.read_bytes()
    results.append(Result("ac1.screenshots", p1.exists() and p2.exists() and not same,
                          "letterhead-docx-p1.png=%d bytes, letterhead-docx-p2.png=%d bytes, identical=%s"
                          % (p1.stat().st_size if p1.exists() else 0, p2.stat().st_size if p2.exists() else 0, same)))
    return results


# --------------------------------------------------------------------------- AC2
def check_ac2(envelopes: dict[str, Path]) -> list[Result]:
    """AC2: page size = trim size + 3 mm bleed on every side, TrimBox on the trim."""
    results: list[Result] = []
    for kind, path in sorted(envelopes.items()):
        trim_w, trim_h = {"DL": (220.0, 110.0), "C4": (229.0, 324.0)}[kind]
        sizes = _page_sizes_mm(path)
        expected = (trim_w + 2 * BLEED_MM, trim_h + 2 * BLEED_MM)
        ok = len(sizes) == 2 and all(_close(w, expected[0]) and _close(h, expected[1]) for w, h in sizes)
        results.append(Result("ac2." + kind.lower() + ".page_size", ok,
                              "media boxes=%s mm, expect %s mm (trim %sx%s + 3 mm bleed)"
                              % (sizes, (round(expected[0], 2), round(expected[1], 2)), trim_w, trim_h)))
        trims = _page_trim_mm(path)
        trim_ok = len(trims) == 2 and all(
            _close(box[2] - box[0], trim_w) and _close(box[3] - box[1], trim_h)
            and _close(box[0], BLEED_MM) and _close(box[1], BLEED_MM)
            for box in trims
        )
        results.append(Result("ac2." + kind.lower() + ".trimbox", trim_ok,
                              "TrimBox=%s mm, expect (3, 3, %.1f, %.1f)" % (trims, BLEED_MM + trim_w, BLEED_MM + trim_h)))
        marks = _bleed_segments(path)
        results.append(Result("ac2." + kind.lower() + ".crop_marks", all(count >= 8 for count in marks),
                              "segments inside the bleed band per page=" + str(marks) + " (expect >=8)"))
    return results


# --------------------------------------------------------------------------- AC3
def check_ac3(sample: Path, preview: Path, renders: Path) -> list[Result]:
    """AC3: a letter longer than one page must pick up the continuation layout."""
    report = docx_report(sample)
    results: list[Result] = []
    results.append(Result("ac3.titlePg", report["titlePg"] and report["sections"] == 1,
                          "single section=" + str(report["sections"] == 1) + ", titlePg=" + str(report["titlePg"])))
    pages = _pdf_texts(preview) if preview.exists() else []
    results.append(Result("ac3.page_count", len(pages) >= 2, "exported pages=" + str(len(pages))))
    if len(pages) < 2:
        return results
    page2 = pages[1]
    results.append(Result("ac3.page2_header", "第 2 页 / 共 2 页" in page2,
                          "page 2 header quote=" + repr(page2.strip().splitlines()[0] if page2.strip() else "")))
    results.append(Result("ac3.page2_no_contacts", CONTACT_PHRASE not in page2,
                          "page 2 contains the first-page contact bar=" + str(CONTACT_PHRASE in page2)))
    with fitz.open(preview) as document:
        first_images = [round(rect.width * MM_PER_PT, 2) for image in document[0].get_images(full=True)
                        for rect in document[0].get_image_rects(image[0])]
        second_images = [round(rect.width * MM_PER_PT, 2) for image in document[1].get_images(full=True)
                         for rect in document[1].get_image_rects(image[0])]
    results.append(Result("ac3.page1_full_logo", any(_close(width, 60.0) for width in first_images),
                          "page 1 header logo widths=" + str(first_images)))
    results.append(Result("ac3.page2_small_logo", any(_close(width, 9.0) for width in second_images),
                          "page 2 header logo widths=" + str(second_images)))
    p1, p2 = renders / "sample-letter-p1.png", renders / "sample-letter-p2.png"
    same = p1.exists() and p2.exists() and p1.read_bytes() == p2.read_bytes()
    results.append(Result("ac3.screenshots", p1.exists() and p2.exists() and not same,
                          "sample-letter-p1.png=%d bytes, sample-letter-p2.png=%d bytes"
                          % (p1.stat().st_size if p1.exists() else 0, p2.stat().st_size if p2.exists() else 0)))
    return results


# --------------------------------------------------------------------------- AC4
def _docx_text(path: Path) -> str:
    parts = _read_parts(path)
    return _part_text(etree.fromstring(parts["word/document.xml"]))


def check_ac4(sources: dict[str, str]) -> list[Result]:
    """AC4: recipient and signature are fictional, nothing points at a real entity."""
    results: list[Result] = []
    sample = sources.get("sample_letter.docx", "")
    results.append(Result("ac4.recipient", RECIPIENT in sample,
                          "sample letter recipient=" + repr(RECIPIENT) + " found=" + str(RECIPIENT in sample)))
    results.append(Result("ac4.signature", SIGNER in sample,
                          "sample letter signature=" + repr(SIGNER) + " found=" + str(SIGNER in sample)))
    unmarked = []
    for label, text in sources.items():
        for match in re.finditer("张三", text):
            tail = text[match.end():match.end() + 4]
            if not tail.startswith("（虚构）"):
                unmarked.append(label + "@" + str(match.start()))
    results.append(Result("ac4.signature_marked", not unmarked,
                          "occurrences of the name without the fictional marker=" + str(unmarked)))
    hits = []
    for label, text in sources.items():
        for entity in REAL_ENTITIES:
            if entity in text:
                hits.append(label + ":" + entity)
    results.append(Result("ac4.no_real_entities", not hits,
                          "real entity hits=" + str(hits) + " (scanned " + str(len(sources)) + " texts)"))
    domains = set()
    for text in sources.values():
        domains.update(re.findall(r"[\w.+-]+@([\w.-]+)", text))
    odd = sorted(domain for domain in domains if domain not in {"example.com"})
    results.append(Result("ac4.sample_domains", not odd,
                          "e-mail domains=" + str(sorted(domains)) + ", unexpected=" + str(odd)))
    phones = sorted(set(re.findall(r"\b\d{3}-\d{4} \d{4}\b", " ".join(sources.values()))))
    results.append(Result("ac4.sample_phone", all(phone.startswith("000-0000") for phone in phones),
                          "phone numbers=" + str(phones)))
    return results


# ---------------------------------------------------------------- print letterhead
def check_letterhead_pdf(path: Path) -> list[Result]:
    """A4 print letterhead: exact size, first/continuation layout, vector logotype."""
    results: list[Result] = []
    sizes = _page_sizes_mm(path)
    ok = len(sizes) == 2 and all(_close(w, 210.0) and _close(h, 297.0) for w, h in sizes)
    results.append(Result("letterhead.a4", ok, "page sizes=" + str(sizes) + " mm (expect 210x297)"))
    texts = _pdf_texts(path)
    if len(texts) < 2:
        return results
    results.append(Result("letterhead.p1_contacts", CONTACT_PHRASE in texts[0],
                          "page 1 contact bar found=" + str(CONTACT_PHRASE in texts[0])))
    results.append(Result("letterhead.p2_page_number", "第 2 页 / 共 2 页" in texts[1],
                          "page 2 footer text=" + repr(texts[1].strip().splitlines()[-1] if texts[1].strip() else "")))
    with fitz.open(path) as document:
        raster = [len(page.get_images(full=True)) for page in document]
        drawings = [len(page.get_drawings()) for page in document]
    results.append(Result("letterhead.vector_logo", all(count == 0 for count in raster) and all(count >= 3 for count in drawings),
                          "raster images per page=" + str(raster) + ", vector paths per page=" + str(drawings)))
    return results


# ------------------------------------------------------------------ electronic print PDF
def check_ac5(electronic: Path) -> list[Result]:
    """The .docx template exported to a directly printable A4 PDF."""
    if not electronic.exists():
        return [Result("ac5.electronic_pdf_pages", False, "missing " + electronic.name)]
    raw = electronic.read_bytes()
    sizes = _page_sizes_mm(electronic)
    header_ok = raw.startswith(b"%PDF-")
    tail_ok = raw.rstrip().endswith(b"%%EOF")
    results: list[Result] = [
        Result(
            "ac5.electronic_pdf_pages",
            len(sizes) == 2 and header_ok and tail_ok,
            "pages=" + str(len(sizes)) + " (expect 2), %PDF- header=" + str(header_ok)
            + ", %%EOF trailer=" + str(tail_ok),
        ),
        Result(
            "ac5.electronic_pdf_a4",
            len(sizes) == 2 and all(_close(width, 210.0) and _close(height, 297.0) for width, height in sizes),
            "page sizes=" + str(sizes) + " mm (expect 210x297)",
        ),
    ]
    texts = _pdf_texts(electronic)
    page1 = texts[0] if texts else ""
    page2 = texts[1] if len(texts) > 1 else ""
    differs = (
        bool(page1)
        and bool(page2)
        and page1 != page2
        and CONTACT_PHRASE in page1
        and CONTACT_PHRASE not in page2
        and "第 2 页" in page2
    )
    brand = "MERIDIAN" in (page1 + page2)
    marker = "（虚构）" in (page1 + page2)
    results.append(
        Result(
            "ac5.electronic_headers_differ",
            differs and brand and marker,
            "page1 contacts=" + str(CONTACT_PHRASE in page1)
            + " page2 contacts=" + str(CONTACT_PHRASE in page2)
            + " page2 page number=" + str("第 2 页" in page2)
            + " brand=" + str(brand) + " fictional marker=" + str(marker),
        )
    )
    return results


# ------------------------------------------------------------------ design sources
DESIGN_FILES = {
    "letterhead-first.svg": (210, 297),
    "letterhead-continuation.svg": (210, 297),
    "envelope-dl-front.svg": (220, 110),
    "envelope-dl-back.svg": (220, 110),
    "envelope-c4-front.svg": (229, 324),
    "envelope-c4-back.svg": (229, 324),
}


def _svg_size(root) -> tuple[float, float]:
    def value(raw: str) -> float:
        return float(re.sub(r"[^0-9.]", "", raw or "0"))

    width = value(root.get("width"))
    height = value(root.get("height"))
    return round(width, 2), round(height, 2)


def check_design(design_dir: Path) -> list[Result]:
    """Figma-importable vector sources: exact trim size, pure vector, brand text."""
    results: list[Result] = []
    for name, (width_mm, height_mm) in DESIGN_FILES.items():
        path = design_dir / name
        if not path.exists():
            results.append(Result("design." + name, False, "missing"))
            continue
        root = etree.fromstring(path.read_bytes())
        size = _svg_size(root)
        size_ok = _close(size[0], width_mm) and _close(size[1], height_mm)
        raster = list(root.iter("{http://www.w3.org/2000/svg}image"))
        text = "".join(root.itertext())
        results.append(Result(
            "design." + name,
            size_ok and not raster and "MERIDIAN" in text,
            "width x height=%sx%s mm (expect %sx%s), <image> nodes=%d, brand text=%s"
            % (size[0], size[1], width_mm, height_mm, len(raster), "MERIDIAN" in text),
        ))
    return results


# ------------------------------------------------------------------ repo hygiene
def _patterns() -> dict[str, list[str]]:
    """Ban lists assembled from fragments so this file never matches itself."""
    backslash = re.escape(chr(92))
    dot = re.escape(".")
    return {
        "credentials": ["cp" + "h_", "Bear" + "er ", "postgres" + "://", "passw" + "ord=", "Pg" + "Dazi", "154" + "33"],
        "local paths": ["[A-Za-z]:" + backslash, backslash + "Us" + "ers" + backslash, "/ho" + "me/"],
        "loopback hosts": ["local" + "host", "127" + dot + "0" + dot + "0" + dot + "1", "0" + dot + "0" + dot + "0" + dot + "0"],
        "stubs": ["TO" + "DO", "占" + "位", "place" + "holder", "待" + "补"],
        "hashes": [r"\b[0-9a-f]{40}\b"],
    }


TEXT_SUFFIXES = {".md", ".py", ".json", ".xml", ".svg", ".txt", ".yml", ".yaml", ".log", ".gitignore", ".cfg", ".toml"}


def _iter_text_files(root: Path):
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in {"out", "__pycache__", ".git", ".venv"} for part in path.parts):
            continue
        if path.suffix.lower() in TEXT_SUFFIXES or path.name == ".gitignore":
            yield path


def check_hygiene(root: Path) -> list[Result]:
    """No secrets, no absolute host paths, no unfinished markers, no junk folders."""
    results: list[Result] = []
    hits: dict[str, list[str]] = {key: [] for key in _patterns()}
    scanned = 0
    for path in _iter_text_files(root):
        scanned += 1
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for label, patterns in _patterns().items():
            for pattern in patterns:
                for match in re.finditer(pattern, text):
                    hits[label].append(str(path.relative_to(root)) + ":" + match.group(0)[:12])
    for label, found in hits.items():
        results.append(Result("hygiene." + label.replace(" ", "_"), not found,
                              "matches=" + str(found[:5]) + " (scanned " + str(scanned) + " text files)"))
    junk = [str(path.relative_to(root)) for path in root.rglob("*")
            if path.is_dir() and path.name in {"node_modules", ".venv", "__MACOSX"}]
    results.append(Result("hygiene.no_junk_dirs", not junk, "junk directories=" + str(junk)))
    return results


# ------------------------------------------------------------------------- driver
def run_all(root: Path) -> list[Result]:
    env = {
        "letterhead": root / "out" / "letterhead_a4_print.pdf",
        "dl": root / "out" / "envelope_dl_print.pdf",
        "c4": root / "out" / "envelope_c4_print.pdf",
        "template": root / "out" / "letterhead_template.docx",
        "sample": root / "out" / "sample_letter.docx",
        "template_pdf": root / "out" / "preview" / "letterhead_template.pdf",
        "sample_pdf": root / "out" / "preview" / "sample_letter.pdf",
        "electronic": root / "out" / "letterhead_electronic.pdf",
    }
    renders = root / "docs" / "checks" / "render"
    results = check_hygiene(root)
    results += check_letterhead_pdf(env["letterhead"])
    results += check_ac5(env["electronic"])
    results += check_ac1(env["template"], renders)
    results += check_ac2({"DL": env["dl"], "C4": env["c4"]})
    results += check_ac3(env["sample"], env["sample_pdf"], renders)
    sources = {"sample_letter.docx": _docx_text(env["sample"])}
    if env["sample_pdf"].exists():
        for index, text in enumerate(_pdf_texts(env["sample_pdf"]), start=1):
            sources["sample_letter.pdf#p" + str(index)] = text
    if env["letterhead"].exists():
        for index, text in enumerate(_pdf_texts(env["letterhead"]), start=1):
            sources["letterhead.pdf#p" + str(index)] = text
    results += check_ac4(sources)
    results += check_design(root / "design")
    return results


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    results = run_all(root)
    for result in results:
        print(result.line())
    failed = [result for result in results if not result.ok]
    print("")
    print("checks: %d, passed: %d, failed: %d" % (len(results), len(results) - len(failed), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
