from pathlib import Path

import pymupdf

from pdf2epub.pipeline import convert


def test_convert_creates_epub(tmp_path: Path):
    pdf_path = tmp_path / "input.pdf"
    epub_path = tmp_path / "output.epub"

    pdf = pymupdf.open()
    page = pdf.new_page(width=612, height=792)
    page.insert_text((72, 100), "A searchable EPUB paragraph with enough text for reliable native extraction.")
    pdf.save(pdf_path)
    pdf.close()

    result = convert(pdf_path, epub_path, ocr_mode="off")

    assert epub_path.exists()
    assert result["pages"][0]["mode"] == "direct"
