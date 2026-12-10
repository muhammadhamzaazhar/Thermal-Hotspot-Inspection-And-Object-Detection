"""Detector registry.

To add a detector: write `detectors/<name>.py` exposing
`detect(temps, **params) -> list[Hotspot]`, then add one line to DETECTORS below.
Nothing else in the project needs to change; the CLI reads its choices from here.
"""

from detectors import adaptive, simple

DETECTORS = {
    "simple": simple.detect,
    "adaptive": adaptive.detect,
}
