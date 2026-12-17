import re
from collections import Counter
from pathlib import Path

import pymupdf

from .models import ImageRegion, PageData, TextBlock


def join_line_spans(line: dict) -> str:
    """Join PDF spans by actual text and measured character gaps, not by forced spaces."""
    pieces: list[str] = []
    previous_span: dict | None = None

    for span in line.get("spans", []):
        text = str(span.get("text", ""))
        if not text:
            continue

        if pieces and previous_span is not None:
            previous_bbox = previous_span.get("bbox")
            span_bbox = span.get("bbox")
            if previous_bbox and span_bbox:
                gap = float(span_bbox[0]) - float(previous_bbox[2])
                font_size = float(span.get("size") or previous_span.get("size") or 10.0)
                has_boundary_whitespace = pieces[-1].endswith((" ", "\t", "\n")) or text.startswith((" ", "\t", "\n"))
                if gap > max(0.3, font_size * 0.12) and not has_boundary_whitespace:
                    pieces.append(" ")

        pieces.append(text)
        previous_span = span

    return re.sub(r"[ \t]+", " ", "".join(pieces)).strip()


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
        is_italic = False
        is_bold = False
        italic_chars = 0
        bold_chars = 0
        total_chars = 0
        lines: list[str] = []
        line_x0: list[float] = []
        line_y0: list[float] = []
        line_y1: list[float] = []
        for line in block.get("lines", []):
            line_text = join_line_spans(line)
            if line_text.strip():
                parts.append(line_text.strip())
                line_bbox = line.get("bbox", block["bbox"])
                lines.append(line_text.strip())
                line_x0.append(float(line_bbox[0]))
                line_y0.append(float(line_bbox[1]))
                line_y1.append(float(line_bbox[3]))
            for span in line.get("spans", []):
                font_name = font_name or span.get("font")
                font_size = font_size or span.get("size")
                span_flags = span.get("flags", 0)
                span_font = span.get("font", "")
                is_italic = is_italic or bool(span_flags & 2) or "Italic" in span_font
                is_bold = is_bold or bool(span_flags & 16) or "Bold" in span_font
                char_count = len(span.get("text", ""))
                total_chars += char_count
                if bool(span_flags & 2) or "Italic" in span_font:
                    italic_chars += char_count
                if bool(span_flags & 16) or "Bold" in span_font:
                    bold_chars += char_count
        text = "\n".join(parts).strip()
        if text:
            is_italic = italic_chars / total_chars >= 0.5 if total_chars else False
            is_bold = bold_chars / total_chars >= 0.5 if total_chars else False
            bbox = tuple(block["bbox"])
            text_blocks.append(TextBlock(
                text=text,
                bbox=bbox,
                font_name=font_name,
                font_size=font_size,
                page_number=page_index,
                is_italic=is_italic,
                is_bold=is_bold,
                lines=lines,
                line_x0=line_x0,
                line_y0=line_y0,
                line_y1=line_y1,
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


def is_pdf_page_label(text: str) -> bool:
    normalized = re.sub(r"\s+", " ", text).strip().lower()
    exact_label = re.fullmatch(
        r"(?:page|p\.?|pagina|página|seite|s\.?)\s*[-:]?\s*\d+"
        r"(?:\s*(?:of|/|de|von|sur)\s*\d+)?[.]?",
        normalized,
    )
    labeled_header = re.fullmatch(
        r"(?:page|p\.?|pagina|página|seite|s\.?)\s*[-:]?\s*\d+"
        r"\s+(?:of|de|von|sur)\s+\d+\s+.+",
        normalized,
    )
    return bool(exact_label or labeled_header)


def is_pdf_conversion_credit(text: str) -> bool:
    normalized = re.sub(r"\s+", " ", text).strip().lower()
    return bool(re.search(r"(?:rendered|converted|produced|generated)\s+into\s+(?:html|epub)", normalized))


def remove_running_headers_footers(pages: list[PageData]) -> None:
    top: Counter[str] = Counter()
    bottom: Counter[str] = Counter()

    for page in pages:
        for block in page.text_blocks:
            y0, y1 = block.bbox[1], block.bbox[3]
            text = re.sub(r"\s+", " ", block.text).strip()
            normalized = text.lower()
            if y1 < page.height * 0.12:
                top[normalized] += 1
            if y0 > page.height * 0.82:
                bottom[normalized] += 1

    threshold = max(2, int(len(pages) * 0.60))
    repeated_top = {text for text, count in top.items() if count >= threshold}
    repeated_bottom = {
        text for text, count in bottom.items()
        if count >= threshold and len(text) <= 160
    }

    for page in pages:
        kept: list[TextBlock] = []
        for block in page.text_blocks:
            y0, y1 = block.bbox[1], block.bbox[3]
            text = re.sub(r"\s+", " ", block.text).strip()
            normalized = text.lower()

            if is_pdf_page_label(text) or is_pdf_conversion_credit(text):
                continue
            if "ebooks@adelaide" in normalized or "ebooks.adelaide.edu.au" in normalized:
                continue
            if y1 < page.height * 0.12 and normalized in repeated_top:
                continue
            if y0 > page.height * 0.82 and normalized in repeated_bottom:
                continue
            kept.append(block)
        page.text_blocks = kept


def render_page(document: pymupdf.Document, page_index: int, dpi: int = 300) -> bytes:
    page = document.load_page(page_index)
    scale = dpi / 72.0
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
    return pixmap.tobytes("png")
