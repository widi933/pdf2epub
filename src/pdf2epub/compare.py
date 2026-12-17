import re
import unicodedata
from collections import Counter
from html import unescape
from pathlib import Path

import pymupdf
from ebooklib import epub


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = unescape(text)
    text = re.sub(r"[^\w]+", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def extract_epub_text(path: str | Path) -> str:
    book = epub.read_epub(str(path))
    parts: list[str] = []
    for item in book.get_items():
        if item.get_type() == 9:  # ebooklib.epub.ITEM_DOCUMENT
            content = item.get_content().decode("utf-8", "replace")
            content = re.sub(r"<[^>]+>", " ", content)
            parts.append(unescape(content))
    return " ".join(parts)


def extract_pdf_text(path: str | Path) -> str:
    pdf = pymupdf.open(str(path))
    try:
        return " ".join(page.get_text("text") for page in pdf)
    finally:
        pdf.close()


def compare_documents(pdf_path: str | Path, epub_path: str | Path) -> dict:
    pdf_text = normalize_text(extract_pdf_text(pdf_path))
    epub_text = normalize_text(extract_epub_text(epub_path))

    pdf_words = pdf_text.split()
    epub_words = epub_text.split()
    epub_counts = Counter(epub_words)

    matched = 0
    for word in pdf_words:
        if epub_counts[word]:
            matched += 1
            epub_counts[word] -= 1

    epub_extra_words = sum(epub_counts.values())
    coverage = matched / len(pdf_words) if pdf_words else 1.0

    return {
        "pdf_words": len(pdf_words),
        "epub_words": len(epub_words),
        "matched_pdf_words": matched,
        "pdf_word_coverage": round(coverage, 6),
        "epub_extra_words": epub_extra_words,
    }
