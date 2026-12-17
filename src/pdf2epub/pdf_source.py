import re
from collections import Counter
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
            line_text = " ".join(span.get("text", "") for span in line.get("spans", []))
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


def remove_running_header_footer(text_blocks: list[TextBlock], threshold: int = 80) -> list[TextBlock]:
    """Remove running headers and footers from the text blocks based on their position and content similarity."""
    if len(text_blocks) < 2:
        return text_blocks

    # Group text blocks by their vertical position
    position_groups = {}
    for block in text_blocks:
        # Use the top-left y-coordinate of the bounding box for grouping
        key = round(block.bbox[1] / 10)  # Adjust the divisor to change the grouping sensitivity
        if key not in position_groups:
            position_groups[key] = []
        position_groups[key].append(block)

    # Filter out groups that are too short to contain a header or footer
    filtered_groups = [group for group in position_groups.values() if len(group) > threshold]

    # Flatten the filtered groups back into a single list of text blocks
    filtered_text_blocks = [block for group in filtered_groups for block in group]

    # Further refine by removing blocks that are too similar to each other
    unique_text_blocks = []
    seen_text = set()
    for block in filtered_text_blocks:
        # Use a simple hash of the text content for uniqueness checking
        text_hash = hash(block.text)
        if text_hash not in seen_text:
            seen_text.add(text_hash)
            unique_text_blocks.append(block)

    return unique_text_blocks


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
            if y0 > page.height * 0.88:
                bottom[normalized] += 1

    threshold = max(3, len(pages) // 5)
    repeated_top = {text for text, count in top.items() if count >= threshold}
    repeated_bottom = {text for text, count in bottom.items() if count >= threshold}

    for page in pages:
        kept: list[TextBlock] = []
        for block in page.text_blocks:
            y0, y1 = block.bbox[1], block.bbox[3]
            text = re.sub(r"\s+", " ", block.text).strip()
            normalized = text.lower()
            is_dynamic_page_label = bool(re.search(r"p(?:á|a)gina\s+\d+\s+de\s+\d+", normalized))
            is_web_footer = "ebooks@adelaide" in normalized or "ebooks.adelaide.edu.au" in normalized
            in_top = y1 < page.height * 0.12
            in_bottom = y0 > page.height * 0.88
            if (in_top and (normalized in repeated_top or is_dynamic_page_label)):
                continue
            if (in_bottom and (normalized in repeated_bottom or is_web_footer)):
                continue
            kept.append(block)
        page.text_blocks = kept


def render_page(document: pymupdf.Document, page_index: int, dpi: int = 300) -> bytes:
    page = document.load_page(page_index)
    scale = dpi / 72.0
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
    return pixmap.tobytes("png")
