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
                level = 2 if element.level == 2 else 1
                paragraphs.append(f"<h{level}>{escape(element.text)}</h{level}>")
            elif element.kind == "page_break":
                page = element.page_number or 1
                paragraphs.append(
                    f'<div class="page-break" epub:type="pagebreak" title="Page {page}" />'
                    f'<footer class="epub-page-footer">Page {page}</footer>'
                )
            elif element.kind == "special":
                css_class = "special-section indented" if element.indent else "special-section"
                paragraphs.append(f'<p class="{css_class}"><em>{escape(element.text)}</em></p>')
            elif element.kind == "paragraph":
                paragraphs.append(f"<p>{escape(element.text)}</p>")
        if not paragraphs:
            paragraphs.append("<p></p>")

        epub_chapter = epub.EpubHtml(
            title=chapter.title,
            file_name=f"chapter_{index}.xhtml",
            lang=document.language,
        )
        epub_chapter.add_link(href="style/page.css", rel="stylesheet", type="text/css")
        epub_chapter.content = "".join(paragraphs)
        book.add_item(epub_chapter)
        chapters.append(epub_chapter)

    book.toc = tuple(chapters)
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    line_height = document.metadata.get("line_height", 1.45)
    style = epub.EpubItem(
        uid="style",
        file_name="style/page.css",
        media_type="text/css",
        content=(
            "body { line-height: " + str(line_height) + "; } "
            "p { margin: 0 0 0.8em; line-height: " + str(line_height) + "; } "
            ".page-break { margin: 2em 0 0; } "
            ".epub-page-footer { border-top: 1px solid #aaa; color: #777; "
            "font-size: 0.8em; margin: 2em 0 1em; text-align: center; } "
            ".special-section.indented { margin-left: 1.5em; } "
            ".special-section { font-style: italic; }"
        ),
    )
    book.add_item(style)
    book.spine = ["nav", *chapters]

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    epub.write_epub(str(output), book)
