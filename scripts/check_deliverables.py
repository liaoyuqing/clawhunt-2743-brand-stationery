"""Write the acceptance evidence logs under docs/checks and return an exit code.

The logs are committed with the repository so a reviewer can read the measured
values without rebuilding the kit. Run after scripts/build_all.py:

    python scripts/check_deliverables.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import fitz

from verify import (
    BLEED_MM,
    _page_sizes_mm,
    _page_trim_mm,
    docx_report,
    run_all,
)

ROOT = Path(__file__).resolve().parents[1]
CHECKS = ROOT / "docs" / "checks"
OUT = ROOT / "out"

PREFIX_TO_LOG = {
    "hygiene": "hygiene.log",
    "letterhead": "print-letterhead.log",
    "ac1": "ac1-docx-headers.log",
    "ac2": "ac2-envelope-bleed.log",
    "ac3": "ac3-sample-pagination.log",
    "ac4": "ac4-fiction.log",
    "ac5": "ac5-electronic-pdf.log",
    "design": "design-sources.log",
}


def _write(name: str, lines: list[str]) -> Path:
    CHECKS.mkdir(parents=True, exist_ok=True)
    target = CHECKS / name
    target.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return target


def _sizes_log() -> list[str]:
    lines = ["# Page geometry", ""]
    for name, label in (
        ("letterhead_a4_print.pdf", "A4 letterhead, print ready"),
        ("letterhead_electronic.pdf", "A4 letterhead, template exported to printable PDF"),
        ("envelope_dl_print.pdf", "DL envelope, print ready"),
        ("envelope_c4_print.pdf", "C4 envelope, print ready"),
    ):
        path = OUT / name
        sizes = _page_sizes_mm(path)
        trims = _page_trim_mm(path)
        lines.append(name + "  (" + label + ")")
        lines.append("  pages=" + str(len(sizes)))
        for index, ((width, height), box) in enumerate(zip(sizes, trims), start=1):
            lines.append(
                "  p%d media=%.2f x %.2f mm  TrimBox=(%.2f, %.2f, %.2f, %.2f) mm  trim=%.2f x %.2f mm"
                % (index, width, height, box[0], box[1], box[2], box[3], box[2] - box[0], box[3] - box[1])
            )
        lines.append("")
    docx_path = OUT / "letterhead_template.docx"
    if docx_path.exists():
        report = docx_report(docx_path)
        lines.append("letterhead_template.docx")
        lines.append(
            "  page=%.2f x %.2f mm  margins(twips)=%s"
            % (report["page_mm"][0], report["page_mm"][1], report["margins_twips"])
        )
        lines.append(
            "  bleed reference: envelope pages carry %.1f mm on every side (media - trim)"
            % BLEED_MM
        )
    return lines


def _structure_log() -> list[str]:
    lines = ["# DOCX structure", ""]
    for name in ("letterhead_template.docx", "sample_letter.docx"):
        path = OUT / name
        if not path.exists():
            lines.append(name + "  missing")
            continue
        report = docx_report(path)
        lines.append(name)
        lines.append("  titlePg=" + str(report["titlePg"]) + "  sections=" + str(report["sections"]))
        lines.append("  page=%.2f x %.2f mm  margins(twips)=%s" % (report["page_mm"][0], report["page_mm"][1], report["margins_twips"]))
        for kind, story in sorted(report["headers"].items()):
            lines.append("  header[" + kind + "] " + story.part)
            lines.append("    text=" + repr(story.text[:60]) + "  fields=" + repr(story.fields))
            for image in story.images:
                lines.append(
                    "    image=%s %.2f x %.2f mm, %d x %d px, %.1f dpi"
                    % (image.part, image.width_mm, image.height_mm, image.pixels[0], image.pixels[1], image.dpi)
                )
        for kind, story in sorted(report["footers"].items()):
            lines.append("  footer[" + kind + "] " + story.part + "  text=" + repr(story.text[:70]))
        lines.append("  font fallbacks=" + repr(sorted(report["font_fallbacks"].items())))
        wanted = [name for name in ("正文", "标题", "小标题", "落款") if name in report["styles"]]
        lines.append("  brand styles=" + repr(wanted))
        for style in wanted:
            lines.append("    " + style + " " + repr(report["styles"][style]))
        lines.append("")
    return lines


def _renders_log() -> list[str]:
    lines = ["# Rendered screenshots", ""]
    folder = CHECKS / "render"
    from PIL import Image

    for path in sorted(folder.glob("*.png")):
        with Image.open(path) as image:
            lines.append("%s  %d x %d px  %d bytes" % (path.name, image.width, image.height, path.stat().st_size))
    return lines


def main() -> int:
    results = run_all(ROOT)
    grouped: dict[str, list[str]] = {name: [] for name in PREFIX_TO_LOG.values()}
    summary = ["# Acceptance summary", ""]
    for result in results:
        summary.append(result.line())
        prefix = result.name.split(".", 1)[0]
        log = PREFIX_TO_LOG.get(prefix)
        if log:
            grouped[log].append(result.line())
    failed = [result for result in results if not result.ok]
    summary.append("")
    summary.append("checks=%d passed=%d failed=%d" % (len(results), len(results) - len(failed), len(failed)))

    written = [_write("summary.log", summary)]
    for log, rows in grouped.items():
        if rows:
            header = ["# " + log.replace(".log", "").replace("-", " "), ""]
            written.append(_write(log, header + rows))
    written.append(_write("sizes.log", _sizes_log()))
    written.append(_write("docx-structure.log", _structure_log()))
    written.append(_write("renders.log", _renders_log()))

    for path in written:
        print("wrote " + str(path.relative_to(ROOT)))
    print("")
    for result in failed:
        print(result.line())
    print("checks=%d passed=%d failed=%d" % (len(results), len(results) - len(failed), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
