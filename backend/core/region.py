"""Temperatures inside an area the user drags out with the mouse.

The box is drawn on the optical photo, cut by core/align.py to exactly the
thermal camera's view, because equipment is far easier to recognise there than
in a false-colour render. The temperatures still come only from the thermal
array: the photo is shown stretched over the thermal pixel grid, so the box's
corners come back from the selector already in thermal pixels.

Files with no embedded photo (or no PiP data to align it by) fall back to
drawing on the thermal image itself.
"""

import math
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from core import align, image
from core.image import SCALE
from core.report import MARK

REGION_DIR = "region"
GAP = 10  # pixels between the two panels of the output
TITLE = 24  # height of the caption strip above each panel


class Region(NamedTuple):
    """A box in thermal pixels and the temperatures inside it, degrees C."""

    x: int
    y: int
    w: int
    h: int
    low: float
    high: float
    mean: float


def measure(celsius: np.ndarray, x: int, y: int, w: int, h: int) -> Region:
    area = celsius[y:y + h, x:x + w]
    return Region(
        x, y, w, h,
        round(float(area.min()), 2),
        round(float(area.max()), 2),
        round(float(area.mean()), 2),
    )


def to_pixels(extents, shape) -> tuple[int, int, int, int]:
    """Turn a selector's (xmin, xmax, ymin, ymax) into a pixel box (x, y, w, h).

    Thermal pixel i is centred on coordinate i, so a pixel is inside the box when
    its centre is. A box narrower than one pixel still takes the pixel it sits
    on, and anything dragged past the edge is clipped to the image.
    """
    rows, cols = shape
    xmin, xmax, ymin, ymax = extents
    left, right = math.ceil(xmin), math.floor(xmax)
    top, bottom = math.ceil(ymin), math.floor(ymax)
    if right < left:
        left = right = round((xmin + xmax) / 2)
    if bottom < top:
        top = bottom = round((ymin + ymax) / 2)
    left, right = max(left, 0), min(right, cols - 1)
    top, bottom = max(top, 0), min(bottom, rows - 1)
    return left, top, right - left + 1, bottom - top + 1


def select(celsius: np.ndarray, photo, title: str) -> Region | None:
    """Show the scene and let the user drag a box over it.

    `photo` is drawn over the thermal grid, whatever its own resolution, so
    selector coordinates are thermal pixels; with no photo the temperatures are
    shown instead. T switches between the two views. The window's title shows
    the box's min / max / average as it is dragged; the box can be moved or
    resized afterwards, and closing the window (or pressing Enter) accepts it.
    Returns None if the window is closed with no box drawn.
    """
    # Imported here so the watcher, which never opens a window, does not need a
    # GUI backend at all.
    import matplotlib.pyplot as plt
    from matplotlib.widgets import RectangleSelector

    rows, cols = celsius.shape
    grid = (-0.5, cols - 0.5, rows - 0.5, -0.5)  # pixel i centred on coordinate i

    figure, axes = plt.subplots(figsize=(9, 7))
    heat = axes.imshow(celsius, cmap="inferno", interpolation="nearest", extent=grid)
    scene = None
    if photo is not None:
        scene = axes.imshow(np.asarray(photo), extent=grid)
        heat.set_visible(False)
    axes.set_axis_off()
    hint = "drag a box, then press Enter or close the window"
    if scene is not None:
        hint += "  (T: photo / thermal)"
    axes.set_title(f"{title}\n{hint}")
    chosen = []

    def update(_press, _release):
        found = measure(celsius, *to_pixels(selector.extents, celsius.shape))
        chosen[:] = [found]
        axes.set_title(
            f"{title}  ({found.w}x{found.h} thermal px)\n"
            f"min {found.low:.1f}°C   max {found.high:.1f}°C   avg {found.mean:.1f}°C"
        )
        figure.canvas.draw_idle()

    def keys(event):
        if event.key == "enter" and chosen:
            plt.close(figure)
        elif event.key == "t" and scene is not None:
            scene.set_visible(not scene.get_visible())
            heat.set_visible(not scene.get_visible())
            figure.canvas.draw_idle()

    selector = RectangleSelector(
        axes, update, useblit=True, button=[1], interactive=True,
        props=dict(edgecolor="cyan", fill=False, linewidth=2),
    )
    figure.canvas.mpl_connect("key_press_event", keys)
    plt.show()
    return chosen[0] if chosen else None


def annotate(picture, box, found: Region):
    """Draw `box` (left, top, right, bottom in picture pixels) with the region's
    min / max / avg beside it."""
    picture = picture.copy()
    draw = ImageDraw.Draw(picture)
    font = ImageFont.load_default(size=13)
    left, top, right, bottom = box
    draw.rectangle((left, top, right - 1, bottom - 1), outline=MARK, width=2)

    label = (
        f"min {found.low:.1f}°C\n"
        f"max {found.high:.1f}°C\n"
        f"avg {found.mean:.1f}°C"
    )
    _, _, width, height = draw.multiline_textbbox(
        (0, 0), label, font=font, stroke_width=2
    )
    # Above the box, or below it when there is no room above; slid left if it
    # would run off the right edge.
    label_y = top - height - 6 if top >= height + 6 else bottom + 4
    label_y = min(label_y, picture.height - height - 2)
    label_x = min(left, picture.width - width - 4)
    draw.multiline_text(
        (label_x, label_y), label, fill=MARK, font=font,
        stroke_width=2, stroke_fill=(0, 0, 0),
    )
    return picture


def side_by_side(aligned: align.Aligned, found: Region) -> Image.Image:
    """The photo and the thermal render, each with the measured box on it.

    The box drawn is the thermal pixels actually measured, so it can sit a
    little off the box dragged on the photo: one thermal pixel is about 2.7
    photo pixels on the C5.
    """
    box = align.to_optical(found, aligned)
    panels = [
        ("(a) optical", annotate(aligned.optical, box, found)),
        ("(b) thermal", annotate(aligned.thermal, box, found)),
    ]
    width, height = aligned.optical.size
    sheet = Image.new("RGB", (2 * width + GAP, TITLE + height), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=15)
    for column, (caption, panel) in enumerate(panels):
        x = column * (width + GAP)
        draw.text((x + 2, 3), caption, fill="black", font=font)
        sheet.paste(panel, (x, TITLE))
    return sheet


def run(source, out_dir) -> tuple[Path, Region] | None:
    """Ask for a box on one image, save the annotated result, return its path.

    Kept apart from report.jsonl: measuring an area is not detection, so it does
    not mark the image as processed for the watcher.
    """
    source = Path(source)
    try:
        aligned = align.read(source)
    except ValueError as error:  # no embedded photo or PiP data in this file
        print(f"{source.name}: {error}; drawing on the thermal image instead")
        aligned = None

    if aligned is not None:
        found = select(aligned.celsius, aligned.optical, source.name)
        if found is None:
            return None
        result = side_by_side(aligned, found)
    else:
        thermal = image.read(source)
        found = select(thermal.celsius, None, source.name)
        if found is None:
            return None
        box = (
            found.x * SCALE, found.y * SCALE,
            (found.x + found.w) * SCALE, (found.y + found.h) * SCALE,
        )
        result = annotate(thermal.render, box, found)

    folder = Path(out_dir) / REGION_DIR
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{source.stem}_region.png"
    result.save(path)
    return path, found
