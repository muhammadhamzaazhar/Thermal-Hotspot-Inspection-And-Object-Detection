"""Tier 1: fixed absolute-temperature threshold.

Anything at or above `threshold` is a hotspot, whatever the rest of the scene
looks like. Use this when you know the safe operating temperature of the
equipment you are pointing at.
"""

import numpy as np

from core.detect import Hotspot, regions


def detect(
    temps: np.ndarray, threshold: float = 50.0, min_pixels: int = 20
) -> list[Hotspot]:
    """Flag every pixel at or above `threshold` degrees C.

    The 50 C default is a demonstration value, chosen so the sample transformer
    image (FLIR0150, peak 53.2 C) shows a few distinct boxes; it is not an
    inspection criterion. Lower values merge sun-heated equipment and ground
    into large boxes, and cooler scenes show none at all. A defensible
    value comes from the equipment, e.g. NETA's infrared criteria treat more
    than 40 C above ambient as critical, near 60 C absolute in a ~20 C lab.
    Set it per equipment type with `--param threshold=...`.
    """
    return regions(temps, temps >= threshold, min_pixels)
