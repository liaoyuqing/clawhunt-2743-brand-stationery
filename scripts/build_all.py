"""Rebuild every deliverable artefact and the acceptance screenshots.

Usage (from the project root):
    python scripts/build_all.py [--skip-export]

LibreOffice is only needed for the DOCX to PDF previews; set SOFFICE_BIN when it
is not on PATH.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from brandkit import ROOT
from docx_export import convert_to_pdf, find_soffice
from make_docx import build_sample_letter, build_template
from make_envelopes_pdf import build_envelopes
from make_letterhead_pdf import build_letterhead
from make_logos import build_logos
from pdf_tools import render_pages

OUT = ROOT / "out"
PREVIEW = OUT / "preview"
RENDERS = ROOT / "docs" / "checks" / "render"


def _step(index: int, total: int, label: str) -> None:
    print(f"[{index}/{total}] {label}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rebuild the MERIDIAN stationery kit")
    parser.add_argument("--skip-export", action="store_true", help="skip the LibreOffice DOCX to PDF export")
    parser.add_argument("--dpi", type=int, default=150, help="screenshot resolution for the page renders")
    args = parser.parse_args(argv)
    total = 6

    _step(1, total, "logo assets (600 dpi PNG for the DOCX headers)")
    pixels = build_logos()
    print("    wordmark " + str(pixels["wordmark"]) + " px, mark " + str(pixels["mark"]) + " px")

    _step(2, total, "A4 letterhead print PDF")
    letterhead = build_letterhead()
    print("    " + letterhead.name)

    _step(3, total, "DL and C4 envelope print PDFs")
    envelopes = build_envelopes()
    for path in envelopes:
        print("    " + path.name)

    _step(4, total, "electronic letterhead template and sample letter DOCX")
    template = build_template()
    sample = build_sample_letter()
    print("    " + template.name + ", " + sample.name)

    _step(5, total, "DOCX to PDF: printable electronic letterhead and previews")
    previews: list[Path] = []
    electronic = OUT / "letterhead_electronic.pdf"
    if args.skip_export:
        print("    SKIP docx-export: --skip-export")
    elif find_soffice() is None:
        print("    SKIP docx-export: LibreOffice not found (set SOFFICE_BIN)")
    else:
        exported = convert_to_pdf(template, OUT)
        exported.replace(electronic)
        print("    " + electronic.name)
        for source in (template, sample):
            preview = convert_to_pdf(source, PREVIEW)
            previews.append(preview)
            print("    preview/" + preview.name)

    _step(6, total, "acceptance screenshots under docs/checks/render")
    render_pages(letterhead, RENDERS, "letterhead-print", dpi=args.dpi)
    for kind, path in zip(("dl", "c4"), envelopes):
        render_pages(path, RENDERS, "envelope-" + kind, dpi=args.dpi)
    for preview in previews:
        prefix = "letterhead-docx" if preview.stem == "letterhead_template" else "sample-letter"
        render_pages(preview, RENDERS, prefix, dpi=args.dpi)
    if electronic.exists():
        render_pages(electronic, RENDERS, "letterhead-electronic", dpi=args.dpi)
    print("    rendered " + str(len(list(RENDERS.glob("*.png")))) + " PNG files")

    return 0


if __name__ == "__main__":
    sys.exit(main())
