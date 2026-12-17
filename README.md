# pdf2epub

A Python PDF-to-EPUB converter that starts with direct text extraction and uses OCR only when page or region classification indicates that native text is unusable.

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Tesseract is optional. Install it only for OCR pages:

- Debian/Ubuntu: `sudo apt install tesseract-ocr tesseract-ocr-eng`
- Language data can be selected with `--languages eng,deu`.

## Usage

```bash
pdf2epub input.pdf output.epub
pdf2epub input.pdf output.epub --diagnose
pdf2epub input.pdf output.epub --ocr off
pdf2epub input.pdf output.epub --ocr auto --languages eng,deu --report report.json
```

Diagnostic mode prints each page's selected processing mode and reason without writing an EPUB.

## Using the local command

When working in the project directory, use the virtual environment's console script directly. This does not require activating the environment:

```bash
.venv/bin/pdf2epub input.pdf output.epub
```

For example:

```bash
.venv/bin/pdf2epub document.pdf document.epub --report report.json
```

Alternatively, activate the environment in Fish before using `pdf2epub`:

```fish
source .venv/bin/activate.fish
pdf2epub document.pdf document.epub
```

## Project status

The first implementation supports:

- native, single-column text extraction;
- page classification for usable text, no usable text, blank, and unclear pages;
- single-column paragraph reconstruction;
- a reflowable EPUB with metadata and navigation;
- JSON reports;
- optional full-page Tesseract OCR and region hooks for later mixed-page support.
