from .layout import order_blocks
from .models import Chapter, Document, Element, TextBlock


def blocks_to_document(blocks: list[TextBlock], title: str, language: str) -> Document:
    chapter = Chapter(title=title)
    for block in order_blocks(blocks):
        for paragraph in reconstruct_paragraphs(block.text):
            if paragraph:
                chapter.elements.append(Element(kind="paragraph", text=paragraph))
    return Document(title=title, language=language, chapters=[chapter])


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
