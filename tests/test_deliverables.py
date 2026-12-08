"""Positive and negative cases for the four acceptance criteria and the extras.

Positive cases read the committed artefacts; negative cases build broken
fixtures in a temporary directory to prove the checks actually fail on them.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import fitz
import pytest
from docx import Document
from docx.shared import Cm, Mm
from PIL import Image
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from verify import (
    DESIGN_FILES,
    RECIPIENT,
    SIGNER,
    _page_sizes_mm,
    check_ac1,
    check_ac2,
    check_ac3,
    check_ac4,
    check_ac5,
    check_design,
    check_hygiene,
    check_letterhead_pdf,
    docx_report,
)


def _rows(results):
    return {result.name: result for result in results}


def _assert_ok(results, names=None):
    rows = _rows(results)
    selected = names or list(rows)
    bad = [rows[name].line() for name in selected if not rows[name].ok]
    assert not bad, "\n".join(bad)


def _assert_fail(results, name):
    rows = _rows(results)
    assert name in rows, "missing row " + name
    assert not rows[name].ok, "expected a failure for " + name + " but got: " + rows[name].line()


def _make_docx(path: Path, *, title_pg: bool = True, first_logo_cm: float | None = Cm(6.0),
               page_field: bool = True, mark_png: Path | None = None) -> Path:
    """Minimal letterhead-shaped DOCX used by the negative cases."""
    document = Document()
    section = document.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.top_margin = Mm(32)
    section.bottom_margin = Mm(22)
    section.left_margin = Mm(20)
    section.right_margin = Mm(20)
    section.header_distance = Mm(12)
    section.footer_distance = Mm(10)
    section.different_first_page_header_footer = title_pg
    if title_pg and first_logo_cm is not None and mark_png is not None:
        paragraph = section.first_page_header.paragraphs[0]
        paragraph.add_run().add_picture(str(mark_png), width=first_logo_cm)
    header = section.header.paragraphs[0]
    if mark_png is not None:
        header.add_run().add_picture(str(mark_png), width=Cm(0.9))
    if page_field:
        run = header.add_run()
        field = run._element.makeelement("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}instrText", {})
        field.text = " PAGE "
        run._element.append(field)
    document.add_paragraph("body")
    document.save(str(path))
    return path


# ------------------------------------------------------------------ positive AC1
def test_ac1_first_and_continuation_headers_differ(root: Path):
    results = check_ac1(root / "out" / "letterhead_template.docx", root / "docs" / "checks" / "render")
    _assert_ok(results)
    rows = _rows(results)
    assert "60.0 mm" in rows["ac1.first_logo_60mm"].detail
    assert "9.0 mm" in rows["ac1.default_logo_9mm"].detail


def test_ac1_negative_without_titlepg(root: Path, tmp_path: Path):
    path = _make_docx(tmp_path / "no-titlepg.docx", title_pg=False,
                      mark_png=root / "out" / "assets" / "mark-600dpi.png")
    _assert_fail(check_ac1(path, tmp_path), "ac1.titlePg")


def test_ac1_negative_first_page_header_missing(root: Path, tmp_path: Path):
    path = _make_docx(tmp_path / "no-first.docx", title_pg=True, first_logo_cm=None,
                      mark_png=root / "out" / "assets" / "mark-600dpi.png")
    _assert_fail(check_ac1(path, tmp_path), "ac1.both_headers")


def test_ac1_negative_logo_too_small(root: Path, tmp_path: Path):
    path = _make_docx(tmp_path / "small-logo.docx", first_logo_cm=Cm(4.0),
                      mark_png=root / "out" / "assets" / "mark-600dpi.png")
    _assert_fail(check_ac1(path, tmp_path), "ac1.first_logo_60mm")


# ------------------------------------------------------------------ positive AC2
def test_ac2_envelope_pages_are_trim_plus_bleed(root: Path):
    envelopes = {"DL": root / "out" / "envelope_dl_print.pdf", "C4": root / "out" / "envelope_c4_print.pdf"}
    results = check_ac2(envelopes)
    _assert_ok(results)
    assert len(results) == 6


def _blank_pdf(path: Path, width_mm: float, height_mm: float) -> Path:
    sheet = canvas.Canvas(str(path), pagesize=(width_mm * mm, height_mm * mm))
    for _ in range(2):
        sheet.rect(0, 0, width_mm * mm, height_mm * mm, stroke=0, fill=1)
        sheet.showPage()
    sheet.save()
    return path


def test_ac2_negative_page_without_bleed(tmp_path: Path):
    path = _blank_pdf(tmp_path / "trim-only.pdf", 220, 110)
    results = check_ac2({"DL": path})
    _assert_fail(results, "ac2.dl.page_size")


def test_ac2_negative_missing_trimbox(tmp_path: Path):
    path = _blank_pdf(tmp_path / "no-trimbox.pdf", 226, 116)
    results = check_ac2({"DL": path})
    rows = _rows(results)
    assert rows["ac2.dl.page_size"].ok
    _assert_fail(results, "ac2.dl.trimbox")


# ------------------------------------------------------------------ positive AC3
def test_ac3_sample_letter_uses_continuation_layout(root: Path):
    preview = root / "out" / "preview" / "sample_letter.pdf"
    if not preview.exists():
        pytest.skip("LibreOffice export missing; run scripts/build_all.py with SOFFICE_BIN")
    results = check_ac3(root / "out" / "sample_letter.docx", preview, root / "docs" / "checks" / "render")
    _assert_ok(results)
    assert _rows(results)["ac3.page2_header"].detail.count("第 2 页 / 共 2 页") == 1


def test_ac3_negative_missing_page_field(root: Path, tmp_path: Path):
    path = _make_docx(tmp_path / "no-field.docx", page_field=False,
                      mark_png=root / "out" / "assets" / "mark-600dpi.png")
    report = docx_report(path)
    fields = report["headers"]["default"].fields
    assert "PAGE" not in fields


# ------------------------------------------------------------------ positive AC4
def test_ac4_sample_letter_is_fictional(root: Path):
    from verify import _docx_text

    sample = root / "out" / "sample_letter.docx"
    sources = {"sample_letter.docx": _docx_text(sample)}
    results = check_ac4(sources)
    _assert_ok(results)


def test_ac4_negative_real_brand(tmp_path: Path):
    results = check_ac4({"fixture": "收件方：腾讯科技有限公司；落款：" + SIGNER})
    _assert_fail(results, "ac4.no_real_entities")


def test_ac4_negative_unmarked_name(tmp_path: Path):
    results = check_ac4({"fixture": "收件方：" + RECIPIENT + "；落款：张三"})
    _assert_fail(results, "ac4.signature_marked")


def test_ac4_negative_foreign_domain(tmp_path: Path):
    text = "收件方：" + RECIPIENT + "；落款：" + SIGNER + "；邮箱 design@acme-studio.cn"
    results = check_ac4({"fixture": text})
    _assert_fail(results, "ac4.sample_domains")


# ------------------------------------------------------------------ print artwork
def test_letterhead_print_pdf(root: Path):
    _assert_ok(check_letterhead_pdf(root / "out" / "letterhead_a4_print.pdf"))


def test_design_sources_are_vector_and_sized(root: Path):
    results = check_design(root / "design")
    _assert_ok(results)
    assert len(results) == len(DESIGN_FILES)


def test_design_negative_wrong_page_size(root: Path, tmp_path: Path):
    target = tmp_path / "design"
    target.mkdir()
    for name in DESIGN_FILES:
        source = root / "design" / name
        text = source.read_text(encoding="utf-8")
        if name == "envelope-dl-front.svg":
            text = text.replace('width="220mm" height="110mm"', 'width="210mm" height="110mm"')
        (target / name).write_text(text, encoding="utf-8")
    _assert_fail(check_design(target), "design.envelope-dl-front.svg")


# ---------------------------------------------------------------------- hygiene
def test_repository_hygiene(root: Path):
    _assert_ok(check_hygiene(root))


def test_hygiene_negative_secret_and_path(tmp_path: Path):
    backslash = chr(92)
    bad = tmp_path / "leak.md"
    bad.write_text("token " + "cp" + "h_live_123 and " + "C:" + backslash + "Us" + "ers" + backslash + "me", encoding="utf-8")
    results = check_hygiene(tmp_path)
    _assert_fail(results, "hygiene.credentials")
    _assert_fail(results, "hygiene.local_paths")


def test_hygiene_negative_unfinished_marker(tmp_path: Path):
    bad = tmp_path / "draft.md"
    bad.write_text("TO" + "DO: finish the print sheet", encoding="utf-8")
    _assert_fail(check_hygiene(tmp_path), "hygiene.stubs")


# ------------------------------------------------------------------------ docx
def test_template_font_fallbacks_are_recorded(root: Path):
    report = docx_report(root / "out" / "letterhead_template.docx")
    fallbacks = report["font_fallbacks"]
    assert fallbacks.get("Microsoft YaHei") == "PingFang SC"
    assert fallbacks.get("SimSun") == "Songti SC"
    assert fallbacks.get("Times New Roman") == "Liberation Serif"
    assert fallbacks.get("Arial") == "Helvetica"


def test_template_brand_styles_exist(root: Path):
    report = docx_report(root / "out" / "letterhead_template.docx")
    styles = report["styles"]
    for name in ("正文", "标题", "小标题", "落款"):
        assert name in styles, name
    assert styles["正文"]["size_pt"] == 12.0
    assert styles["正文"]["eastAsia"] == "SimSun"
    assert styles["标题"]["size_pt"] == 16.0
    assert styles["标题"]["eastAsia"] == "Microsoft YaHei"


def test_negative_unpatched_font_table(tmp_path: Path, root: Path):
    path = _make_docx(tmp_path / "no-fallback.docx", mark_png=root / "out" / "assets" / "mark-600dpi.png")
    assert docx_report(path)["font_fallbacks"] == {}

# ------------------------------------------------- electronic printable letterhead
def test_electronic_pdf_is_printable_a4(root: Path):
    results = check_ac5(root / "out" / "letterhead_electronic.pdf")
    _assert_ok(results)
    rows = _rows(results)
    assert rows["ac5.electronic_pdf_pages"].ok
    assert rows["ac5.electronic_pdf_a4"].ok


def test_ac5_negative_single_page_electronic_pdf(tmp_path: Path):
    broken = tmp_path / "one-page.pdf"
    document = fitz.open()
    document.new_page(width=210 * mm, height=297 * mm)
    document.save(broken)
    document.close()
    _assert_fail(check_ac5(broken), "ac5.electronic_pdf_pages")

