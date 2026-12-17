from pdf2epub.models import TextBlock
from pdf2epub.structure import blocks_to_document


def test_large_font_text_creates_chapters_and_headings():
    blocks = [
        TextBlock(text="CHAPTER ONE", bbox=(72, 72, 540, 92), font_size=17.6),
        TextBlock(text="Introduction", bbox=(72, 120, 540, 140), font_size=15.4),
        TextBlock(text="The body text.", bbox=(72, 160, 540, 180), font_size=11.0),
    ]

    document = blocks_to_document(blocks, "Test", "en")

    assert len(document.chapters) == 1
    assert document.chapters[0].title == "CHAPTER ONE"
    assert [element.kind for element in document.chapters[0].elements] == [
        "heading",
        "heading",
        "paragraph",
    ]


def test_page_and_special_section_elements_are_created():
    blocks = [
        TextBlock(
            text="A special quotation",
            bbox=(108, 200, 480, 220),
            font_size=11.0,
            page_number=2,
            is_italic=True,
        ),
        TextBlock(
            text="Main body",
            bbox=(72, 250, 540, 270),
            font_size=11.0,
            page_number=2,
        ),
    ]

    document = blocks_to_document(blocks, "Test", "en")

    kinds = [element.kind for element in document.chapters[0].elements]
    assert kinds[0] == "page_break"
    assert document.chapters[0].elements[0].page_number == 3
    assert "special" in kinds
    assert document.chapters[0].elements[1].indent
