from pdf2epub.models import TextBlock
from pdf2epub.structure import blocks_to_document, reconstruct_block_paragraphs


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
    assert kinds[0] == "special"
    assert "special" in kinds
    assert document.chapters[0].elements[0].indent


def test_line_wraps_are_merged_but_indented_paragraphs_are_split():
    block = TextBlock(
        text="First wrapped line Second wrapped line.\n    New indented paragraph",
        bbox=(72, 100, 540, 180),
        font_size=11.0,
        lines=["First wrapped line Second wrapped line.", "New indented paragraph"],
        line_x0=[72.0, 108.0],
        line_y0=[100.0, 130.0],
        line_y1=[112.0, 142.0],
    )

    paragraphs = reconstruct_block_paragraphs(block)

    assert paragraphs == [
        "First wrapped line Second wrapped line.",
        "New indented paragraph",
    ]


def test_sentence_end_is_not_treated_as_an_unstable_line_break():
    block = TextBlock(
        text="This is one sentence. This is another sentence.",
        bbox=(72, 100, 540, 124),
        font_size=11.0,
        lines=["This is one sentence.", "This is another sentence."],
        line_x0=[72.0, 72.0],
        line_y0=[100.0, 112.0],
        line_y1=[112.0, 124.0],
    )

    assert reconstruct_block_paragraphs(block) == [
        "This is one sentence. This is another sentence.",
    ]


def test_adjacent_pdf_blocks_form_one_paragraph_when_layout_continues():
    blocks = [
        TextBlock(
            text="The first block continues",
            bbox=(72, 100, 540, 112),
            font_size=11.0,
            page_number=0,
            lines=["The first block continues"],
            line_x0=[72.0],
            line_y0=[100.0],
            line_y1=[112.0],
        ),
        TextBlock(
            text="naturally onto the next block.",
            bbox=(72, 118, 540, 130),
            font_size=11.0,
            page_number=0,
            lines=["naturally onto the next block."],
            line_x0=[72.0],
            line_y0=[118.0],
            line_y1=[130.0],
        ),
    ]

    document = blocks_to_document(blocks, "Test", "en")
    paragraphs = [element.text for element in document.chapters[0].elements if element.kind == "paragraph"]

    assert paragraphs == ["The first block continues naturally onto the next block."]
