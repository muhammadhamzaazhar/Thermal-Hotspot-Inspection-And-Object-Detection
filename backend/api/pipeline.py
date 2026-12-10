import math
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

import flyr
import numpy as np
from PIL import Image

from api import catalog, encoding, matching
from api.equipment import EquipmentDetector
from api.settings import Settings
from core import align
from core.image import SCALE
from detectors import DETECTORS

STAGES = [
    {"id": "decode", "label": "Read radiometric data"},
    {"id": "hotspots", "label": "Find hotspots"},
    {"id": "align", "label": "Align thermal to photo"},
    {"id": "equipment", "label": "Detect equipment"},
    {"id": "match", "label": "Match hotspots to equipment"},
]

KELVIN = 273.15


class InspectionError(Exception):
    pass


class Skipped(Exception):
    pass


class Inspection:
    def __init__(
        self,
        path: Path,
        filename: str,
        detector: str,
        params: dict,
        settings: Settings,
        equipment: EquipmentDetector,
    ):
        self.path = path
        self.filename = filename
        self.detector = detector
        self.params = params
        self.settings = settings
        self.equipment = equipment
        self.timings: dict[str, int] = {}
        self.thermogram = None
        self.photo = None
        self.pip = None
        self.crop_box = None
        self.grid = None
        self.reference = 0.0
        self.spots = []
        self.aligned = None
        self.fov = None
        self.detections = []
        self.matches = []

    def events(self) -> Iterator[dict]:
        steps = {
            "decode": self.decode,
            "hotspots": self.find_hotspots,
            "align": self.align,
            "equipment": self.detect_equipment,
            "match": self.match,
        }
        started = time.perf_counter()
        for stage in STAGES:
            name = stage["id"]
            yield {"type": "stage", "stage": name, "status": "running"}
            began = time.perf_counter()
            try:
                steps[name]()
            except Skipped as reason:
                yield {"type": "stage", "stage": name, "status": "skipped", "reason": str(reason)}
                continue
            except InspectionError as error:
                yield {"type": "stage", "stage": name, "status": "failed"}
                yield {"type": "error", "stage": name, "message": str(error)}
                return
            except Exception as error:
                yield {"type": "stage", "stage": name, "status": "failed"}
                yield {"type": "error", "stage": name, "message": f"{stage['label']} failed: {error}"}
                return
            self.timings[name] = round((time.perf_counter() - began) * 1000)
            yield {"type": "stage", "stage": name, "status": "done", "ms": self.timings[name]}
        self.timings["total"] = round((time.perf_counter() - started) * 1000)
        yield {"type": "result", "data": self.result()}

    def decode(self) -> None:
        try:
            self.thermogram = flyr.unpack(str(self.path))
            celsius = self.thermogram.celsius
        except Exception as error:
            raise InspectionError(
                "This file has no FLIR radiometric data. Upload the original JPG from the camera."
            ) from error

        self.photo = self._safe(lambda: self.thermogram.optical)
        self.pip = self._safe(lambda: self.thermogram.pip_info)
        rows, cols = celsius.shape
        self.crop_box = tuple(self.pip.crop_box) if self.pip is not None else (0, 0, cols, rows)
        x1, y1, x2, y2 = self.crop_box
        self.grid = celsius[y1:y2, x1:x2]
        self.reference = float(np.median(self.grid))

    def find_hotspots(self) -> None:
        self.spots = DETECTORS[self.detector](self.grid, **self.params)

    def align(self) -> None:
        if self.photo is None or self.pip is None:
            raise Skipped("The file has no embedded photo to align with.")
        self.aligned = align.read(self.path)
        photo_height, photo_width = self.photo.shape[:2]
        width, height = self.aligned.optical.size
        self.fov = (
            int(photo_width // 2 - width // 2 + self.pip.offset_x),
            int(photo_height // 2 - height // 2 + self.pip.offset_y),
            int(width),
            int(height),
        )

    def detect_equipment(self) -> None:
        if self.aligned is None:
            raise Skipped("Needs the photo from the alignment step.")
        self.detections = self.equipment.detect(Image.fromarray(self.photo))

    def match(self) -> None:
        if self.aligned is None:
            raise Skipped("Needs the photo from the alignment step.")
        self.matches = matching.assign(
            [self._photo_corners(spot) for spot in self.spots],
            [detection.box for detection in self.detections],
            self.settings.match_min_overlap,
        )

    def result(self) -> dict:
        hotspots = []
        for index, spot in enumerate(self.spots):
            delta = spot.peak - self.reference
            matched = self.matches[index] if index < len(self.matches) else None
            hotspots.append({
                "id": index + 1,
                "peak": round(spot.peak, 1),
                "delta": round(delta, 1),
                "pixels": spot.pixels,
                "severity": matching.severity(delta, self.settings),
                "grid_box": encoding.box(spot.x, spot.y, spot.x + spot.w, spot.y + spot.h),
                "photo_box": encoding.box(*self._photo_corners(spot)) if self.aligned else None,
                "equipment_id": None if matched is None else matched + 1,
            })

        equipment = [
            {
                "id": index + 1,
                "label": detection.label,
                "confidence": detection.confidence,
                "box": encoding.box(*detection.box),
                "max_temp": self._box_temperature(detection.box),
                "hotspot_ids": [h["id"] for h in hotspots if h["equipment_id"] == index + 1],
            }
            for index, detection in enumerate(self.detections)
        ]

        return {
            "id": uuid.uuid4().hex,
            "file": self.filename,
            "processed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "timings": self.timings,
            "detector": {
                "name": self.detector,
                "params": catalog.resolved_params(self.detector, self.params),
            },
            "thermal": self._thermal(),
            "scene": self._scene(),
            "hotspots": hotspots,
            "equipment": equipment,
            "metadata": self._metadata(),
        }

    def _photo_corners(self, spot) -> tuple[float, float, float, float]:
        left, top, right, bottom = align.to_optical(spot, self.aligned)
        x, y = self.fov[:2]
        return (left + x, top + y, right + x, bottom + y)

    def _box_temperature(self, corners) -> float | None:
        x, y, width, height = self.fov
        rows, cols = self.grid.shape
        left = max(0, math.floor((corners[0] - x) / width * cols))
        top = max(0, math.floor((corners[1] - y) / height * rows))
        right = min(cols, math.ceil((corners[2] - x) / width * cols))
        bottom = min(rows, math.ceil((corners[3] - y) / height * rows))
        if right <= left or bottom <= top:
            return None
        return round(float(self.grid[top:bottom, left:right].max()), 1)

    def _colour_range(self) -> tuple[float, float]:
        embedded = self._safe(lambda: self.thermogram.embedded_range("celsius"))
        if embedded is None:
            return float(self.grid.min()), float(self.grid.max())
        return float(embedded[0]), float(embedded[1])

    def _thermal(self) -> dict:
        rows, cols = self.grid.shape
        if self.aligned is not None:
            image = self.aligned.thermal
            low, high = self.aligned.colour_range
        else:
            low, high = self._colour_range()
            image = (
                self.thermogram.render_pil(min_v=low, max_v=high, unit="celsius", palette=align.PALETTE)
                .crop(self.crop_box)
                .resize((cols * SCALE, rows * SCALE), Image.NEAREST)
            )
        return {
            "image": encoding.data_url(image, "PNG"),
            "image_size": {"width": image.width, "height": image.height},
            "grid": {"width": cols, "height": rows},
            "celsius": np.round(self.grid, 1).tolist(),
            "range": {"low": round(low, 1), "high": round(high, 1)},
            "reference": round(self.reference, 1),
            "stats": {
                "min": round(float(self.grid.min()), 1),
                "max": round(float(self.grid.max()), 1),
                "mean": round(float(self.grid.mean()), 1),
            },
            "palette": encoding.palette_stops(align.PALETTE),
        }

    def _scene(self) -> dict | None:
        if self.aligned is None:
            return None
        photo = Image.fromarray(self.photo)
        x, y, width, height = self.fov
        return {
            "image": encoding.data_url(photo, "JPEG", self.settings.photo_quality),
            "width": photo.width,
            "height": photo.height,
            "fov": {"x": x, "y": y, "w": width, "h": height},
        }

    def _metadata(self) -> list[dict]:
        camera = self._safe(lambda: self.thermogram.camera_metadata.data) or {}
        calibration = self._safe(lambda: self.thermogram.metadata) or {}
        rows, cols = self.grid.shape

        def kelvin(key):
            value = calibration.get(key)
            return None if value is None else f"{value - KELVIN:.1f} °C"

        def number(key, template):
            value = calibration.get(key)
            return None if value is None else template.format(value)

        captured = camera.get("date_time")
        if isinstance(captured, str) and len(captured) >= 16:
            captured = captured[:10].replace(":", "-") + captured[10:16]

        groups = [
            ("Camera", [
                ("Make", camera.get("make")),
                ("Model", camera.get("model")),
                ("Captured", captured),
                ("Firmware", camera.get("software")),
            ]),
            ("Calibration", [
                ("Emissivity", number("emissivity", "{:.2f}")),
                ("Object distance", number("object_distance", "{:g} m")),
                ("Reflected temperature", kelvin("reflected_apparent_temperature")),
                ("Atmospheric temperature", kelvin("atmospheric_temperature")),
                ("Relative humidity", number("relative_humidity", "{:.0%}")),
            ]),
            ("Frame", [
                ("Thermal resolution", f"{cols} × {rows}"),
                ("Photo resolution", None if self.photo is None else f"{self.photo.shape[1]} × {self.photo.shape[0]}"),
                ("Scene median", f"{self.reference:.1f} °C"),
                ("Detector", self.detector),
            ]),
        ]
        return [
            {"title": title, "items": [{"label": label, "value": str(value)} for label, value in items if value not in (None, "")]}
            for title, items in groups
        ]

    @staticmethod
    def _safe(read):
        try:
            return read()
        except Exception:
            return None
