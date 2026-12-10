"""Entry point for the thermal hotspot inspection pipeline.

    python watch.py                            watch the FLIR Ignite sync folder
    python watch.py --image path/to/FLIR0150.jpg process one file and exit
    python watch.py --metadata                 also save each image's metadata as JSON
    python watch.py --region                   drag a box on each image in the sync
                                               folder, get its min/max/avg temperature
    python watch.py --image path/to/FLIR0150.jpg --region
                                               the same, for just this one image

Every image also gets an alignment figure in output/alignment/ showing its
hotspots on the optical photo (core/figure.py).
"""

import argparse
import sys
import threading
import time
from pathlib import Path

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from core import figure, image, region, report
from detectors import DETECTORS

# Where the FLIR Ignite Sync desktop app drops images pulled down from the cloud.
SYNC_DIR = Path.home() / "Documents" / "Hotspots Inspection"
OUT_DIR = Path(__file__).parent / "output"
SUFFIXES = {".jpg", ".jpeg"}
# A file untouched for this long is finished downloading, so the catch-up pass
# does not need to sit and watch it grow.
SETTLED_AGE = 10.0


def process(path, detector, params, out_dir, save_metadata=False):
    """Read one thermogram, run the detector over it, write the outputs."""
    thermal = image.read(path)
    if save_metadata:
        # Written before detection so the metadata is there to inspect even if
        # the detector or report step fails on this image.
        meta_path = report.write_metadata(
            path, thermal.metadata, thermal.celsius, out_dir
        )
        print(f"{Path(path).name}: metadata -> {meta_path}")
    hotspots = DETECTORS[detector](thermal.celsius, **params)
    saved = report.write(path, thermal.render, hotspots, detector, out_dir)

    print(f"{Path(path).name}: {len(hotspots)} hotspot(s) -> {saved.name}")
    for rank, spot in enumerate(hotspots, start=1):
        print(
            f"  {rank}. peak {spot.peak:.1f}\u00b0C  {spot.pixels}px  "
            f"at ({spot.x},{spot.y}) {spot.w}x{spot.h}"
        )

    # After the report entry, so an image that cannot be aligned is still
    # reported and counted as processed; it only misses its figure.
    try:
        aligned_path, _, _ = figure.write(path, detector, params, out_dir)
        print(f"  alignment -> {figure.ALIGNMENT_DIR}/{aligned_path.name}")
    except ValueError as error:  # no embedded photo or PiP data in this file
        print(f"  alignment skipped: {error}")
    return hotspots


def wait_until_ready(path, timeout=60.0):
    """Wait for a file to stop growing before reading it.

    Ignite Sync writes each image as it downloads, so the creation event can
    arrive long before the file is complete and flyr would fail on a truncated
    JPG. Two identical non-zero sizes a second apart is enough to call it done.
    """
    try:
        stat = path.stat()
        if stat.st_size > 0 and time.time() - stat.st_mtime > SETTLED_AGE:
            return True  # last written long ago: nothing is still filling it
    except OSError:
        pass

    previous = -1
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            size = path.stat().st_size
        except OSError:
            size = -1  # still locked by the syncing process
        if size > 0 and size == previous:
            return True
        previous = size
        time.sleep(1.0)
    return False


class Inspector:
    """Runs the pipeline over one image at a time, skipping anything already done.

    What counts as "new" is decided here, and it is deliberately not "the newest
    file" or "arrived since startup": it is any image the report has no entry for.
    That set is seeded from the report on disk, so images that synced while the
    watcher was stopped are still new to it, and restarting never re-runs work
    that is already in the report.
    """

    def __init__(self, detector, params, out_dir, save_metadata=False):
        self.detector = detector
        self.params = params
        self.out_dir = out_dir
        self.save_metadata = save_metadata
        self.done = report.processed(out_dir, detector)
        # The catch-up pass and the watchdog thread both call run(), so claiming a
        # file has to be exclusive; one image at a time is the intended pace anyway.
        self.lock = threading.Lock()

    def run(self, path):
        path = Path(path)
        if path.suffix.lower() not in SUFFIXES:
            return
        with self.lock:
            if path.name in self.done:
                return
            # Claimed for this session, which stops the two events watchdog can
            # emit for one download from processing it twice. Only the report
            # entry written by process() makes it permanent, so a file that fails
            # here is tried again on the next start rather than lost.
            self.done.add(path.name)

            if not wait_until_ready(path):
                print(f"{path.name}: never finished syncing, skipped")
                return
            try:
                process(
                    path, self.detector, self.params, self.out_dir, self.save_metadata
                )
            except Exception as error:
                print(f"{path.name}: failed - {error}")


def catch_up(inspector, directory):
    """Process images already sitting in the folder that the report has no entry for.

    watchdog only reports what happens from the moment it starts, while Ignite
    Sync keeps pulling images down whenever the desktop app is running. Without
    this pass, anything that arrived while the watcher was off would sit in the
    folder unprocessed forever.
    """
    pending = []
    for path in directory.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in SUFFIXES:
            continue
        if path.name in inspector.done:
            continue
        try:
            pending.append((path.stat().st_mtime, path))
        except OSError:
            continue  # vanished between the listing and the stat

    if not pending:
        return
    print(f"{len(pending)} image(s) not in the report yet, catching up.")
    # Oldest first, so the report reads in the order the images were captured.
    for _, path in sorted(pending):
        inspector.run(path)


class NewImage(FileSystemEventHandler):
    def __init__(self, inspector):
        self.inspector = inspector

    def on_created(self, event):
        self.handle(event, event.src_path)

    def on_moved(self, event):
        # Sync tools commonly download to a temporary name and rename on finish,
        # which arrives as a move rather than a creation.
        self.handle(event, event.dest_path)

    def handle(self, event, path):
        if event.is_directory:
            return
        self.inspector.run(path)


def measure_regions(single, folder, out_dir):
    """Ask for a box on one image, or on every image in a folder one after another.

    Every image in the folder, not only those missing from the report: measuring
    is done by hand and on request, so there is no backlog to work out.
    """
    if single:
        images = [single]
    else:
        if not folder.is_dir():
            sys.exit(f"Folder not found: {folder}")
        images = sorted(
            path for path in folder.rglob("*") if path.suffix.lower() in SUFFIXES
        )
        if not images:
            sys.exit(f"No images found in {folder}")
        print(f"{len(images)} image(s) in {folder}; close a window without a box to skip.")

    for path in images:
        try:
            measured = region.run(path, out_dir)
        except Exception as error:  # not radiometric, truncated: move on to the next
            print(f"{path.name}: could not read, skipped ({error})")
            continue
        if measured is None:
            print(f"{path.name}: no box drawn, skipped")
            continue
        saved, found = measured
        print(
            f"{path.name}: {found.w}x{found.h}px at ({found.x},{found.y})  "
            f"min {found.low:.1f}°C  max {found.high:.1f}°C  "
            f"avg {found.mean:.1f}°C -> {saved}"
        )


def parse_params(pairs):
    """Turn --param name=value arguments into detector keyword arguments."""
    params = {}
    for pair in pairs:
        name, separator, value = pair.partition("=")
        if not separator:
            sys.exit(f"--param expects name=value, got: {pair}")
        try:
            params[name] = float(value)
        except ValueError:
            sys.exit(f"--param expects a number, got: {pair}")
    return params


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--detector", default="adaptive", choices=sorted(DETECTORS),
        help="detection algorithm to run (default: adaptive)",
    )
    parser.add_argument(
        "--image", type=Path, help="process this single file and exit, without watching"
    )
    parser.add_argument(
        "--dir", type=Path, default=SYNC_DIR, help=f"folder to watch (default: {SYNC_DIR})"
    )
    parser.add_argument(
        "--out", type=Path, default=OUT_DIR, help="where to write results"
    )
    parser.add_argument(
        "--param", action="append", default=[], metavar="NAME=VALUE",
        help="override a detector setting, e.g. --param threshold=55 (repeatable)",
    )
    parser.add_argument(
        "--no-catch-up", action="store_true",
        help="only process images that arrive from now on, ignoring any backlog",
    )
    parser.add_argument(
        "--metadata", action="store_true",
        help=(
            f"also save each image's metadata and per-pixel temperatures to "
            f"<out>/{report.METADATA_DIR}/<name>.json and <name>_celsius.csv"
        ),
    )
    parser.add_argument(
        "--region", action="store_true",
        help=(
            f"drag a box over the --image, or over each image in --dir in turn, "
            f"and save it with the box's min/max/avg temperature to "
            f"<out>/{region.REGION_DIR}/<name>_region.png (no detection, no report "
            f"entry; close a window without a box to skip that image)"
        ),
    )
    args = parser.parse_args()
    params = parse_params(args.param)

    if args.image and not args.image.is_file():
        sys.exit(f"No such image: {args.image}")
    if args.region:
        measure_regions(args.image, args.dir, args.out)
        return

    if args.image:
        process(args.image, args.detector, params, args.out, args.metadata)
        return

    if not args.dir.is_dir():
        sys.exit(f"Watch folder not found: {args.dir}")

    inspector = Inspector(args.detector, params, args.out, args.metadata)

    observer = Observer()
    # Recursive because Ignite Sync can file images into per-session subfolders.
    observer.schedule(NewImage(inspector), str(args.dir), recursive=True)
    # Started before the catch-up pass so that an image landing during it is
    # queued rather than missed; the report check then skips whichever of the two
    # gets to it second.
    observer.start()
    print(f"Watching {args.dir} with the '{args.detector}' detector. Ctrl-C to stop.")

    if not args.no_catch_up:
        catch_up(inspector, args.dir)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()


if __name__ == "__main__":
    main()
