from pdf2epub.classify import classify_page
from pdf2epub.models import ImageRegion, PageData, TextBlock


def test_usable_text_is_not_sent_to_ocr():
    page = PageData(
        page_number=0,
        width=612,
        height=792,
        text_blocks=[TextBlock(text="A readable paragraph containing enough text for reliable native extraction.", bbox=(72, 72, 540, 110))],
    )

    plan = classify_page(page)

    assert plan.mode == "direct"


def test_blank_page_is_skipped():
    page = PageData(page_number=1, width=612, height=792)

    plan = classify_page(page)

    assert plan.mode == "skip"


def test_image_covered_page_requires_ocr():
    page = PageData(
        page_number=2,
        width=612,
        height=792,
        image_regions=[ImageRegion(bbox=(0, 0, 612, 792))],
    )

    plan = classify_page(page)

    assert plan.mode == "ocr"
