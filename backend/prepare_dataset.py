"""Turn the 15-class substation dataset (LabelMe polygons) into a YOLO detection
dataset, ready to zip and upload to Kaggle.

Source: "A Semantically Annotated 15-Class Ground Truth Dataset for Substation
Equipment", Zenodo, DOI 10.5281/zenodo.7884270, licence CC BY 4.0.

Output (OUT_DIR):
    images/{train,val,test}/*.jpg   EXIF rotation applied, long side <= MAX_SIDE
    labels/{train,val,test}/*.txt   one "class cx cy w h" line per object (0-1 scale)
    dataset.yaml                    has no `path`, so it works wherever it is mounted

Usage:
    python prepare_dataset.py
"""
import random
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path
import json

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
# The original Zenodo download (images/ + labels_json/). It is not kept in the
# project, since dataset/ is already built; download it again only to rebuild.
SRC_DIR = ROOT / "substation-semantic-dataset"
OUT_DIR = ROOT / "dataset"

# Images are shrunk so the long side is at most this. Training at imgsz=1280 resizes
# them to 1280 anyway, so nothing is lost, and the upload and data loading get faster.
MAX_SIDE = 1280

TARGET = {"train": 0.70, "val": 0.15, "test": 0.15}
BLOCK_SIZE = 10  # consecutive shots kept together in one split
SEEDS = 500  # how many random splits to try when balancing the classes

# The dataset's 15 classes, in the authors' order, without "Background".
CLASSES = [
    "Open blade disconnect switch", "Closed blade disconnect switch",
    "Open tandem disconnect switch", "Closed tandem disconnect switch",
    "Breaker", "Fuse disconnect switch", "Glass disc insulator",
    "Porcelain pin insulator", "Muffle", "Lightning arrester", "Recloser",
    "Power transformer", "Current transformer", "Potential transformer",
    "Tripolar disconnect switch",
]


def base_key(stem):
    """Name shared by copies of one shot: 'X (2)', 'X(0)', 'X_rgb', 'X_rgb_HD', 'X_rotate'."""
    stem = re.sub(r"\s*\(\d+\)$", "", stem)
    stem = re.sub(r"(_HD|_rotate)$", "", stem)
    return re.sub(r"(_rgb)$", "", stem)


def load_records():
    """Read every LabelMe file into {name, image, boxes}; boxes are (class, x1, y1, x2, y2)."""
    images = {p.stem: p for p in (SRC_DIR / "images").iterdir()}
    records, skipped = [], []
    for json_path in sorted((SRC_DIR / "labels_json").glob("*.json")):
        data = json.loads(json_path.read_text(encoding="utf-8"))
        # JSON sizes match the image after EXIF rotation, which is how we save it.
        w, h = data["imageWidth"], data["imageHeight"]

        boxes = []
        for shape in data["shapes"]:
            label = shape["label"].strip()
            if label == "Background":
                continue
            xs = [min(max(x, 0), w) for x, _ in shape["points"]]
            ys = [min(max(y, 0), h) for _, y in shape["points"]]
            if max(xs) - min(xs) < 1 or max(ys) - min(ys) < 1:
                continue  # polygon collapses to a line once clipped to the image
            boxes.append((CLASSES.index(label), min(xs), min(ys), max(xs), max(ys)))

        # An image with nothing labelled is more likely unannotated than empty.
        if not boxes:
            skipped.append(json_path.stem)
            continue
        records.append({
            "stem": json_path.stem,
            "name": re.sub(r"[^\w\-]", "_", json_path.stem),  # no spaces or brackets
            "image": images[json_path.stem],
            "size": (w, h),
            "boxes": boxes,
        })

    names = [r["name"] for r in records]
    assert len(names) == len(set(names)), "file names clash after cleaning"
    return records, skipped


def make_blocks(records):
    """Group copies of a shot, then chunk consecutive shots (sorted by name, which is
    capture time or camera counter) so near-identical photos never straddle splits."""
    by_key = defaultdict(list)
    for r in records:
        by_key[base_key(r["stem"])].append(r)
    keys = sorted(by_key)
    return [
        [r for k in keys[i:i + BLOCK_SIZE] for r in by_key[k]]
        for i in range(0, len(keys), BLOCK_SIZE)
    ]


def split_blocks(blocks, seed):
    """Shuffle the blocks and deal each to the split furthest below its target size."""
    order = blocks[:]
    random.Random(seed).shuffle(order)
    total = sum(len(b) for b in blocks)
    splits = {s: [] for s in TARGET}
    for block in order:
        s = min(splits, key=lambda s: len(splits[s]) / (TARGET[s] * total))
        splits[s].extend(block)
    return splits


def imbalance(splits):
    """Worst gap between a split's share of a class's images and its target share."""
    totals = Counter(c for recs in splits.values() for r in recs for c in {b[0] for b in r["boxes"]})
    worst = 0
    for s in ("val", "test"):
        counts = Counter(c for r in splits[s] for c in {b[0] for b in r["boxes"]})
        worst = max(worst, *(abs(counts[c] / totals[c] - TARGET[s]) for c in totals))
    return worst


def write_split(split, records):
    image_dir, label_dir = OUT_DIR / "images" / split, OUT_DIR / "labels" / split
    image_dir.mkdir(parents=True)
    label_dir.mkdir(parents=True)
    for r in records:
        image = ImageOps.exif_transpose(Image.open(r["image"])).convert("RGB")
        image.thumbnail((MAX_SIDE, MAX_SIDE))
        image.save(image_dir / f"{r['name']}.jpg", quality=95)

        # Normalised coordinates don't change when the image is resized.
        w, h = r["size"]
        lines = [
            f"{c} {(x1 + x2) / 2 / w:.6f} {(y1 + y2) / 2 / h:.6f} {(x2 - x1) / w:.6f} {(y2 - y1) / h:.6f}"
            for c, x1, y1, x2, y2 in r["boxes"]
        ]
        lines = list(dict.fromkeys(lines))  # a few objects were labelled twice
        (label_dir / f"{r['name']}.txt").write_text("\n".join(lines) + "\n")


def write_yaml():
    names = "\n".join(f"  {i}: {name}" for i, name in enumerate(CLASSES))
    (OUT_DIR / "dataset.yaml").write_text(
        "# 15-class substation equipment, converted from LabelMe polygons to YOLO boxes.\n"
        "# Source: Zenodo, DOI 10.5281/zenodo.7884270 (CC BY 4.0).\n"
        "# No `path`: Ultralytics uses this file's folder as the dataset root.\n"
        "train: images/train\nval: images/val\ntest: images/test\n\n"
        f"names:\n{names}\n"
    )


def main():
    if not (SRC_DIR / "labels_json").is_dir():
        sys.exit(
            f"Source dataset not found in {SRC_DIR}\n"
            "Download it from https://doi.org/10.5281/zenodo.7884270 and unzip it there,\n"
            "so that it holds images/ and labels_json/. (dataset/ is left untouched.)"
        )
    records, skipped = load_records()
    print(f"{len(records)} labelled images; skipped {len(skipped)} with no labels: {skipped}")

    blocks = make_blocks(records)
    best_seed = min(range(SEEDS), key=lambda seed: imbalance(split_blocks(blocks, seed)))
    splits = split_blocks(blocks, best_seed)
    print(f"{len(blocks)} blocks; seed {best_seed}, worst class imbalance "
          f"{imbalance(splits):.1%}")

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    for split, recs in splits.items():
        print(f"writing {split}: {len(recs)} images ...")
        write_split(split, recs)
    write_yaml()

    print(f"\n{'class':32} {'train':>6} {'val':>6} {'test':>6}")
    for i, name in enumerate(CLASSES):
        counts = [sum(any(b[0] == i for b in r["boxes"]) for r in splits[s]) for s in TARGET]
        print(f"{name:32} {counts[0]:6} {counts[1]:6} {counts[2]:6}")
    print(f"{'images':32} " + " ".join(f"{len(splits[s]):6}" for s in TARGET))
    print(f"{'objects':32} " + " ".join(f"{sum(len(r['boxes']) for r in splits[s]):6}" for s in TARGET))
    print(f"\nDone: {OUT_DIR}/")


if __name__ == "__main__":
    main()
