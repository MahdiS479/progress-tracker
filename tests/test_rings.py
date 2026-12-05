import math

from app.rings import GAP, INNER_EDGE, MAX_WIDTH, OUTER_EDGE, ring_layout, ring_width


def test_no_rings() -> None:
    assert ring_layout([]) == []


def test_few_rings_use_the_full_width() -> None:
    assert ring_width(1) == MAX_WIDTH
    assert ring_width(3) == MAX_WIDTH


def test_many_rings_get_thinner_but_stay_outside_the_centre() -> None:
    rings = ring_layout([0.5] * 6)
    assert rings[0].width < MAX_WIDTH
    innermost = rings[-1]
    assert innermost.radius - innermost.width / 2 >= INNER_EDGE - 0.01


def test_rings_go_from_the_outside_in_without_touching() -> None:
    rings = ring_layout([1, 1, 1])
    assert math.isclose(rings[0].radius + rings[0].width / 2, OUTER_EDGE)
    for outer, inner in zip(rings, rings[1:]):
        space = (outer.radius - outer.width / 2) - (inner.radius + inner.width / 2)
        assert math.isclose(space, GAP, abs_tol=0.02)


def test_filled_part_follows_progress_and_is_capped_at_full() -> None:
    half, full, over, nothing = ring_layout([0.5, 1.0, 1.7, 0.0])
    assert math.isclose(half.filled, half.circumference / 2, abs_tol=0.01)
    assert full.filled == full.circumference
    assert over.filled == over.circumference
    assert nothing.filled == 0
