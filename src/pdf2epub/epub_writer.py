from html import escape
from pathlib import Path

from ebooklib import epub

from .models import Document


def write_epub(document: Document, output_path: str | Path) -> None:
    book = epub.EpubBook()
    book.set_identifier("urn:pdf2epub:" + document.title)
    book.set_title(document.title)
    book.set_language(document.language)
    for author in document.metadata.get("authors", []):
        book.add_author(author)

    chapters = []
    for index, chapter in enumerate(document.chapters, start=1):
        paragraphs = []
        for element in chapter.elements:
            if element.kind == "heading":
                paragraphs.append(f"<h1>{escape(element.text)}</h1>")
            elif element.kind == "paragraph":
                paragraphs.append(f"<p>{escape(element.text)}</p>")
        if not paragraphs:
            paragraphs.append("<p></p>")

        epub_chapter = epub.EpubHtml(
            title=chapter.title,
            file_name=f"chapter_{index}.xhtml",
            lang=document.language,
        )
        epub_chapter.content = "".join(paragraphs)
        book.add_item(epub_chapter)
        chapters.append(epub_chapter)

    book.toc = tuple(chapters)
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    book.spine = ["nav", *chapters]

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    epub.write_epub(str(output), book)
