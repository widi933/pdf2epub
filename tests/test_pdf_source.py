from pdf2epub.models import PageData, TextBlock
from pdf2epub.pdf_source import remove_running_headers_footers


def test_remove_dynamic_and_repeated_page_chrome():
    pages = []
    for index in range(3):
        pages.append(PageData(
            page_number=index,
            width=612,
            height=792,
            text_blocks=[
                TextBlock(text=f"Página {index + 1} de 3 Complete Book", bbox=(72, 20, 540, 40)),
                TextBlock(text="Running title", bbox=(72, 60, 540, 80)),
                TextBlock(text="Body text", bbox=(72, 300, 540, 320)),
                TextBlock(text="https://ebooks.adelaide.edu.au/example", bbox=(72, 760, 540, 780)),
            ],
        ))

    remove_running_headers_footers(pages)

    for page in pages:
        texts = [block.text for block in page.text_blocks]
        assert texts == ["Body text"]
