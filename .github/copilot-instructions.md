# PDF to EPUB Workspace Instructions

- Use Python 3.10+ and package code under `src/pdf2epub`.
- Preserve the plan's separation: `PageData` → `PagePlan` → ordered blocks → `Document` → EPUB/report.
- PyMuPDF is the PDF adapter; EbookLib writes EPUB output; OCR is optional and Tesseract-backed.
- Keep third-party types out of `models.py`; use plain dataclasses and standard-library types.
- Use top-left page coordinates in points. Convert OCR pixel boxes back to page coordinates.
- Prefer native text, and only OCR regions or pages that classification identifies as unclear or missing text.
- Add or update pytest coverage with each implementation step.
- Run `python -m pytest`, Ruff if available, and package diagnostics after changes.
