"""Detect electrical equipment in images.

Models:
    yolov8  (default) our YOLOv8m trained on the 15-class substation dataset.
            Closed-set: it finds only those 15 classes and ignores CLASSES below.
    dino    Grounding DINO, open-vocabulary: finds whatever is in CLASSES.
    yolo    YOLO-World, open-vocabulary: finds whatever is in CLASSES.

Usage:
    python equipment_detect.py                      # all images in DEFAULT_SOURCE
    python equipment_detect.py path/to/image.jpg
    python equipment_detect.py path/to/folder --conf 0.3
    python equipment_detect.py --model dino         # Grounding DINO instead of YOLOv8

FLIR thermal JPGs also carry the normal camera photo; detection runs on that
photo, since the thermal render is too small and blurry for object detection.
"""
import argparse
import json
from pathlib import Path

import cv2
import flyr
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "output"
MODELS_DIR = ROOT / "models"
DEFAULT_SOURCE = Path(r"C:\Users\HP\Documents\Hotspots Inspection")
IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".bmp"}

# YOLO-World: base weights, and a copy saved with our classes baked in.
YOLO_BASE = MODELS_DIR / "yolo_world" / "yolov8l-worldv2.pt"
YOLO_SAVED = MODELS_DIR / "yolo_world" / "electrical_world.pt"

# Grounding DINO: Hugging Face model id, and a local copy for offline use.
DINO_BASE = "IDEA-Research/grounding-dino-base"
DINO_SAVED = MODELS_DIR / "grounding_dino"

# YOLOv8 trained on Kaggle; summary.json holds its classes, image size and the
# confidence that gave the best F1 on the validation set.
YOLOV8_DIR = MODELS_DIR / "yolov8"
YOLOV8_WEIGHTS = YOLOV8_DIR / "substation_yolov8m_1280_best.pt"
YOLOV8_SUMMARY = json.loads((YOLOV8_DIR / "summary.json").read_text(encoding="utf-8"))

# Default confidence per model; DINO scores run higher, so it needs a higher cut.
DEFAULT_CONF = {"yolov8": YOLOV8_SUMMARY["best_conf"], "dino": 0.2, "yolo": 0.1}

CLASSES = ["transformer", "circuit breaker"]


def load_yolov8():
    from ultralytics import YOLO

    return YOLO(str(YOLOV8_WEIGHTS))


def detect_yolov8(model, image, conf):
    """Return a list of (label, confidence, box) for a BGR image."""
    # Same image size as training: small objects need the extra resolution.
    result = model.predict(image, conf=conf, imgsz=YOLOV8_SUMMARY["imgsz"], verbose=False)[0]
    return [(result.names[int(b.cls)], float(b.conf), b.xyxy[0].tolist()) for b in result.boxes]


def load_yolo():
    from ultralytics import YOLOWorld

    if YOLO_SAVED.exists():
        model = YOLOWorld(str(YOLO_SAVED))
        if list(model.names.values()) == CLASSES:
            return model
        print("CLASSES changed since the model was saved, rebuilding it")

    # set_classes() needs the CLIP text encoder, so this step requires internet.
    model = YOLOWorld(str(YOLO_BASE))
    model.set_classes(CLASSES)
    model.save(str(YOLO_SAVED))
    print(f"Saved model with custom classes to {YOLO_SAVED}")
    return model


def load_dino():
    from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor

    source = DINO_SAVED if DINO_SAVED.exists() else DINO_BASE
    processor = AutoProcessor.from_pretrained(source)
    model = AutoModelForZeroShotObjectDetection.from_pretrained(source)
    if source == DINO_BASE:
        processor.save_pretrained(DINO_SAVED)
        model.save_pretrained(DINO_SAVED)
        print(f"Saved Grounding DINO to {DINO_SAVED}/")
    return processor, model


def detect_yolo(model, image, conf):
    """Return a list of (label, confidence, box) for a BGR image."""
    result = model.predict(image, conf=conf, verbose=False)[0]
    return [(result.names[int(b.cls)], float(b.conf), b.xyxy[0].tolist()) for b in result.boxes]


def detect_dino(dino, image, conf):
    """Return a list of (label, confidence, box) for a BGR image."""
    processor, model = dino
    pil = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))

    # Grounding DINO takes all classes as one prompt: "class one. class two."
    prompt = ". ".join(CLASSES) + "."
    inputs = processor(images=pil, text=prompt, return_tensors="pt")
    with torch.no_grad():
        outputs = model(**inputs)
    result = processor.post_process_grounded_object_detection(
        outputs, inputs.input_ids, threshold=conf, text_threshold=conf,
        target_sizes=[pil.size[::-1]],
    )[0]

    detections = []
    for score, text, box in zip(result["scores"], result["text_labels"], result["boxes"]):
        # DINO returns the matched prompt words, which can be partial or run
        # together ("##ar panel electrical panel"); snap back to a class name.
        label = next((c for c in CLASSES if c in text), text)
        detections.append((label, float(score), box.tolist()))
    return detections


def list_images(source):
    """Return the image files for a single file or a folder."""
    source = Path(source)
    if source.is_dir():
        return sorted(p for p in source.iterdir() if p.suffix.lower() in IMAGE_TYPES)
    return [source]


def load_image(path):
    """Return a BGR image: the camera photo for FLIR files, else the file itself."""
    try:
        photo = flyr.unpack(str(path)).optical  # RGB array, or None if absent
        if photo is not None:
            return cv2.cvtColor(photo, cv2.COLOR_RGB2BGR)
    except Exception:
        pass  # not a FLIR file, so read it as a normal image
    return cv2.imread(str(path))


def draw(image, detections):
    """Draw a box and 'label confidence' for each detection."""
    for label, score, (x1, y1, x2, y2) in detections:
        p1, p2 = (int(x1), int(y1)), (int(x2), int(y2))
        cv2.rectangle(image, p1, p2, (0, 255, 0), 2)
        cv2.putText(image, f"{label} {score:.2f}", (p1[0], max(p1[1] - 5, 12)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
    return image


def main():
    parser = argparse.ArgumentParser(description="Detect electrical equipment in images")
    parser.add_argument("source", nargs="?", default=DEFAULT_SOURCE,
                        help=f"Image file or folder (default: {DEFAULT_SOURCE})")
    parser.add_argument("--model", choices=["yolov8", "dino", "yolo"], default="yolov8",
                        help="trained YOLOv8 (default), Grounding DINO, or YOLO-World")
    parser.add_argument("--conf", type=float,
                        help=f"Confidence threshold (default: {DEFAULT_CONF['yolov8']} for "
                             "yolov8, 0.2 for dino, 0.1 for yolo)")
    args = parser.parse_args()
    conf = args.conf if args.conf is not None else DEFAULT_CONF[args.model]

    if args.model == "yolov8":
        model, detect = load_yolov8(), detect_yolov8
    elif args.model == "dino":
        model, detect = load_dino(), detect_dino
    else:
        model, detect = load_yolo(), detect_yolo
    print(f"Model: {args.model}, conf {conf}")
    OUTPUT_DIR.mkdir(exist_ok=True)

    for path in list_images(args.source):
        image = load_image(path)
        if image is None:
            print(f"\n{path.name}: could not read, skipped")
            continue

        detections = detect(model, image, conf)
        print(f"\n{path.name}: {len(detections)} detection(s)")
        for label, score, _ in detections:
            print(f"  {label}: {score:.2f}")

        cv2.imwrite(str(OUTPUT_DIR / path.name), draw(image, detections))

    print(f"\nAnnotated images saved to {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
