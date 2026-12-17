import re
from statistics import median

from .layout import order_blocks
from .models import Chapter, Document, Element, TextBlock


def blocks_to_document(blocks: list[TextBlock], title: str, language: str) -> Document:
    document = Document(title=title, language=language)
    chapter = Chapter(title=title)
    font_sizes = [round(b.font_size, 1) for b in blocks if b.font_size and b.font_size > 0]
    font_sizes.sort()
    lower_half = font_sizes[: max(1, len(font_sizes) // 2)]
    body_size = median(lower_half) if lower_half else 11.0

    last_page: int | None = None
    for block in order_blocks(blocks):
        text = block.text.strip()
        if not text:
            continue

        page_number = block.page_number
        if page_number is not None and page_number != last_page:
            if last_page is not None:
                chapter.elements.append(Element(kind="page_break", page_number=last_page + 1))
            last_page = page_number

        size = block.font_size or body_size
        is_bold = block.is_bold or "Bold" in (block.font_name or "")
        is_italic = block.is_italic or "Italic" in (block.font_name or "")

        h1_threshold = max(16.0, body_size + 3.0)
        h2_threshold = max(12.0, body_size + 0.8)
        chapter_pattern = bool(re.search(
            r"^(chapter|lecture|lectures|preface|appendix|postscript|table of contents|part|section)\b",
            text,
            flags=re.IGNORECASE,
        ))
        is_h1 = size >= h1_threshold or (
            is_bold and size >= h2_threshold and chapter_pattern
        )
        is_h2 = size >= h2_threshold and size < h1_threshold and not is_h1

        if is_h1:
            heading = text.replace("\n", " ").strip()
            if chapter.elements:
                document.chapters.append(chapter)
            chapter = Chapter(title=heading)
            chapter.elements.append(Element(kind="heading", text=heading, level=1))
            continue
        if is_h2:
            heading = text.replace("\n", " ").strip()
            chapter.elements.append(Element(kind="heading", text=heading, level=2))
            continue

        if is_italic:
            indented = block.bbox[0] > 90 or len(text) < 500
            for paragraph in reconstruct_block_paragraphs(block):
                if paragraph:
                    chapter.elements.append(Element(
                        kind="special",
                        text=paragraph,
                        indent=indented,
                    ))
            continue

        for paragraph in reconstruct_block_paragraphs(block):
            if paragraph:
                chapter.elements.append(Element(kind="paragraph", text=paragraph))

    if last_page is not None:
        chapter.elements.append(Element(kind="page_break", page_number=last_page + 1))

    if chapter.elements:
        document.chapters.append(chapter)
    if not document.chapters:
        document.chapters.append(Chapter(title=title))
    return document


def reconstruct_block_paragraphs(block: TextBlock) -> list[str]:
    lines = block.lines or [line.strip() for line in block.text.splitlines() if line.strip()]
    lines = [line.strip() for line in lines if line.strip()]
    if not lines:
        return []

    paragraphs: list[str] = []
    current = ""

    for index, line in enumerate(lines):
        x0 = block.line_x0[index] if index < len(block.line_x0) else block.bbox[0]
        y0 = block.line_y0[index] if index < len(block.line_y0) else block.bbox[1]

        if current:
            prev_y1 = block.line_y1[index - 1] if index - 1 < len(block.line_y1) else y0
            prev_x0 = block.line_x0[index - 1] if index - 1 < len(block.line_x0) else block.bbox[0]
            size = block.font_size or 11.0
            vertical_gap = y0 - prev_y1
            indentation_change = abs(x0 - prev_x0)

            hard_break = (
                vertical_gap > size * 1.25
                or indentation_change > max(12.0, size * 1.5)
                or re.match(r"^(?:[-*•]|\d+[.)]|\([a-z0-9]+\))\s+", line, re.IGNORECASE) is not None
                or (current.endswith((".", "!", "?", ":")) and re.match(r"^[A-ZÀ-ÖØ-Þ]", line) is not None)
            )
            if hard_break:
                paragraphs.append(current.strip())
                current = ""

        if current and current.endswith("-"):
            prefix = current[:-1]
            if line[:1].islower():
                current = prefix + line
                continue

        if current:
            current += " "
        current += line

    if current:
        paragraphs.append(current.strip())

    return [paragraph for paragraph in paragraphs if paragraph]


def reconstruct_paragraphs(text: str) -> list[str]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return []

    paragraphs: list[str] = []
    current = ""
    for line in lines:
        if current and current.endswith("-"):
            prefix = current[:-1]
            if line[:1].islower():
                current = prefix + line
                continue
        if current:
            current += " "
        current += line

    if current:
        paragraphs.append(current)
    return paragraphs
