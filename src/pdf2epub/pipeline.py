from pathlib import Path

from .classify import classify_page
from .config import ConverterConfig
from .epub_writer import write_epub
from .models import TextBlock
from .ocr import ocr_png
from .pdf_source import extract_page, open_pdf, remove_running_headers_footers, render_page
from .structure import blocks_to_document


def convert(
    input_pdf: str | Path,
    output_epub: str | Path,
    *,
    title: str | None = None,
    language: str = "en",
    ocr_mode: str = "auto",
    languages: tuple[str, ...] = ("eng",),
    report_path: str | Path | None = None,
    config: ConverterConfig | None = None,
    compare_epub: str | Path | None = None,
    ) -> dict:
    
    input_pdf = Path(input_pdf)
    output_epub = Path(output_epub)
    config = config or ConverterConfig(languages=languages, ocr_mode=ocr_mode)

    pdf = open_pdf(input_pdf)
    try:
        metadata = pdf.metadata or {}
        chosen_title = title or metadata.get("title") or input_pdf.stem
        if not chosen_title.strip():
            chosen_title = input_pdf.stem

        all_blocks: list[TextBlock] = []
        page_reports = []
        pages = [extract_page(pdf, page_index) for page_index in range(pdf.page_count)]
        remove_running_headers_footers(pages)

        for page_index, page in enumerate(pages):
            plan = classify_page(page, config)

            if plan.mode == "direct":
                all_blocks.extend(page.text_blocks)
            elif plan.mode in {"ocr", "mixed", "review"}:
                if config.ocr_mode == "off":
                    if plan.mode == "ocr":
                        all_blocks.extend(page.text_blocks)
                        plan.reason += "; OCR disabled, native text retained"
                        plan.mode = "review"
                else:
                    try:
                        png = render_page(pdf, page_index, config.ocr_dpi)
                        words = ocr_png(png, languages)
                        scale = config.ocr_dpi / 72.0
                        ocr_blocks = []
                        for word in words:
                            x0, y0, x1, y1 = word["bbox"]
                            bbox = (x0 / scale, y0 / scale, x1 / scale, y1 / scale)
                            ocr_blocks.append(TextBlock(
                                text=word["text"],
                                bbox=bbox,
                                source="ocr",
                                confidence=word["confidence"],
                                page_number=page_index,
                            ))
                        if plan.mode == "mixed":
                            all_blocks.extend(page.text_blocks)
                        all_blocks.extend(ocr_blocks)
                    except RuntimeError as exc:
                        all_blocks.extend(page.text_blocks)
                        plan.reason += f"; OCR unavailable: {exc}"
                        plan.mode = "review"

            page_reports.append({
                "page": page_index + 1,
                "mode": plan.mode,
                "reason": plan.reason,
                "ocr_regions": list(plan.ocr_regions),
                "native_text_blocks": len(page.text_blocks),
            })

        document = blocks_to_document(all_blocks, chosen_title, language)
        if metadata.get("author"):
            document.metadata["authors"] = [metadata["author"]]
        write_epub(document, output_epub)

        report = {
            "input": str(input_pdf),
            "output": str(output_epub),
            "title": chosen_title,
            "language": language,
            "pages": page_reports,
        }
        if compare_epub:
            from .compare import compare_documents
            report["comparison"] = compare_documents(input_pdf, compare_epub)
        if report_path:
            from .report import write_report
            write_report(report_path, report)
        return report
    finally:
        pdf.close()
