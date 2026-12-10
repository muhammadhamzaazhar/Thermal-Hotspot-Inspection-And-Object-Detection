"""Hotspot regions, shared by every detector.

Detectors differ only in how they decide which pixels count as hot. Turning that
boolean mask into labelled regions is identical for all of them, so it lives here
instead of being copied into each detector.
"""

from dataclasses import asdict, dataclass

import numpy as np
from scipy import ndimage


@dataclass(frozen=True)
class Hotspot:
    """One contiguous hot region. Coordinates are in thermal-image pixels."""

    x: int
    y: int
    w: int
    h: int
    peak: float  # hottest temperature inside the region, degrees C
    pixels: int  # area of the region, in pixels

    def as_dict(self) -> dict:
        return asdict(self)


def regions(temps: np.ndarray, mask: np.ndarray, min_pixels: int) -> list[Hotspot]:
    """Group the True pixels of `mask` into Hotspots, hottest first.

    Blobs smaller than `min_pixels` are dropped: on a 19,200-pixel sensor with a
    70 mK noise floor, a handful of adjacent warm pixels is far more likely to be
    sensor noise than a real thermal feature.
    """
    labels, _ = ndimage.label(mask)
    found = []
    for label, box in enumerate(ndimage.find_objects(labels), start=1):
        blob = labels[box] == label  # find_objects returns bounding boxes, which
        size = int(blob.sum())       # can overlap, so re-select this blob's pixels
        if size < min_pixels:
            continue
        rows, cols = box
        found.append(
            Hotspot(
                x=int(cols.start),
                y=int(rows.start),
                w=int(cols.stop - cols.start),
                h=int(rows.stop - rows.start),
                peak=round(float(temps[box][blob].max()), 2),
                pixels=size,
            )
        )
    return sorted(found, key=lambda spot: spot.peak, reverse=True)
