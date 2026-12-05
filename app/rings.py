"""Geometry for the progress rings on the Today page. Pure functions, no web code.

The rings are drawn in an SVG whose centre is (0, 0) and which reaches from
-75 to 75. The first ring is the outermost one. A ring is a circle drawn with a
thick stroke; the coloured part is a dash as long as the progress, and the rest
of the dash pattern is a gap as long as the whole circle.
"""

import math
from dataclasses import dataclass

OUTER_EDGE = 70.0  # outer edge of the first ring
INNER_EDGE = 20.0  # rings never come closer to the centre than this
MAX_WIDTH = 13.0
GAP = 3.0  # space between two rings


@dataclass(frozen=True)
class Ring:
    radius: float  # to the middle of the stroke
    width: float
    circumference: float
    filled: float  # length of the coloured part


def ring_width(count: int) -> float:
    """Thinner rings when there are more of them, so they always fit."""
    if count <= 0:
        return MAX_WIDTH
    return min(MAX_WIDTH, (OUTER_EDGE - INNER_EDGE) / count - GAP)


def ring_layout(fractions: list[float]) -> list[Ring]:
    """One ring per fraction (0 to 1, more is shown as full), from the outside in."""
    width = ring_width(len(fractions))
    rings = []
    for index, fraction in enumerate(fractions):
        radius = OUTER_EDGE - width / 2 - index * (width + GAP)
        circumference = 2 * math.pi * radius
        filled = circumference * min(max(fraction, 0.0), 1.0)
        rings.append(Ring(round(radius, 2), round(width, 2), round(circumference, 2), round(filled, 2)))
    return rings
