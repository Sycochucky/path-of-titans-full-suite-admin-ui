from core.ui_math import compute_slider_steps


def test_slider_steps_never_zero_for_large_range():
    assert compute_slider_steps(1000, 65535) > 0


def test_slider_steps_small_fractional_range():
    assert compute_slider_steps(0.0, 1.0) == 200


def test_slider_steps_non_positive_range():
    assert compute_slider_steps(10, 10) == 1
    assert compute_slider_steps(20, 10) == 1
