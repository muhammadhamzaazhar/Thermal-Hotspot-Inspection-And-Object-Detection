# Hotspot Inspection - Web App

Upload a FLIR radiometric JPG and the backend pipeline runs on it: read the
temperature data, find hotspots, align the thermal image to the photo, detect
equipment with the trained YOLOv8 model, and match hotspots to equipment. Each
stage reports its progress live while it runs.

The browser never talks to the Python API directly. It calls this app's own
`/api/*` routes, which forward to the backend at `API_URL`. That keeps the backend
address out of the browser bundle and lets you change it without rebuilding.

## Run locally

Start the backend first (from `backend/`):

```powershell
venv\Scripts\python.exe -m api
```

Then the frontend (from `frontend/`):

```powershell
npm install
npm run dev
```

Open http://localhost:3000.

## Configuration

Copy `.env.example` to `.env` and adjust.

| Variable | Read at | Purpose |
| --- | --- | --- |
| `API_URL` | runtime | Address of the Python API, e.g. `http://127.0.0.1:8000` |
| `API_TIMEOUT_MS` | runtime | Longest time one request to the API may take |
| `NEXT_PUBLIC_APP_NAME` | build | Name in the header and browser tab |
| `NEXT_PUBLIC_APP_DESCRIPTION` | build | Page description |
| `NEXT_PUBLIC_HEALTH_POLL_MS` | build | How often the header checks that the API is up |

`NEXT_PUBLIC_*` values are baked in by `npm run build`; set them before building.

Everything about the pipeline (detectors and their settings, stage names,
upload limits, severity bands, model confidence) comes from the backend's
`/config` endpoint and its own `backend/.env`, so the frontend needs no changes
when those change.

## Deploy

```powershell
npm run build
npm run start
```

Set `API_URL` on the server to wherever the backend runs. If a reverse proxy sits
in front, turn off response buffering for `/api/inspect` so progress updates
arrive live (the app already sends `X-Accel-Buffering: no` for nginx).

## Layout

```
src/app/                  page, layout, theme, and the /api proxy routes
src/components/           Workspace (page shell), viewer, results, upload, pipeline, session, ui
src/hooks/                backend status/config, detector settings, inspection session
src/lib/                  API client, env access, types, formatting, geometry
```
