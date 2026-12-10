import base64
import io

import numpy as np
from flyr.palettes import map_colors
from PIL import Image


def data_url(image: Image.Image, image_format: str = "PNG", quality: int = 90) -> str:
    buffer = io.BytesIO()
    options = {"quality": quality} if image_format == "JPEG" else {"optimize": True}
    image.convert("RGB").save(buffer, format=image_format, **options)
    mime = "jpeg" if image_format == "JPEG" else image_format.lower()
    return f"data:image/{mime};base64,{base64.b64encode(buffer.getvalue()).decode('ascii')}"


def palette_stops(palette: str, count: int = 16) -> list[str]:
    ramp = (np.arange(count) + 0.5) / count
    colours = map_colors(ramp[np.newaxis, :], palette)[0]
    return ["#{:02x}{:02x}{:02x}".format(*map(int, colour[:3])) for colour in colours]


def box(left: float, top: float, right: float, bottom: float) -> dict:
    return {
        "x": round(float(left), 2),
        "y": round(float(top), 2),
        "w": round(float(right - left), 2),
        "h": round(float(bottom - top), 2),
    }
