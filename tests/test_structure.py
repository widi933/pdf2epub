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
