from core.ui_math import compute_slider_steps, expand_slider_bounds


def test_slider_steps_never_zero_for_large_range():
    assert compute_slider_steps(1000, 65535) > 0


def test_slider_steps_small_fractional_range():
    assert compute_slider_steps(0.0, 1.0) == 200


def test_slider_steps_non_positive_range():
    assert compute_slider_steps(10, 10) == 1
    assert compute_slider_steps(20, 10) == 1


def test_expand_slider_bounds_keeps_range_when_inside():
    assert expand_slider_bounds(0, 10, 5) == (0.0, 10.0)


def test_expand_slider_bounds_expands_outside_value():
    assert expand_slider_bounds(0, 10, 12) == (0.0, 12.0)
    assert expand_slider_bounds(0, 10, -4) == (-4.0, 10.0)
