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
    previous_block: TextBlock | None = None

    def can_merge_adjacent_blocks(current: TextBlock, previous: TextBlock | None) -> bool:
        if previous is None:
            return False
        if current.page_number != previous.page_number:
            return False
        if current.is_italic or previous.is_italic:
            return False
        previous_y1 = previous.line_y1[-1] if previous.line_y1 else previous.bbox[3]
        current_y0 = current.line_y0[0] if current.line_y0 else current.bbox[1]
        previous_x0 = previous.line_x0[0] if previous.line_x0 else previous.bbox[0]
        current_x0 = current.line_x0[0] if current.line_x0 else current.bbox[0]
        size = current.font_size or previous.font_size or body_size
        vertical_gap = current_y0 - previous_y1
        return vertical_gap <= size * 1.7 and abs(current_x0 - previous_x0) <= max(18.0, size * 1.8)

    for block in order_blocks(blocks):
        text = block.text.strip()
        if not text:
            continue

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

        paragraphs = reconstruct_block_paragraphs(block)
        if is_italic:
            indented = block.bbox[0] > 90 or len(text) < 500
            for paragraph in paragraphs:
                if paragraph:
                    chapter.elements.append(Element(kind="special", text=paragraph, indent=indented))
            continue

        if paragraphs:
            if (
                can_merge_adjacent_blocks(block, previous_block)
                and chapter.elements
                and chapter.elements[-1].kind == "paragraph"
            ):
                chapter.elements[-1].text += " " + paragraphs.pop(0)

            for paragraph in paragraphs:
                chapter.elements.append(Element(kind="paragraph", text=paragraph))

        previous_block = block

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

            is_list_line = re.match(r"^(?:[-*•]|\d+[.)]|\([a-z0-9]+\))\s+", line, re.IGNORECASE) is not None
            hard_break = (
                vertical_gap > size * 1.7
                or indentation_change > max(18.0, size * 1.8)
                or is_list_line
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
