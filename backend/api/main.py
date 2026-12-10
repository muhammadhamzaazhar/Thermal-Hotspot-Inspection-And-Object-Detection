import json
import os
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from api import catalog
from api.equipment import EquipmentDetector
from api.matching import severity_bands
from api.pipeline import STAGES, Inspection
from api.settings import get_settings

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    detector = EquipmentDetector(settings)
    detector.warm_up()
    app.state.equipment = detector
    yield


app = FastAPI(lifespan=lifespan)

if settings.cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/config")
def config(request: Request) -> dict:
    return {
        "stages": STAGES,
        "detectors": catalog.catalog(),
        "default_detector": settings.default_detector,
        "equipment": request.app.state.equipment.describe(),
        "upload": {"max_mb": settings.max_upload_mb, "extensions": settings.upload_extensions},
        "severity": severity_bands(settings),
        "match_min_overlap": settings.match_min_overlap,
    }


@app.post("/inspect")
def inspect_upload(
    request: Request,
    file: UploadFile = File(...),
    detector: str = Form(""),
    params: str = Form("{}"),
) -> StreamingResponse:
    name = detector or settings.default_detector
    filename = Path(file.filename or "upload").name
    suffix = Path(filename).suffix.lower()
    if suffix not in settings.upload_extensions:
        raise HTTPException(415, f"Only {', '.join(settings.upload_extensions)} files are accepted.")

    try:
        parsed = catalog.parse_params(name, json.loads(params or "{}"))
    except ValueError as error:
        raise HTTPException(422, str(error)) from None

    data = file.file.read(settings.max_upload_bytes + 1)
    if not data:
        raise HTTPException(422, "The file is empty.")
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(413, f"The file is larger than {settings.max_upload_mb:g} MB.")

    handle = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
    handle.write(data)
    handle.close()
    inspection = Inspection(
        Path(handle.name), filename, name, parsed, settings, request.app.state.equipment
    )

    def stream():
        try:
            for event in inspection.events():
                yield json.dumps(event) + "\n"
        finally:
            os.unlink(handle.name)

    return StreamingResponse(
        stream(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store, no-transform", "X-Accel-Buffering": "no"},
    )
