# pdf2epub

A Python PDF-to-EPUB converter that starts with native PyMuPDF text extraction and uses Tesseract OCR only when page classification identifies text as missing or unreliable.

## Features

### PDF extraction

- Opens and reads PDF pages with PyMuPDF.
- Extracts text blocks together with page numbers, line geometry, coordinates, font names, font sizes, and bold/italic flags.
- Preserves page-based reading order before combining content into the EPUB.
- Includes basic support for single-column and simple two-column layouts.
- Merges soft line wraps and hyphenated line breaks while detecting real paragraph boundaries.
- Uses indentation, vertical gaps, lists, sentence boundaries, and line geometry to improve paragraph reconstruction across different PDFs.
- Extracts embedded PDF metadata, including title and author where available.

### Page analysis and OCR

- Classifies pages as direct, OCR, mixed, review, or skip.
- Detects missing, sparse, blank, or faulty text and substantial image coverage.
- Supports native extraction, OCR-off, OCR-auto, and OCR-on workflows.
- Uses Tesseract OCR at configurable DPI and supports comma-separated language codes.
- Converts OCR pixel coordinates back to PDF page coordinates.
- Can retain native text while processing unclear mixed content.

### EPUB output

- Writes reflowable EPUB 2/3-compatible content through EbookLib.
- Creates document chapters and a table of contents.
- Includes EPUB navigation and NCX navigation files.
- Preserves the PDF title and author metadata.
- Adds a chapter-level stylesheet for consistent formatting.
- Supports `<h1>` and `<h2>` heading levels.
- Renders italic or emphasized text blocks as indented special sections where the layout suggests emphasis or quotation formatting.
- Deletes PDF running headers and footers instead of repeating them in the EPUB.
- Does not emit PDF page boundaries or PDF-derived page labels as EPUB pagination; EPUB screen pagination remains reader-dependent.
- Exposes configurable paragraph line height through `--line-height`.

### Headers, footers, headings, and special sections

- Detects and removes repeated running headers and footers across multiple pages.
- Removes dynamic page labels and web-footer text regardless of their exact PDF position.
- Estimates the body font size from document-wide text rather than relying on one fixed size.
- Recognizes primary headings with large or emphasized chapter-style text.
- Recognizes secondary headings from the document font hierarchy and chapter patterns such as “Chapter”, “Lecture”, “Preface”, “Appendix”, and “Section”.
- Uses bold and italic font flags from the PDF where available.
- Uses the proportion of italic/bold text in a block, rather than treating a block as fully italic merely because one span has an italic font.
- Keeps the reconstruction generic by using line gaps, indentation, list markers, and adjacent-block layout instead of PDF-specific chapter text.

### Diagnostics and comparison

- Prints per-page processing decisions with `--diagnose`.
- Writes a JSON report containing title, language, input/output paths, and every page's selected mode and reason.
- Compares a generated result against a reference EPUB using normalized text.
- Reports PDF and EPUB word counts, matched PDF words, PDF word coverage, and extra EPUB words.
- Repeated EPUB duplicates are handled with multiset word matching rather than a simple set comparison.

## Usage

```bash
pdf2epub input.pdf output.epub
pdf2epub input.pdf output.epub --ocr off
pdf2epub input.pdf output.epub --ocr auto --languages eng,deu
pdf2epub input.pdf output.epub --report report.json
pdf2epub input.pdf output.epub --compare reference.epub --report report.json
pdf2epub input.pdf output.epub --line-height 1.6
pdf2epub input.pdf output.epub --diagnose
```

### Options

- `--title TEXT`: override the EPUB title.
- `--language TAG`: set the EPUB language tag, for example `en`, `de`, or `fr`.
- `--ocr auto|off|on`: control OCR handling.
- `--languages eng,deu`: select Tesseract languages.
- `--report FILE.json`: write page and comparison diagnostics as JSON.
- `--compare FILE.epub`: compare normalized PDF text against a reference EPUB.
- `--diagnose`: print page decisions without generating an EPUB.
- `--line-height 1.45`: adjust EPUB paragraph and special-section line spacing (valid range: 0.8–3.0).

Diagnostic mode does not write an EPUB.

## Using the local command

Create and configure the development environment:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

When working in the project directory, the installed console script can be used directly:

```bash
.venv/bin/pdf2epub input.pdf output.epub
.venv/bin/pdf2epub document.pdf document.epub --report report.json
```

Alternatively, activate the environment in Fish:

```fish
source .venv/bin/activate.fish
pdf2epub document.pdf document.epub
```

Tesseract is optional. Install it only when OCR is required:

```bash
sudo apt install tesseract-ocr tesseract-ocr-eng
```

Additional language data can be selected with `--languages eng,deu`.

## Project status

Implemented:

- native text extraction;
- basic reading-order reconstruction;
- paragraph and heading reconstruction;
- repeated PDF header/footer removal;
- sequential EPUB-owned page footers;
- configurable EPUB line height;
- geometry-aware paragraph reconstruction;
- italic/special-section formatting;
- PDF metadata and author preservation;
- page classification and full-page OCR;
- JSON page reports;
- PDF versus EPUB text comparison;
- reflowable EPUB navigation and table of contents;
- pytest and Ruff validation.

## Possible extensions

- More accurate header/footer detection using exact repeated-line geometry and layout clustering.
- Support for lists, tables, footnotes, side notes, captions, and pull quotes.
- Table-to-HTML reconstruction with image fallback for complex tables.
- Region-based OCR for mixed pages instead of OCRing the complete page.
- Better two-column and multi-column reading-order algorithms.
- Separate `<h2>`–`<h6>` hierarchy detection instead of only primary and secondary headings.
- Paragraph-level preservation of mixed bold, italic, underline, and inline font styles.
- Preserve links, anchors, citations, and endnotes.
- Extract embedded images and associate them with surrounding text.
- Export a detailed content diff showing inserted, deleted, and changed passages.
- Add sequence matching such as LCS or SequenceMatcher for reading-order and passage diagnostics.
- Add EPUB validation with EPUBCheck and stronger EPUB-to-PDF visual comparison.
- Add forced page/header/footer rules and a configuration file for difficult publications.
- Add a GUI or web interface for previewing classification, page references, headings, and OCR regions.
- Add batch conversion and parallel page processing for complete books.
