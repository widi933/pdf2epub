import argparse

from .pipeline import convert


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pdf2epub", description="Convert PDF to reflowable EPUB")
    parser.add_argument("input", help="Input PDF")
    parser.add_argument("output", help="Output EPUB")
    parser.add_argument("--title", help="Override EPUB title")
    parser.add_argument("--language", default="en", help="EPUB language tag")
    parser.add_argument("--ocr", choices=("auto", "off", "on"), default="auto")
    parser.add_argument("--languages", default="eng", help="Comma-separated Tesseract language codes")
    parser.add_argument("--report", help="Write JSON diagnostic report")
    parser.add_argument("--compare", help="Reference EPUB to compare with the PDF")
    parser.add_argument("--diagnose", action="store_true", help="Print page decisions without writing EPUB")
    parser.add_argument("--line-height", type=float, default=1.45, help="EPUB CSS line height, for example 1.35 or 1.6")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    languages = tuple(code.strip() for code in args.languages.split(",") if code.strip())
    if not 0.8 <= args.line_height <= 3.0:
        parser = build_parser()
        parser.error("--line-height must be between 0.8 and 3.0")

    if args.diagnose:
        from .classify import classify_page
        from .pdf_source import extract_page, open_pdf

        pdf = open_pdf(args.input)
        try:
            for page_index in range(pdf.page_count):
                page = extract_page(pdf, page_index)
                plan = classify_page(page)
                print(f"Page {page_index + 1}: {plan.mode} - {plan.reason}")
        finally:
            pdf.close()
        return 0

    report = convert(
        args.input,
        args.output,
        title=args.title,
        language=args.language,
        ocr_mode=args.ocr,
        languages=languages,
        report_path=args.report,
        compare_epub=args.compare,
        line_height=args.line_height,
    )
    print(f"Wrote {args.output} ({len(report['pages'])} pages)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
