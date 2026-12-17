import re

from .config import ConverterConfig
from .models import PageData, PagePlan

_REPLACEMENT = re.compile(r"[\ufffd\u25a1\x00]")


def _text_quality(page: PageData) -> tuple[str, float]:
    text = " ".join(block.text for block in page.text_blocks)
    chars = len(text)
    if not chars:
        return "", 0.0
    bad = len(_REPLACEMENT.findall(text))
    alphabetic = sum(char.isalnum() or char.isspace() for char in text)
    ratio = alphabetic / chars if chars else 0.0
    quality = ratio - (bad / chars)
    return text, quality


def classify_page(page: PageData, config: ConverterConfig | None = None) -> PagePlan:
    config = config or ConverterConfig()
    page_number = page.page_number

    if page_number in config.forced_ocr_pages:
        return PagePlan("ocr", "Manual override requests OCR", [(0, 0, page.width, page.height)])
    if page_number in config.forced_direct_pages:
        return PagePlan("direct", "Manual override requests native extraction")

    text, quality = _text_quality(page)
    image_coverage = sum(
        max(0.0, (b[2] - b[0]) * (b[3] - b[1]))
        for b in (region.bbox for region in page.image_regions)
    )
    page_area = page.width * page.height
    coverage_ratio = image_coverage / page_area if page_area else 0.0

    if not text:
        if coverage_ratio > 0.25:
            return PagePlan("ocr", "No usable text and substantial page image coverage", [(0, 0, page.width, page.height)])
        if page_area > 0:
            return PagePlan("skip", "No text and no substantial image content")

    char_count = len(text)
    if char_count < config.min_text_chars:
        if coverage_ratio > 0.25:
            return PagePlan("ocr", "Sparse text layer; a substantial page image likely contains OCR text", [(0, 0, page.width, page.height)])
        if char_count == 0:
            return PagePlan("skip", "Blank or effectively text-free page")
        return PagePlan("review", "Sparse text layer and unclear image coverage")

    bad_ratio = 1.0 - quality
    if bad_ratio > config.replacement_char_threshold:
        return PagePlan("review", "Text quality is low or character mappings appear faulty")

    if coverage_ratio > 0.45 and char_count < config.min_text_chars * 3:
        return PagePlan("mixed", "Native text coexists with substantial image content")

    return PagePlan("direct", f"Usable native text ({char_count} characters)")
