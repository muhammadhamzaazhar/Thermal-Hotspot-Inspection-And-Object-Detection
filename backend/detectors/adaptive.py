"""Tier 2: relative threshold, derived from the image's own statistics.

Flags pixels that are much hotter than the rest of the scene. Needs no knowledge
of the equipment's rated temperature and stays valid when ambient temperature
changes between inspections, which a fixed threshold does not.
"""

import numpy as np

from core.detect import Hotspot, regions


def detect(
    temps: np.ndarray,
    sigma: float = 3.0,
    min_delta: float = 4.0,
    min_pixels: int = 20,
) -> list[Hotspot]:
    """Flag pixels more than `sigma` standard deviations above the scene median.

    The median, not the mean, is the reference point: a large hotspot drags the
    mean up towards itself and so hides the very thing we are looking for.

    `min_delta` is a floor on that margin in degrees. On a near-uniform scene the
    standard deviation collapses and `sigma * std` would start flagging ordinary
    sensor noise. 4 C is NETA's lower bound for a "probable deficiency" measured
    against a comparable component, which is the role the scene median plays here.
    """
    reference = float(np.median(temps))
    margin = max(sigma * float(temps.std()), min_delta)
    return regions(temps, temps >= reference + margin, min_pixels)
