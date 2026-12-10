import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BACKEND_DIR / ".env")


def _text(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _path(name: str, default: str) -> Path:
    path = Path(_text(name, default))
    return path if path.is_absolute() else BACKEND_DIR / path


def _list(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in _text(name, default).split(",") if item.strip()]


def _optional_float(name: str) -> float | None:
    value = _text(name)
    return float(value) if value else None


def _optional_int(name: str) -> int | None:
    value = _text(name)
    return int(value) if value else None


def _flag(name: str, default: str = "false") -> bool:
    return _text(name, default).lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    host: str
    port: int
    reload: bool
    cors_origins: list[str]
    max_upload_mb: float
    upload_extensions: list[str]
    default_detector: str
    equipment_weights: Path
    equipment_summary: Path
    equipment_confidence: float | None
    equipment_image_size: int | None
    equipment_device: str | None
    equipment_iou: float
    match_min_overlap: float
    severity_probable_delta: float
    severity_major_delta: float
    photo_quality: int

    @property
    def max_upload_bytes(self) -> int:
        return int(self.max_upload_mb * 1024 * 1024)


@lru_cache
def get_settings() -> Settings:
    return Settings(
        host=_text("API_HOST", "127.0.0.1"),
        port=int(_text("API_PORT", "8000")),
        reload=_flag("API_RELOAD"),
        cors_origins=_list("CORS_ORIGINS"),
        max_upload_mb=float(_text("MAX_UPLOAD_MB", "25")),
        upload_extensions=[ext.lower() for ext in _list("UPLOAD_EXTENSIONS", ".jpg,.jpeg")],
        default_detector=_text("DEFAULT_DETECTOR", "adaptive"),
        equipment_weights=_path("EQUIPMENT_WEIGHTS", "models/yolov8/substation_yolov8m_1280_best.pt"),
        equipment_summary=_path("EQUIPMENT_SUMMARY", "models/yolov8/summary.json"),
        equipment_confidence=_optional_float("EQUIPMENT_CONFIDENCE"),
        equipment_image_size=_optional_int("EQUIPMENT_IMAGE_SIZE"),
        equipment_device=_text("EQUIPMENT_DEVICE") or None,
        equipment_iou=float(_text("EQUIPMENT_IOU", "0.5")),
        match_min_overlap=float(_text("MATCH_MIN_OVERLAP", "0.3")),
        severity_probable_delta=float(_text("SEVERITY_PROBABLE_DELTA", "4")),
        severity_major_delta=float(_text("SEVERITY_MAJOR_DELTA", "15")),
        photo_quality=int(_text("PHOTO_QUALITY", "90")),
    )
