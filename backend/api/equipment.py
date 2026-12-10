import json
import threading
from dataclasses import dataclass

from PIL import Image

from api.settings import Settings


@dataclass(frozen=True)
class Detection:
    label: str
    confidence: float
    box: tuple[float, float, float, float]


class EquipmentDetector:
    def __init__(self, settings: Settings):
        from ultralytics import YOLO

        summary = {}
        if settings.equipment_summary.exists():
            summary = json.loads(settings.equipment_summary.read_text(encoding="utf-8"))

        self.weights = settings.equipment_weights
        self.model = YOLO(str(self.weights))
        self.base_model = summary.get("model", self.weights.name)
        self.confidence = settings.equipment_confidence or summary.get("best_conf", 0.25)
        self.image_size = settings.equipment_image_size or summary.get("imgsz", 640)
        self.device = settings.equipment_device
        self.iou = settings.equipment_iou
        self.test_metrics = summary.get("metrics", {}).get("test")
        self.classes = [str(name) for name in self.model.names.values()]
        self._lock = threading.Lock()

    def warm_up(self) -> None:
        self.detect(Image.new("RGB", (64, 64)))

    def detect(self, image: Image.Image) -> list[Detection]:
        with self._lock:
            result = self.model.predict(
                image,
                conf=self.confidence,
                imgsz=self.image_size,
                iou=self.iou,
                device=self.device,
                verbose=False,
            )[0]
        return [
            Detection(
                label=result.names[int(box.cls)],
                confidence=round(float(box.conf), 3),
                box=tuple(round(float(value), 1) for value in box.xyxy[0].tolist()),
            )
            for box in result.boxes
        ]

    def describe(self) -> dict:
        return {
            "model": self.weights.stem,
            "base_model": self.base_model,
            "classes": self.classes,
            "confidence": self.confidence,
            "image_size": self.image_size,
            "test_metrics": self.test_metrics,
        }
