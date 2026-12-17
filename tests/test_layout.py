from pdf2epub.layout import order_blocks
from pdf2epub.models import TextBlock


def test_single_column_blocks_are_sorted_by_vertical_position():
    blocks = [
        TextBlock(text="Second", bbox=(72, 200, 540, 220)),
        TextBlock(text="First", bbox=(72, 72, 540, 92)),
    ]

    assert [block.text for block in order_blocks(blocks)] == ["First", "Second"]
