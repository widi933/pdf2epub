from pdf2epub.models import Rect


def test_rect_helpers():
    rect = Rect(10, 20, 100, 80)

    assert rect.width == 90
    assert rect.height == 60
    assert not rect.is_empty
