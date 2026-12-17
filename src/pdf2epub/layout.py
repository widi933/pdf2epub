from .models import TextBlock


def _bbox_center(block: TextBlock) -> tuple[float, float]:
    x0, y0, x1, y1 = block.bbox
    return ((x0 + x1) / 2, (y0 + y1) / 2)


def order_blocks(blocks: list[TextBlock]) -> list[TextBlock]:
    """Initial reading order: two or more columns are grouped before vertical sorting."""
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
