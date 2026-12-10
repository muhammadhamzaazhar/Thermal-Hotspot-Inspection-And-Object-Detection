"""Outputs for one processed thermogram: an annotated image and a report entry."""

import json
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import ImageDraw, ImageFont

from core.image import SCALE

# Cyan does not occur anywhere in the inferno palette (black -> red -> white), so
# marks stay visible even when drawn straight over the hottest region.
MARK = (0, 255, 255)
REPORT = "report.jsonl"
METADATA_DIR = "metadata"


def write(source, render, hotspots, detector, out_dir) -> Path:
    """Save the annotated image, append one report line, return the image path."""
    source, out_dir = Path(source), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    image_path = out_dir / f"{source.stem}_{detector}.png"
    annotate(render, hotspots).save(image_path)

    entry = {
        "file": source.name,
        "processed": datetime.now().isoformat(timespec="seconds"),
        "detector": detector,
        "annotated": image_path.name,
        "hotspots": [spot.as_dict() for spot in hotspots],
    }
    # JSON Lines rather than one big JSON document or a CSV: each record is
    # self-contained, so appending never rewrites the whole report, an interrupted
    # run cannot corrupt earlier entries, and a nested list of regions still fits.
    with (out_dir / REPORT).open("a", encoding="utf-8") as report:
        report.write(json.dumps(entry) + "\n")
    return image_path


def write_metadata(source, metadata, celsius, out_dir) -> Path:
    """Save one image's metadata as JSON and its temperatures as CSV.

    Returns the JSON path; the CSV sits beside it as <name>_celsius.csv.
    """
    source = Path(source)
    folder = Path(out_dir) / METADATA_DIR
    folder.mkdir(parents=True, exist_ok=True)

    path = folder / f"{source.stem}.json"
    entry = {"file": source.name, **metadata}
    # default=str covers EXIF values that are not plain JSON types (bytes,
    # rationals), so an odd tag degrades to text instead of failing the image.
    path.write_text(json.dumps(entry, indent=2, default=str), encoding="utf-8")

    # Kept out of the JSON: 19,200 values would bury the calibration fields. As a
    # grid, row r / column c of the CSV is pixel (x=c, y=r), the same coordinates
    # the report uses, and it opens directly in a spreadsheet.
    np.savetxt(folder / f"{source.stem}_celsius.csv", celsius, fmt="%.2f", delimiter=",")
    return path


def processed(out_dir, detector) -> set:
    """File names the report already has an entry for, for this detector.

    This makes the report double as the watcher's memory of what it has seen.
    Because it is on disk, an image that landed while the watcher was stopped is
    still recognised as unprocessed the next time it starts. Entries are matched
    per detector, since each detector writes its own annotated image, so pointing
    a second detector at a full folder re-runs it over the backlog.
    """
    path = Path(out_dir) / REPORT
    if not path.exists():
        return set()

    done = set()
    with path.open(encoding="utf-8") as report:
        for line in report:
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue  # a half-written last line from a killed run
            if entry.get("detector") == detector and "file" in entry:
                done.add(entry["file"])
    return done


def annotate(render, hotspots):
    """Draw a numbered box and peak temperature over each hotspot."""
    image = render.copy()
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=13)  # the size argument needs Pillow >= 10.1

    for rank, spot in enumerate(hotspots, start=1):
        left, top = spot.x * SCALE, spot.y * SCALE
        bottom = top + spot.h * SCALE
        draw.rectangle((left, top, left + spot.w * SCALE, bottom), outline=MARK, width=2)

        label_y = top - 16 if top >= 16 else bottom + 2
        draw.text(
            (left, label_y),
            f"{rank}: {spot.peak:.1f}°C",
            fill=MARK,
            font=font,
            stroke_width=2,  # dark outline keeps the text readable on any colour
            stroke_fill=(0, 0, 0),
        )
    return image
