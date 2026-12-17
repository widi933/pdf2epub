from ebooklib import epub

from pdf2epub.epub_writer import write_epub
from pdf2epub.models import Chapter, Document, Element


def test_epub_writer_does_not_generate_pdf_page_footers(tmp_path):
    document = Document(
        title="Test",
        language="en",
        chapters=[Chapter(
            title="Chapter",
            elements=[
                Element(kind="paragraph", text="Body"),
                Element(kind="page_break", page_number=1),
            ],
        )],
        metadata={"line_height": 1.6},
    )
    output = tmp_path / "test.epub"

    write_epub(document, output)

    book = epub.read_epub(str(output))
    chapter = next(item for item in book.get_items() if item.get_name() == "chapter_1.xhtml")
    content = chapter.get_content().decode("utf-8")
    assert "<p>Body</p>" in content
    assert "epub:type=\"pagebreak\"" not in content
    assert "epub-page-footer" not in content
