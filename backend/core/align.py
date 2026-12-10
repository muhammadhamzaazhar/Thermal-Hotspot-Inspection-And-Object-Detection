"""Lining up the thermal image with the optical photo taken alongside it.

The C5 has two cameras side by side: a 160x120 thermal sensor and a visible
camera whose photo is stored at 640x480. They do not see the same area. The
visible lens is wider, so the thermal frame covers only a rectangle inside the
photo, and that rectangle is not exactly centred. The camera records where it
is in the Picture-in-Picture (PiP) block of every file, which flyr exposes as
`thermogram.pip_info`:

    real_to_ir         how much wider the photo's view is than the thermal view
    offset_x/offset_y  how far the thermal rectangle's centre sits from the
                       photo's centre, in photo pixels (varies per image)
    crop_box           the part of the thermal frame that is shown, here all of it

The crop itself is done by flyr's `msx.estimator._find_optical_thermal_matched_region()`,
which cuts out of the photo the same rectangle that
`FlyrThermogram.picture_in_picture_pil()` pastes the thermal render into. That
public method returns the photo with the render pasted over it, not a photo cut
to the thermal view, so the private function is the one that fits. Being
private, it may change between flyr releases; requirements.txt pins flyr==5.1.0,
which this was written against.
"""

from typing import NamedTuple

import flyr
import numpy as np
from flyr.msx.estimator import _find_optical_thermal_matched_region
from PIL import Image

from core.detect import Hotspot

PALETTE = "inferno"


class Aligned(NamedTuple):
    celsius: np.ndarray  # (height, width) temperatures on the thermal grid
    thermal: Image.Image  # false-colour render, same pixel size as `optical`
    optical: Image.Image  # the photo cut to exactly the thermal field of view
    colour_range: tuple[float, float]  # degrees C at the palette's two ends


def read(path) -> Aligned:
    """Decode one FLIR JPG into a thermal and an optical image that overlap
    pixel for pixel.

    Both come back at the optical crop's resolution (435x326 on the C5), so a
    point at (x, y) in one is the same point of the scene in the other.
    """
    thermogram = flyr.unpack(str(path))
    pip = thermogram.pip_info
    photo = thermogram.optical
    if photo is None or pip is None:
        raise ValueError(f"{path}: no optical photo or PiP data to align with")

    celsius = thermogram.celsius
    # flyr reads only the thermal array's width from its first argument, to
    # scale the PiP offsets; it hands that argument back unchanged.
    optical, _ = _find_optical_thermal_matched_region(celsius, photo, pip)
    optical = Image.fromarray(optical)

    # The camera's own display range, which is what flyr colours by when no
    # range is given. Passed explicitly so a colour scale can be labelled with
    # exactly the temperatures the render was coloured by; anything outside it
    # is drawn in the palette's end colour.
    low, high = thermogram.embedded_range("celsius")
    # NEAREST keeps each thermal pixel a solid block, so the render shows the
    # real measurement resolution instead of smoothed-in detail.
    thermal = (
        thermogram.render_pil(min_v=low, max_v=high, unit="celsius", palette=PALETTE)
        .crop(pip.crop_box)
        .resize(optical.size, Image.NEAREST)
    )
    x1, y1, x2, y2 = pip.crop_box
    return Aligned(celsius[y1:y2, x1:x2], thermal, optical, (float(low), float(high)))


def to_optical(spot: Hotspot, aligned: Aligned) -> tuple[int, int, int, int]:
    """Map a hotspot's box from thermal pixels to (left, top, right, bottom)
    pixels in the aligned images.

    Scaled per axis because rounding makes the two factors differ slightly
    (435/160 vs 326/120 on the C5).
    """
    rows, cols = aligned.celsius.shape
    kx = aligned.optical.width / cols
    ky = aligned.optical.height / rows
    return (
        round(spot.x * kx),
        round(spot.y * ky),
        round((spot.x + spot.w) * kx),
        round((spot.y + spot.h) * ky),
    )
