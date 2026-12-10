import inspect
import math
import sys

from core.figure import UNITS
from detectors import DETECTORS


def _parameters(name: str) -> list[inspect.Parameter]:
    signature = inspect.signature(DETECTORS[name])
    return [p for p in signature.parameters.values() if p.default is not inspect.Parameter.empty]


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _summary(name: str) -> str:
    doc = inspect.getdoc(sys.modules[DETECTORS[name].__module__]) or ""
    first = doc.splitlines()[0] if doc else ""
    _, _, rest = first.partition(": ")
    text = (rest or first).strip().rstrip(".")
    return text[:1].upper() + text[1:]


def describe(name: str) -> dict:
    return {
        "name": name,
        "summary": _summary(name),
        "params": [
            {
                "name": p.name,
                "type": "int" if _is_int(p.default) else "float",
                "default": p.default,
                "unit": UNITS.get(p.name, "").strip(),
            }
            for p in _parameters(name)
        ],
    }


def catalog() -> list[dict]:
    return [describe(name) for name in DETECTORS]


def parse_params(name: str, raw: object) -> dict:
    if name not in DETECTORS:
        raise ValueError(f"Unknown detector '{name}'.")
    if not isinstance(raw, dict):
        raise ValueError("Detector settings must be a JSON object.")

    allowed = {p.name: p for p in _parameters(name)}
    parsed = {}
    for key, value in raw.items():
        if key not in allowed:
            raise ValueError(f"'{key}' is not a setting of the {name} detector.")
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"'{key}' must be a number.") from None
        if not math.isfinite(number) or number < 0:
            raise ValueError(f"'{key}' must be zero or more.")
        parsed[key] = int(round(number)) if _is_int(allowed[key].default) else number
    return parsed


def resolved_params(name: str, params: dict) -> dict:
    values = {p.name: p.default for p in _parameters(name)}
    values.update(params)
    return values
