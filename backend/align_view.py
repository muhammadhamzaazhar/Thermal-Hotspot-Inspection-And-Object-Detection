"""Make the alignment figure for images on demand, without the watcher.

    python align_view.py                               every image in the sync folder
    python align_view.py path/to/FLIR0150.jpg          just these images
    python align_view.py --detector simple --param threshold=50

The watcher already writes this figure for every new image; use this to redo
old ones, or to try other detector settings on them. Saves to
output/alignment/<name>_<detector>.png (see core/figure.py for the panels).
Nothing is added to report.jsonl, so this never changes what the watcher
considers processed.
"""

import argparse
import sys
from pathlib import Path

from core import figure
from detectors import DETECTORS
from watch import OUT_DIR, SUFFIXES, SYNC_DIR, parse_params


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "images", nargs="*", type=Path,
        help=f"FLIR JPGs to process (default: every image in {SYNC_DIR})",
    )
    parser.add_argument(
        "--detector", default="adaptive", choices=sorted(DETECTORS),
        help="detection algorithm to run (default: adaptive)",
    )
    parser.add_argument(
        "--param", action="append", default=[], metavar="NAME=VALUE",
        help="override a detector setting, e.g. --param threshold=50 (repeatable)",
    )
    parser.add_argument(
        "--out", type=Path, default=OUT_DIR,
        help=f"where to write results; figures go in <out>/{figure.ALIGNMENT_DIR}",
    )
    args = parser.parse_args()
    params = parse_params(args.param)

    images = args.images or sorted(
        path for path in SYNC_DIR.rglob("*") if path.suffix.lower() in SUFFIXES
    )
    if not images:
        sys.exit(f"No images given and none found in {SYNC_DIR}")

    for path in images:
        saved, _, hotspots = figure.write(path, args.detector, params, args.out)
        print(f"{path.name}: {len(hotspots)} hotspot(s) -> {saved}")


if __name__ == "__main__":
    main()
