from ui.layout_helpers import compute_flow_columns, flow_grid_positions
from ui.tab_names import ADVANCED_TAB_NAMES, TAB_OPERATIONS, TAB_ORDER


def test_compute_flow_columns_respects_minimum_and_maximum():
    assert (
        compute_flow_columns(container_width=0, min_item_width=200, max_columns=4) == 1
    )
    assert (
        compute_flow_columns(container_width=920, min_item_width=200, max_columns=4)
        == 4
    )
    assert (
        compute_flow_columns(container_width=1200, min_item_width=200, max_columns=3)
        == 3
    )


def test_flow_grid_positions_wrap_rows():
    assert flow_grid_positions(item_count=5, columns=2) == [
        (0, 0),
        (0, 1),
        (1, 0),
        (1, 1),
        (2, 0),
    ]


def test_advanced_tabs_are_present_in_tab_order():
    assert ADVANCED_TAB_NAMES.issubset(set(TAB_ORDER))
    assert TAB_OPERATIONS in TAB_ORDER
