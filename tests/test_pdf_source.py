from pdf2epub.models import PageData, TextBlock
from pdf2epub.pdf_source import (
    is_pdf_page_label,
    join_line_spans,
    remove_running_headers_footers,
)


def test_remove_dynamic_and_repeated_page_chrome():
    pages = []
    for index in range(3):
        pages.append(PageData(
            page_number=index,
            width=612,
            height=792,
            text_blocks=[
                TextBlock(text=f"Page {index + 1}", bbox=(72, 740, 540, 760)),
                TextBlock(text="Running title", bbox=(72, 60, 540, 80)),
                TextBlock(text="Body text", bbox=(72, 300, 540, 320)),
                TextBlock(text="Rendered into HTML by Steve Thomas.", bbox=(72, 650, 540, 670)),
            ],
        ))

    remove_running_headers_footers(pages)

    for page in pages:
        texts = [block.text for block in page.text_blocks]
        assert texts == ["Body text"]


def test_page_labels_are_removed_at_varying_positions():
    pages = [
        PageData(page_number=0, width=612, height=792, text_blocks=[
            TextBlock(text="Page 1", bbox=(72, 640, 540, 660)),
            TextBlock(text="Genuine closing sentence.", bbox=(72, 690, 540, 710)),
        ]),
        PageData(page_number=1, width=612, height=792, text_blocks=[
            TextBlock(text="Page 2", bbox=(72, 745, 540, 765)),
            TextBlock(text="Another genuine conclusion.", bbox=(72, 700, 540, 720)),
        ]),
    ]

    remove_running_headers_footers(pages)

    assert [b.text for b in pages[0].text_blocks] == ["Genuine closing sentence."]
    assert [b.text for b in pages[1].text_blocks] == ["Another genuine conclusion."]


def test_join_line_spans_preserves_natural_word_spacing():
    line = {"spans": [
        {"text": "Normally", "bbox": (72, 100, 118, 112), "size": 12},
        {"text": " flowing", "bbox": (121, 100, 164, 112), "size": 12},
        {"text": "text.", "bbox": (167, 100, 198, 112), "size": 12},
    ]}

    assert join_line_spans(line) == "Normally flowing text."


def test_join_line_spans_does_not_insert_spaces_inside_words():
    line = {"spans": [
        {"text": "re", "bbox": (72, 100, 82, 112), "size": 12},
        {"text": "flow", "bbox": (82.5, 100, 105, 112), "size": 12},
    ]}

    assert join_line_spans(line) == "reflow"


def test_page_label_recognition_is_exact():
    assert is_pdf_page_label("Page 1")
    assert is_pdf_page_label("Page 12 of 400")
    assert is_pdf_page_label("Página 12 de 400 The Varieties of Religious Experience")
    assert not is_pdf_page_label("Page 1 contains the introduction")
