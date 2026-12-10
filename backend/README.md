# Thermal Hotspot Inspection

Watches the folder that FLIR Ignite Sync fills with images from a FLIR C5, and for
every new thermogram finds abnormally hot regions, saves an annotated copy, and
appends an entry to a report.

A FLIR JPG is not an ordinary photo: alongside the visible preview it carries a
per-pixel temperature map in vendor metadata. Detection runs on those temperatures
in degrees Celsius, never on the picture's brightness.

## Layout

```
watch.py              entry point: folder watcher, single-image mode, CLI
core/image.py         decode a FLIR JPG into a temperature array + a view of it
core/detect.py        the Hotspot record and the shared mask -> regions step
core/report.py        annotated image + report entry
core/align.py         line the thermal image up with the optical photo (PiP metadata)
core/figure.py        4-panel figure: hotspots shown on the optical photo
align_view.py         make that figure on demand, for old images or other settings
detectors/            one file per algorithm, plus the registry in __init__.py
equipment_detect.py   find equipment in the optical photo (YOLOv8 / Grounding DINO / YOLO-World)
prepare_dataset.py    build dataset/ from the Zenodo substation dataset
api/                  web API for the frontend (see "Web API" below)
dataset/              15-class substation dataset in YOLO format      (not in git, see below)
models/grounding_dino/  local copy of Grounding DINO                  (not in git, see below)
models/yolov8/        YOLOv8m trained on dataset/: summary.json, results/; weights not in git
output/               annotated images, report.jsonl and alignment/ figures
                      (created on first run)
```

## Model and dataset files

The trained weights and the dataset are too large for git and are listed in
`.gitignore`. They live on Kaggle:

| What | Where | Put it in |
| --- | --- | --- |
| Training notebook and trained YOLOv8m weights | [Kaggle notebook: Substation Equipment Detection with YOLO](https://www.kaggle.com/code/muhammadhamzaazhar/substation-equipment-detection-with-yolo) | `models/yolov8/` |
| 15-class substation dataset, YOLO format | [Kaggle dataset: substation-equipment-dataset-yolo](https://www.kaggle.com/datasets/muhammadhamzaazhar/substation-equipment-dataset-yolo) | `dataset/` |

**Weights.** Open the notebook, go to its **Output** tab, and download
`substation_yolov8m_1280_best.pt`. Save it as
`models/yolov8/substation_yolov8m_1280_best.pt`. The API and
`equipment_detect.py` (the default `yolov8` model) both load it from there; the
API's path can be changed with `EQUIPMENT_WEIGHTS` in `.env`. `summary.json`,
`args.yaml` and the `results/` plots are already in the repository.

**Dataset.** Only needed to retrain or evaluate the model, not to run the app.
Download it from the dataset page and unzip it so that `dataset/dataset.yaml`,
`dataset/images/` and `dataset/labels/` exist. It was built from the Zenodo
original (DOI [10.5281/zenodo.7884270](https://doi.org/10.5281/zenodo.7884270),
CC BY 4.0) by `prepare_dataset.py`.

**Other models** download themselves on first use, so they need internet once:
Grounding DINO (`--model dino`) saves to `models/grounding_dino/`, and YOLO-World
(`--model yolo`) saves to `models/yolo_world/`.

## Setup

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

No ExifTool install is needed: `flyr` decodes the FLIR metadata in pure Python.

Then download the trained weights (see "Model and dataset files" above) and copy
`.env.example` to `.env`.

## Running

Watch the sync folder (`%USERPROFILE%\Documents\Hotspots Inspection`) and process
each new image as it lands:

```powershell
python watch.py
python watch.py --detector simple
```

## How it decides an image is new

"New" is not the most recent file, and not "arrived since the watcher started" -
it is any image `output/report.jsonl` has no entry for. So it does not matter how
many images are already sitting in the folder, or how many arrive at once.

On startup the watcher reads the report into a set of already-processed names,
then sweeps the folder (including subfolders) and processes anything missing from
it, oldest first. After that, watchdog events handle each image as it lands.
Because the report is on disk, this survives restarts in both directions: capture
a dozen images with the watcher closed and they are all picked up on the next
start, but nothing already in the report is ever run twice.

The check is per detector, since each detector writes its own annotated image -
running `--detector simple` over a folder already processed with `adaptive` will
re-run the whole backlog under the new detector. Use `--no-catch-up` to skip the
startup sweep and only take images that arrive from now on.

A file that fails (not radiometric, truncated) gets no report entry, so it is
retried on the next start rather than silently dropped.

Process one image without starting the watcher, for quick debugging:

```powershell
python watch.py --image path\to\FLIR0150.jpg --detector adaptive
```

Useful flags: `--dir` to watch somewhere else (handy for testing - point it at an
empty folder and copy a file in), `--out` to redirect results, and `--param` to
override a detector setting:

```powershell
python watch.py --image path\to\FLIR0150.jpg --detector simple --param threshold=55
python watch.py --detector adaptive --param sigma=2.5 --param min_pixels=40
```

The watcher waits for each file to stop growing before reading it, so a
half-downloaded image from Ignite Sync is not parsed as a truncated JPG. Files
whose last write was more than ten seconds ago skip that wait - they cannot still
be downloading - which keeps a large backlog from crawling.

## Measuring an area

To get the temperatures inside an area you choose:

```powershell
python watch.py --region                              every image in the sync folder
python watch.py --region --dir path\to\folder         every image in another folder
python watch.py --image path\to\FLIR0150.jpg --region      just this one image
```

Without `--image`, every image in the folder (subfolders included) is opened in
turn, one window at a time; close a window without drawing a box to skip that
image. A file that cannot be read is reported and skipped.

A window shows the optical photo, cut to exactly the thermal camera's view
(core/align.py), so you can pick out the equipment you mean; press T to switch
to the thermal image and back. Drag a box over the area; the window's title
shows its min / max / average °C as you drag, and the box can be moved or
resized. Press Enter or close the window to accept. Saved to
`output/region/<name>_region.png`: the photo and the thermal image side by side,
each with the box and its three temperatures. The same numbers are printed.

The temperatures always come from the thermal data, never the photo. A thermal
pixel counts as inside the box when its centre is, and one thermal pixel is
about 2.7 photo pixels, so the saved box (what was measured) can sit slightly off
the one you dragged. Very close shots can also be off by a pixel or two from
parallax between the two lenses. A file with no embedded photo is measured on
the thermal image instead. Nothing is detected and nothing is added to
`report.jsonl`.
Keep in mind the sensor is only 160×120: on a small box, edge pixels mix the
object with its background, which pulls the average toward the background more
than it affects the max.

## Detectors

| Name | How it decides | Settings |
| --- | --- | --- |
| `simple` | Fixed absolute threshold - every pixel at or above a set temperature. Use when the equipment's safe operating temperature is known. | `threshold` (60.0 °C), `min_pixels` (20) |
| `adaptive` | Relative threshold - pixels more than `sigma` standard deviations above the scene's own median, with a floor of `min_delta` degrees. Needs no knowledge of the equipment and tolerates ambient changes between inspections. | `sigma` (3.0), `min_delta` (4.0 °C), `min_pixels` (20) |

Both then group the flagged pixels into connected regions and discard any smaller
than `min_pixels`; on a 160×120 sensor with a 70 mK noise floor, a few stray warm
pixels are noise rather than a thermal feature.

The defaults come from NETA's infrared inspection criteria: more than 40 °C above
ambient is "critical" (≈60 °C absolute in a ~20 °C lab), and 4 °C above a
comparable component is the lower bound for a "probable deficiency" - the role the
scene median plays in `adaptive`. Treat them as starting points and tune per
equipment type.

## Output

For each image, `output/` gets:

- `<name>_<detector>.png` - the thermal render, enlarged 4× (the C5's sensor is
  only 160×120), with a numbered cyan box and peak temperature per hotspot.
- one line appended to `report.jsonl`:

```json
{"file": "FLIR0001.jpg", "processed": "2026-09-22T14:03:11", "detector": "adaptive",
 "annotated": "FLIR0001_adaptive.png",
 "hotspots": [{"x": 88, "y": 34, "w": 12, "h": 9, "peak": 71.4, "pixels": 63}]}
```

With `--metadata`, each image also gets `metadata/<name>.json`: the camera's EXIF
(model, capture time, GPS if any), the FLIR calibration used to compute
temperatures (emissivity, object distance, reflected temperature, Planck
constants), and the thermal array's size and min/max temperature. Check the
calibration first when temperatures look wrong - those values are set on the
camera, not measured.

Beside it, `metadata/<name>_celsius.csv` holds the temperature of every pixel:
120 rows × 160 columns, °C to two decimals. Row `y`, column `x` is the same
pixel the report's hotspot coordinates refer to.

```powershell
python watch.py --metadata
python watch.py --image path\to\FLIR0150.jpg --metadata
```

`report.jsonl` is also what the watcher reads on startup to work out which images it
has already seen, so deleting it makes the next run reprocess the whole folder.

JSON Lines keeps each record self-contained, so appending never rewrites the file
and an interrupted run cannot corrupt earlier entries. Hotspots are listed
hottest-first, and their coordinates are in thermal-image pixels (divide the
annotated image's coordinates by 4).

## Adding a detector

1. Create `detectors/<name>.py` with one function:

   ```python
   import numpy as np
   from core.detect import Hotspot, regions

   def detect(temps: np.ndarray, min_pixels: int = 20) -> list[Hotspot]:
       """temps is a 2D array of degrees Celsius."""
       return regions(temps, temps > some_mask_condition, min_pixels)
   ```

   Anything tunable becomes a keyword argument with a default, and is then
   settable from the command line via `--param name=value`.

2. Add one line to `DETECTORS` in [detectors/\_\_init\_\_.py](detectors/__init__.py).

That is all - `watch.py`, `core/`, and the existing detectors are untouched, and
the new name appears automatically in `--detector`.

## Web API

`api/` serves the pipeline over HTTP for the frontend in `../frontend`. It reuses
`core/` and `detectors/` unchanged.

```powershell
venv\Scripts\python.exe -m api
```

| Endpoint | Returns |
| --- | --- |
| `GET /health` | `{"status": "ok"}` |
| `GET /config` | pipeline stages, detectors and their settings, model info, upload limits, severity bands |
| `POST /inspect` | multipart `file`, optional `detector` and `params` (JSON); streams one JSON line per stage, then the result |

All settings live in `.env` (see `.env.example`): host and port, upload limits,
default detector, YOLOv8 weights and confidence (taken from
`models/yolov8/summary.json` when left empty), duplicate-box overlap
(`EQUIPMENT_IOU`), the overlap needed to match a hotspot to equipment
(`MATCH_MIN_OVERLAP`), and the temperature rise above the scene median that
counts as a probable or major deficiency.
