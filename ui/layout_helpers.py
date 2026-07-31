from __future__ import annotations


def compute_flow_columns(
    container_width: int,
    min_item_width: int = 180,
    max_columns: int = 6,
) -> int:
    width = max(int(container_width), 1)
    item_width = max(int(min_item_width), 1)
    cols = max(1, width // item_width)
    return min(cols, max(1, int(max_columns)))


def flow_grid_positions(item_count: int, columns: int) -> list[tuple[int, int]]:
    count = max(0, int(item_count))
    cols = max(1, int(columns))
    return [(idx // cols, idx % cols) for idx in range(count)]
