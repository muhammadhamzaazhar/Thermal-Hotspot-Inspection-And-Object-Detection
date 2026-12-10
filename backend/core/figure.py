"""The alignment figure: where each hotspot is on the optical photo.

Four panels side by side: (a) thermal, (b) the photo cut to the thermal view,
(c) that photo with the hotspots boxed, (d) the two blended half and half; below
them, the degrees C colour scale for (a) and the detector settings used. Written
for every image the watcher processes, and by align_view.py on request.
"""

import inspect
from pathlib import Path

import numpy as np
from flyr.palettes import map_colors
from PIL import Image, ImageDraw, ImageFont

from core import align
from core.report import MARK
from detectors import DETECTORS

ALIGNMENT_DIR = "alignment"
GAP = 10
TITLE = 24  # height of the caption strip above each panel
FOOTER = 44  # height of the strip below: colour scale and detector settings
BAR = 14  # height of the colour scale itself
TICKS = 5  # temperature labels along the colour scale
UNITS = {"threshold": " °C", "min_delta": " °C", "sigma": " std devs", "min_pixels": " px"}


def write(source, detector, params, out_dir):
    """Align one image, run the detector on it, save the figure.

    Returns the figure's path, the alignment and the hotspots drawn. Detection
    runs on the aligned temperature array rather than reusing the watcher's
    result: on the C5 the two are the same 160x120 grid, and running it here
    keeps the figure correct even for a camera whose PiP crop is smaller than
    its sensor. On 19,200 pixels the second run costs nothing noticeable.
    """
    source = Path(source)
    folder = Path(out_dir) / ALIGNMENT_DIR
    folder.mkdir(parents=True, exist_ok=True)

    aligned = align.read(source)
    hotspots = DETECTORS[detector](aligned.celsius, **params)
    path = folder / f"{source.stem}_{detector}.png"
    figure(aligned, hotspots, detector, params).save(path)
    return path, aligned, hotspots


def figure(aligned, hotspots, detector, params) -> Image.Image:
    boxes = [align.to_optical(spot, aligned) for spot in hotspots]
    found = f"{len(hotspots)} hotspot(s)" if hotspots else "no hotspots"
    panels = [
        ("(a) thermal", mark(aligned.thermal, hotspots, boxes)),
        ("(b) optical, aligned", aligned.optical),
        (f"(c) optical: {found}", mark(aligned.optical, hotspots, boxes)),
        ("(d) 50% thermal over optical", mark(
            Image.blend(aligned.optical, aligned.thermal, 0.5), hotspots, boxes
        )),
    ]

    width, height = aligned.optical.size
    sheet = Image.new(
        "RGB",
        (len(panels) * width + (len(panels) - 1) * GAP, TITLE + height + FOOTER),
        "white",
    )
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=15)
    for column, (caption, panel) in enumerate(panels):
        x = column * (width + GAP)
        draw.text((x + 2, 3), caption, fill="black", font=font)
        sheet.paste(panel, (x, TITLE))

    # Under panel (a): the temperature each colour stands for. The render is
    # clipped to this range, so the end labels say "<" and ">": the cold sky in
    # FLIR3288 is -24 C but drawn in the 15 C colour. (The default font has no
    # glyphs for the proper less-or-equal signs.)
    top = TITLE + height + 6
    sheet.paste(colour_bar(width), (0, top))
    low, high = aligned.colour_range
    small = ImageFont.load_default(size=13)
    for step in range(TICKS):
        fraction = step / (TICKS - 1)
        anchor, prefix = ("la", "<") if step == 0 else ("ra", ">") if step == TICKS - 1 else ("ma", "")
        draw.text(
            (round(fraction * (width - 1)), top + BAR + 3),
            f"{prefix}{low + fraction * (high - low):.0f}°C",
            fill="black", font=small, anchor=anchor,
        )

    draw.text(
        (width + GAP + 2, top), settings(detector, params), fill="black", font=font
    )
    return sheet


def colour_bar(width) -> Image.Image:
    """The palette as a left-to-right strip, coldest end on the left.

    Coloured by flyr's own palette mapping, so it cannot drift from the render.
    Sampled at pixel centres because a value of exactly 1.0 falls outside the
    palette's last bin.
    """
    ramp = (np.arange(width) + 0.5) / width
    return Image.fromarray(map_colors(np.tile(ramp, (BAR, 1)), align.PALETTE))


def settings(detector, params) -> str:
    """The detector and every setting it ran with, defaults included, so the
    figure says how its boxes were chosen without needing the command line."""
    signature = inspect.signature(DETECTORS[detector]).parameters.values()
    used = {p.name: p.default for p in signature if p.default is not p.empty}
    used.update(params)
    listed = ", ".join(f"{name}={value:g}{UNITS.get(name, '')}" for name, value in used.items())
    return f"Detector: {detector} ({listed})"


def mark(image, hotspots, boxes) -> Image.Image:
    """Draw a numbered box and peak temperature over each hotspot.

    Same look as report.annotate(), which cannot be reused here because it
    scales by the thermal render's fixed SCALE, while these panels are sized by
    the camera's PiP geometry.
    """
    image = image.copy()
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=13)
    for rank, (spot, (left, top, right, bottom)) in enumerate(zip(hotspots, boxes), start=1):
        draw.rectangle((left, top, right, bottom), outline=MARK, width=2)
        label_y = top - 16 if top >= 16 else bottom + 2
        draw.text(
            (left, label_y), f"{rank}: {spot.peak:.1f}°C",
            fill=MARK, font=font, stroke_width=2, stroke_fill=(0, 0, 0),
        )
    return image
