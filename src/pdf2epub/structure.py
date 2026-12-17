from .layout import order_blocks
from .models import Chapter, Document, Element, TextBlock


def blocks_to_document(blocks: list[TextBlock], title: str, language: str) -> Document:
    document = Document(title=title, language=language)
    chapter = Chapter(title=title)

    for block in order_blocks(blocks):
        text = block.text.strip()
        if not text:
            continue

        is_chapter = block.font_size is not None and block.font_size >= 17.0
        is_heading = block.font_size is not None and block.font_size >= 14.0
        if is_chapter:
            heading = text.replace("\n", " ").strip()
            if chapter.elements:
                document.chapters.append(chapter)
            chapter = Chapter(title=heading)
            chapter.elements.append(Element(kind="heading", text=heading))
            continue
        if is_heading:
            heading = text.replace("\n", " ").strip()
            chapter.elements.append(Element(kind="heading", text=heading))
            continue

        for paragraph in reconstruct_paragraphs(text):
            if paragraph:
                chapter.elements.append(Element(kind="paragraph", text=paragraph))

    if chapter.elements:
        document.chapters.append(chapter)
    if not document.chapters:
        document.chapters.append(Chapter(title=title))
    return document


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
