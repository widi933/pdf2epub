from pathlib import Path

import pymupdf

from .models import ImageRegion, PageData, TextBlock


def open_pdf(path: str | Path) -> pymupdf.Document:
    pdf_path = Path(path)
    if not pdf_path.exists():
        raise FileNotFoundError(pdf_path)
    document = pymupdf.open(pdf_path)
    if document.needs_pass:
        raise PermissionError("PDF is encrypted; provide the authorized password")
    return document


def extract_page(document: pymupdf.Document, page_index: int) -> PageData:
    page = document.load_page(page_index)
    rect = page.rect
    text_blocks: list[TextBlock] = []

    data = page.get_text("dict")
    for block in data.get("blocks", []):
        if block.get("type") != 0:
            continue
        parts: list[str] = []
        font_name = None
        font_size = None
        for line in block.get("lines", []):
            line_text = " ".join(span.get("text", "") for span in line.get("spans", []))
            if line_text.strip():
                parts.append(line_text.strip())
            for span in line.get("spans", []):
                font_name = font_name or span.get("font")
                font_size = font_size or span.get("size")
        text = "\n".join(parts).strip()
        if text:
            bbox = tuple(block["bbox"])
            text_blocks.append(TextBlock(
                text=text,
                bbox=bbox,
                font_name=font_name,
                font_size=font_size,
                page_number=page_index,
            ))

    image_regions: list[ImageRegion] = []
    for image in page.get_images(full=True):
        xref = image[0]
        for rect in page.get_image_rects(xref):
            image_regions.append(ImageRegion(bbox=(rect.x0, rect.y0, rect.x1, rect.y1)))

    return PageData(
        page_number=page_index,
        width=rect.width,
        height=rect.height,
        text_blocks=text_blocks,
        image_regions=image_regions,
        structure_hints={"rotation": page.rotation},
    )


def render_page(document: pymupdf.Document, page_index: int, dpi: int = 300) -> bytes:
    page = document.load_page(page_index)
    scale = dpi / 72.0
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
    return pixmap.tobytes("png")
