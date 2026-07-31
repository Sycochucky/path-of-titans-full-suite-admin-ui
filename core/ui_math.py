from __future__ import annotations


def compute_slider_steps(minimum: float, maximum: float) -> int:
    span = float(maximum) - float(minimum)
    if span <= 0:
        return 1
    if span <= 1.0:
        return 200
    if span <= 5000:
        return max(1, int(round(span)))
    # Large ranges (like ports) should remain usable but never hit 0 steps.
    return max(1, min(4000, int(span // 10)))


def expand_slider_bounds(
    minimum: float, maximum: float, value: float
) -> tuple[float, float]:
    low = min(float(minimum), float(value))
    high = max(float(maximum), float(value))
    return low, high
