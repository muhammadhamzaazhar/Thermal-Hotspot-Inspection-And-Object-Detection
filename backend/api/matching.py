from api.settings import Settings

Corners = tuple[float, float, float, float]

SEVERITY_LABELS = {
    "possible": "Possible deficiency",
    "probable": "Probable deficiency",
    "major": "Major deficiency",
}


def coverage(inner: Corners, outer: Corners) -> float:
    width = min(inner[2], outer[2]) - max(inner[0], outer[0])
    height = min(inner[3], outer[3]) - max(inner[1], outer[1])
    area = (inner[2] - inner[0]) * (inner[3] - inner[1])
    if width <= 0 or height <= 0 or area <= 0:
        return 0.0
    return width * height / area


def assign(hotspots: list[Corners], equipment: list[Corners], min_overlap: float) -> list[int | None]:
    matches = []
    for spot in hotspots:
        scores = [coverage(spot, box) for box in equipment]
        best = max(range(len(scores)), key=scores.__getitem__, default=None)
        matches.append(best if best is not None and scores[best] >= min_overlap else None)
    return matches


def severity(delta: float, settings: Settings) -> str:
    if delta >= settings.severity_major_delta:
        return "major"
    if delta >= settings.severity_probable_delta:
        return "probable"
    return "possible"


def severity_bands(settings: Settings) -> list[dict]:
    return [
        {"id": "possible", "label": SEVERITY_LABELS["possible"], "min_delta": 0},
        {"id": "probable", "label": SEVERITY_LABELS["probable"], "min_delta": settings.severity_probable_delta},
        {"id": "major", "label": SEVERITY_LABELS["major"], "min_delta": settings.severity_major_delta},
    ]
