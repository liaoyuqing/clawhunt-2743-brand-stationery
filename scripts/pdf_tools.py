"""PDF helpers shared by the builders, the checks and the test-suite."""
from __future__ import annotations

from pathlib import Path

import fitz
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject

PT_PER_MM = 72.0 / 25.4
MM_PER_PT = 25.4 / 72.0


def set_print_boxes(pdf_path: Path, trim_rect_mm: tuple[float, float, float, float]) -> None:
    """Give every page a TrimBox (and BleedBox equal to the MediaBox).

    trim_rect_mm is (x0, y0, x1, y1) measured in millimetres from the
    bottom-left corner of the MediaBox.
    """
    reader = PdfReader(str(pdf_path))
    writer = PdfWriter()
    trim = RectangleObject([value * PT_PER_MM for value in trim_rect_mm])
    for page in reader.pages:
        page.trimbox = trim
        page.bleedbox = page.mediabox
        writer.add_page(page)
    writer.add_metadata(reader.metadata or {})
    tmp_path = pdf_path.with_suffix(".boxes.pdf")
    with tmp_path.open("wb") as handle:
        writer.write(handle)
    tmp_path.replace(pdf_path)


def page_sizes_mm(pdf_path: Path) -> list[tuple[float, float]]:
    sizes = []
    with fitz.open(pdf_path) as document:
        for page in document:
            rect = page.rect
            sizes.append((rect.width * MM_PER_PT, rect.height * MM_PER_PT))
    return sizes


def page_trim_sizes_mm(pdf_path: Path) -> list[tuple[float, float]]:
    sizes = []
    reader = PdfReader(str(pdf_path))
    for page in reader.pages:
        box = page.trimbox
        sizes.append(((box.right - box.left) * MM_PER_PT, (box.top - box.bottom) * MM_PER_PT))
    return sizes


def page_texts(pdf_path: Path) -> list[str]:
    with fitz.open(pdf_path) as document:
        return [page.get_text("text") for page in document]


def page_image_rects(pdf_path: Path) -> list[list[tuple[float, float, float, float]]]:
    """Bounding boxes (mm) of every raster image on every page."""
    result: list[list[tuple[float, float, float, float]]] = []
    with fitz.open(pdf_path) as document:
        for page in document:
            boxes = []
            for image in page.get_images(full=True):
                for rect in page.get_image_rects(image[0]):
                    boxes.append(
                        (
                            rect.x0 * MM_PER_PT,
                            rect.y0 * MM_PER_PT,
                            rect.x1 * MM_PER_PT,
                            rect.y1 * MM_PER_PT,
                        )
                    )
            result.append(boxes)
    return result


def count_vector_drawings(pdf_path: Path) -> list[int]:
    counts = []
    with fitz.open(pdf_path) as document:
        for page in document:
            counts.append(len(page.get_drawings()))
    return counts


def render_pages(
    pdf_path: Path,
    out_dir: Path,
    prefix: str,
    dpi: int = 150,
    pages: list[int] | None = None,
) -> list[Path]:
    """Rasterise pages to PNG for the acceptance screenshots; returns the written files."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    with fitz.open(pdf_path) as document:
        indexes = pages if pages is not None else list(range(document.page_count))
        for index in indexes:
            page = document[index]
            pixmap = page.get_pixmap(dpi=dpi)
            target = out_dir / f"{prefix}-p{index + 1}.png"
            pixmap.save(str(target))
            written.append(target)
    return written
