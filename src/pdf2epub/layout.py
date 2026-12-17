from .models import TextBlock


def _bbox_center(block: TextBlock) -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = block.bbox
    return ((x0 + x1) / 2, (y0 + y1) / 2)


def _order_one_page(blocks: list[TextBlock]) -> list[TextBlock]:
    if len(blocks) < 2:
        return list(blocks)

    page_width = max(block.bbox[2] for block in blocks)
    left = [block for block in blocks if _bbox_center(block)[0] < page_width * 0.52]
    right = [block for block in blocks if _bbox_center(block)[0] >= page_width * 0.52]
    left_sorted = sorted(left, key=lambda block: (block.bbox[1], block.bbox[0]))
    right_sorted = sorted(right, key=lambda block: (block.bbox[1], block.bbox[0]))
    full_width = [block for block in blocks if block.bbox[2] - block.bbox[0] > page_width * 0.55]

    if right and left:
        return sorted(full_width, key=lambda block: block.bbox[1]) + left_sorted + right_sorted
    return sorted(blocks, key=lambda block: (block.bbox[1], block.bbox[0]))


def order_blocks(blocks: list[TextBlock]) -> list[TextBlock]:
    """Sort blocks within each source page, then preserve page sequence."""
    if not any(block.page_number is not None for block in blocks):
        return _order_one_page(blocks)

    pages: dict[int | None, list[TextBlock]] = {}
    for block in blocks:
        pages.setdefault(block.page_number, []).append(block)

    ordered: list[TextBlock] = []
    for page_number in sorted(pages, key=lambda value: -1 if value is None else value):
        ordered.extend(_order_one_page(pages[page_number]))
    return ordered
