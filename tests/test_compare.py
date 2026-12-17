from ebooklib import epub

from pdf2epub.compare import compare_documents


def test_compare_documents_reports_word_coverage(tmp_path):
    pdf_path = tmp_path / "input.pdf"
    epub_path = tmp_path / "input.epub"

    import pymupdf
    pdf = pymupdf.open()
    page = pdf.new_page()
    page.insert_text((72, 100), "A complete searchable document with important features.")
    pdf.save(pdf_path)
    pdf.close()

    book = epub.EpubBook()
    book.set_identifier("test")
    book.set_title("Test")
    book.set_language("en")
    chapter = epub.EpubHtml(title="Chapter", file_name="chapter.xhtml", lang="en")
    chapter.content = "<p>A complete searchable document with important features.</p>"
    book.add_item(chapter)
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    book.toc = (chapter,)
    book.spine = ["nav", chapter]
    epub.write_epub(str(epub_path), book)

    result = compare_documents(pdf_path, epub_path)

    assert result["pdf_word_coverage"] == 1.0
    assert result["matched_pdf_words"] == result["pdf_words"]
