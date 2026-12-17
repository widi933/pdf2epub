# Implementation Plan: PDF → EPUB with Python

**Goal:** Convert a PDF into a reflowable EPUB. Extract usable text directly and run OCR only on pages or regions whose text cannot be extracted reliably. The PDF does not have to follow one particular structure: the converter decides **per page and, when necessary, per region**, rather than once for the entire document.

## 1. Identify and Handle PDF Content Types

| What the PDF contains | How to recognize it | How to handle it |
|---|---|---|
| **Extractable text, simple layout** | Text blocks are readable and their positions are plausible; typically one column. | Extract text with PyMuPDF. Join lines into paragraphs while preserving real paragraph breaks. No OCR. |
| **Tagged text** | A structure tree contains roles such as headings, paragraphs, and lists. | Use the tags for structure and reading order when they reliably map to page content. Otherwise, treat the text as untagged. Add structure-tree support separately; `get_text()` alone does not provide it. |
| **Extractable text, complex layout** | Multiple columns, text boxes, tables, captions, footnotes, or margin notes. | Extract text with its coordinates, separate regions, and determine reading order. If a table cannot be reconstructed reliably, preserve it as an image crop with a caption and flag it in the report. |
| **Scan without a text layer** | There are no usable text blocks, but the page image contains visible text. | Render the page and run OCR. Keep positions and confidence scores for later layout analysis rather than relying on OCR output order alone. |
| **Scan with an existing OCR text layer** | A full-page image is accompanied by a text layer, often invisible. | Reuse the layer if it is usable. Rerun OCR only for clear quality problems or gaps. Do not also include the full-page scan in the EPUB if it merely duplicates the same text. |
| **Mixed page** | Digital text and an image region containing additional text, such as an embedded scan of a letter. | Keep the digital text. Run OCR only on regions with missing text. Check overlaps using both coordinates **and** text to avoid duplicates. |
| **Text objects with faulty character mappings** | Extraction produces replacement characters, implausible strings, or broken ligatures even though the page looks readable. | Try a second text extractor first. If the result is still unusable, render the affected region and run OCR. |
| **Letters drawn as vector paths** | Text is visible but there are no extractable text objects, and there may be no embedded image. | Render the affected region or page and run OCR. Treat vector artwork that does not contain body text as graphics. |
| **Illustrations, diagrams, photos, or blank pages** | There is little or no text, or only labels. An image alone does not mean the page is a scan. | Preserve relevant graphics. Do not treat photos as body text. Skip blank pages in reflowable output. |
| **Password-protected or damaged file** | The file cannot be opened, or particular pages cannot be read. | If encrypted, request an authorized password. If pages are damaged, report which pages could not be read. Mark partial output clearly; never omit pages silently. |

**Detection rule:** Finding a few characters does not prove that a page has a usable text layer. A scanned page may have only a digital page number, while a sparse title page may be perfectly valid. Combine signals such as text quality, block positions and distribution, image coverage, and what is visible on ambiguous pages. Make thresholds configurable and record the reason for each decision.

## 2. Modules and Interfaces

```text
project/
├── pyproject.toml
├── README.md
├── src/pdf2epub/
│   ├── cli.py               # Arguments, input/output paths, and mode selection
│   ├── config.py            # Languages, OCR mode, and thresholds
│   ├── models.py            # Shared data models independent of third-party libraries
│   ├── pdf_source.py        # Open PDFs, extract text/images, and render regions
│   ├── classify.py          # Choose direct extraction, OCR, mixed, skip, or review
│   ├── ocr.py               # Replaceable OCR adapter, e.g. for Tesseract
│   ├── layout.py            # Merge regions and determine reading order
│   ├── structure.py         # Turn blocks into paragraphs, chapters, lists, and figures
│   ├── epub_writer.py       # Write XHTML, metadata, assets, and navigation
│   ├── pipeline.py          # Coordinate the processing steps
│   └── report.py            # Record decisions, warnings, and errors
└── tests/
    ├── fixtures/            # Small PDFs with known expected results
    ├── test_classify.py
    ├── test_layout.py
    └── test_pipeline.py
```

**Data flow:** PDF → `PageData` → `PagePlan` → ordered blocks → `Document` → EPUB + report.

- **`PageData`:** Page number, page dimensions, text blocks, image regions, and optional structure hints. Each block has text, a bounding box, a source (`native` or `ocr`), and optionally font properties or OCR confidence.
- **`PagePlan`:** Processing mode, optional OCR regions, and a human-readable reason. Flag ambiguous pages for review rather than assigning them an unjustifiably confident classification.
- **`Document`:** Chapters containing typed elements such as paragraphs, headings, lists, and figures, plus metadata. The EPUB writer does not need to know about PDF pages or OCR. The same model can later support HTML export.
- **Coordinate convention:** Use one page coordinate system throughout, for example points measured from the top-left corner of the displayed page. Convert OCR bounding boxes from pixels back into page coordinates, accounting for crop offsets and rotation. Test the transformation with a rotated page.

## 3. Step-by-Step Implementation Checklist

### 1. Set Up the Project and Test Material

- [ ] Prepare small PDFs you are entitled to use: single-column digital text, an image-only scan, a scan with an OCR layer, a mixed page, and a two-column page. Later, add cases with faulty character mappings, text drawn as vectors, and rotated pages.
- [ ] Record expected text snippets and their reading order. Specify which pages or regions should trigger OCR.
- [ ] Use PyMuPDF as the PDF adapter and start with EbookLib as the EPUB writer. Document Tesseract as an optional system dependency, along with language data such as `deu` and `eng`.

### 2. Build a First End-to-End Converter

- [ ] Extract text blocks with their coordinates using PyMuPDF, for example with `page.get_text("dict")`. Support only readable, single-column text in the first pass.
- [ ] Convert text blocks into simple paragraphs, escape HTML special characters, and write an EPUB with a title, language, one chapter, and navigation. Use PDF metadata when it is plausible; otherwise, use sensible defaults or CLI options.
- [ ] **Done when:** The EPUB opens, its text is searchable and reflows when the font size changes, and OCR has not been invoked.

### 3. Add Page Classification and Diagnostics

- [ ] Inspect text quality, block distribution, and image regions. Start with a few categories: usable text, no usable text, mixed, blank, and unclear.
- [ ] Add a diagnostic mode that prints a classification and reason for each page without writing an EPUB. Allow manual overrides: for example, auto OCR, OCR off, or forced OCR on selected pages.
- [ ] **Done when:** A document with a digital page, a scan, and a blank page produces three distinct, explainable decisions. A single digital page number does not prevent OCR on the scan.

### 4. Add Full-Page and Region-Based OCR

- [ ] Implement full-page OCR first. Start by rendering at around 300 dpi, configure the recognition language or languages, and extract text **with** word or line positions and confidence scores. Correct rotation or skew as needed.
- [ ] Add region-based OCR: process only regions that lack usable text and map the results back to page coordinates. Prefer usable native text when regions overlap.
- [ ] Report missing OCR software, missing language data, and unreadable passages explicitly. Native-text pages must still work without an OCR installation.
- [ ] **Done when:** An image-only scan produces searchable text, a scan with a usable text layer is not reprocessed, and text from an embedded scan appears exactly once.

### 5. Improve Reading Order and Paragraph Reconstruction

- [ ] Identify columns as separate regions before sorting blocks within each column. Do not sort all blocks by vertical position alone. Place full-width headings relative to the columns they belong to.
- [ ] Reconstruct paragraphs using spacing, indentation, and font properties. Remove running headers and footers only after comparing several pages. Undo line-break hyphenation only when it plausibly splits one word; keep genuine hyphens.
- [ ] Infer chapters from reliable structure tags or suitable PDF bookmarks. Otherwise, use typography and spacing to identify likely headings. Bookmarks can indicate chapter destinations, but they do not describe the full paragraph structure.
- [ ] **Done when:** A two-column example reads down the left column and then down the right, without inserting a full-width heading in the middle of the text.

### 6. Handle Images and Complex Content

- [ ] Insert relevant photos, figures, and captions at appropriate points. For a figure built from several PDF objects, a rendered crop may work better than exporting each embedded image separately.
- [ ] Add HTML tables for simple cases later. For now, preserve complex tables and equations as image crops and flag them in the report. Link footnotes only when their references can be identified reliably.
- [ ] Optionally provide a **separate** image-based fixed-layout mode for facsimiles. This preserves the original appearance but is not a substitute for a searchable, reflowable EPUB.
- [ ] **Done when:** A sample page with a figure, caption, and complex table is converted without silently losing content.

### 7. Validate the Output and Add Regression Tests

- [ ] Run EPUBCheck and test the output in at least one EPUB reader. Check navigation, font resizing, reading order, special characters, figures, and duplicated text.
- [ ] Run integration tests with and without OCR. Compare selected passages with expected text: an EPUB can pass formal validation and still contain content or reading-order errors.
- [ ] Write a JSON report listing the method chosen for each page, processed regions, warnings, and reasons for image fallbacks or omissions. If needed, cache OCR results using the input file identity, region, and OCR settings.

## 4. Recommended First Release

Build **steps 1–4** for single-column documents first. Postpone automatic table recognition, full structure-tree support, and fixed-layout output until the end-to-end pipeline is stable.

The key acceptance test is one PDF containing **a digital text page → an image-only scan → a digital page with an embedded scan**. The report should show **direct extraction → OCR → mixed**. In the EPUB, each passage should appear exactly once and in the expected reading order.
