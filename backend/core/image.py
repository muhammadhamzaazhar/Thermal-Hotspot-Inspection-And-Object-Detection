"""Reading FLIR radiometric JPGs.

A FLIR JPG is not an ordinary photo. The picture you see is only a preview; the
per-pixel temperatures live in vendor metadata and have to be decoded with the
camera's own calibration constants. `flyr` reimplements ExifTool's FLIR parser in
pure Python, so we can read these files without installing ExifTool as a separate
binary alongside Python. See https://pypi.org/project/flyr/.
"""

from typing import NamedTuple

import flyr
import numpy as np
from PIL import Image

# The C5's thermal sensor is 160x120, far too small to draw legible boxes and
# labels on, so the render is enlarged before anything is drawn over it. NEAREST
# keeps pixel edges crisp instead of inventing smooth gradients that aren't in
# the measurement.
SCALE = 4


class Thermal(NamedTuple):
    celsius: np.ndarray  # (height, width) per-pixel temperatures
    render: Image.Image  # false-colour view of the same data, SCALE times larger
    metadata: dict  # camera EXIF, FLIR calibration and a summary of the arrays


def read(path) -> Thermal:
    """Decode one radiometric JPG into its temperature array and a view of it."""
    thermogram = flyr.unpack(str(path))
    celsius = thermogram.celsius

    # Size the render from the temperature array rather than trusting the two to
    # match, so hotspot coordinates always scale onto the right pixels.
    height, width = celsius.shape
    render = thermogram.render_pil(palette="inferno").resize(
        (width * SCALE, height * SCALE), Image.NEAREST
    )
    return Thermal(celsius, render, describe(thermogram))


def describe(thermogram) -> dict:
    """Collect what the file says about itself, for checking it before trusting it.

    The calibration block matters most: emissivity, distance and reflected
    temperature are set on the camera, and if they were wrong at capture time
    every temperature decoded from the file is wrong with them.
    """
    celsius = thermogram.celsius
    optical = thermogram.optical
    return {
        "camera": thermogram.camera_metadata.data,
        "calibration": thermogram.metadata,
        "thermal": {
            "width": celsius.shape[1],
            "height": celsius.shape[0],
            "min_celsius": round(float(celsius.min()), 2),
            "max_celsius": round(float(celsius.max()), 2),
        },
        "optical": None if optical is None else {
            "width": optical.shape[1],
            "height": optical.shape[0],
        },
    }
