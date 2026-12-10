# Thermal Hotspot Inspection

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.15-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Ultralytics](https://img.shields.io/badge/Ultralytics_YOLOv8-8.4-111F68?logo=ultralytics&logoColor=white)](https://docs.ultralytics.com/)
[![Transformers](https://img.shields.io/badge/Transformers-5.21-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/docs/transformers)
[![OpenCV](https://img.shields.io/badge/OpenCV-5.1-5C3EE8?logo=opencv&logoColor=white)](https://opencv.org/)
[![NumPy](https://img.shields.io/badge/NumPy-2.5-013243?logo=numpy&logoColor=white)](https://numpy.org/)
[![SciPy](https://img.shields.io/badge/SciPy-1.18-8CAAE6?logo=scipy&logoColor=white)](https://scipy.org/)
[![flyr](https://img.shields.io/badge/flyr-5.1-555555)](https://pypi.org/project/flyr/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.167-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)

[![Next.js](https://img.shields.io/badge/Next.js-16.5-000000?logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19.3-149ECA?logo=react&logoColor=white)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4.3-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![Run on Kaggle](https://img.shields.io/badge/Run_on-Kaggle-20BEFF?logo=kaggle&logoColor=white)](https://www.kaggle.com/code/muhammadhamzaazhar/substation-equipment-detection-with-yolo)

Finds overheating electrical equipment in images from a FLIR thermal camera.

A FLIR radiometric JPG carries two things: a temperature reading for every
thermal pixel, and an ordinary photo taken by the camera's second lens. This
project uses both. It:

1. reads the temperatures from the file
2. finds abnormally hot regions (hotspots)
3. lines the thermal image up with the photo
4. detects substation equipment in the photo with a YOLOv8 model trained for this project
5. reports which piece of equipment each hotspot sits on

You can use it from the command line or through a web app: upload an image and
see the hotspots and equipment on the photo, with the temperature under your
cursor.

<p align="center">
  <img width="857" height="439" alt="image" src="https://github.com/user-attachments/assets/ba423000-d9f8-4977-9d72-78f6316e1c65" />
</p>

## Camera: FLIR C5

The project is built around the [FLIR C5](https://www.flir.com/products/c5/),
a pocket-sized thermal camera. Every JPG it saves is radiometric: next to the
picture it stores the temperature of each pixel of its 160 × 120 thermal
sensor, plus a photo from its second, ordinary lens. The pipeline reads both
straight from the file.

Images reach this project through FLIR Ignite Sync, which copies them from the
camera into a folder that `backend/watch.py` watches. You can also upload them
by hand in the web app. The code was developed and tested with C5 images. Other
FLIR cameras that save radiometric JPGs may work, but they haven't been tried.

<p align="center">
  <img src="docs/flir-c5.svg" width="520" alt="Illustration of the FLIR C5 thermal camera, front with a thermal image on screen and back with its two lenses" />
</p>

## Repository layout

```
backend/    Python: the pipeline, command-line tools, the web API, model training data prep
frontend/   Next.js web app that talks to the backend API
docs/       images used in this README
```

Each folder has its own README with full details:

- [backend/README.md](backend/README.md): pipeline, detectors, command-line tools, API, settings
- [frontend/README.md](frontend/README.md): web app, configuration, deployment

## Model and dataset

The trained weights and the dataset are too large for git. They are on Kaggle:

- **Training notebook and trained weights:**
  [Substation Equipment Detection with YOLO](https://www.kaggle.com/code/muhammadhamzaazhar/substation-equipment-detection-with-yolo).
  Download `substation_yolov8m_1280_best.pt` from the notebook's Output tab into
  `backend/models/yolov8/`. The app needs this file.
- **Dataset:**
  [substation-equipment-dataset-yolo](https://www.kaggle.com/datasets/muhammadhamzaazhar/substation-equipment-dataset-yolo).
  Only needed to retrain the model. It is a YOLO-format version of the
  15-class substation dataset on Zenodo
  ([10.5281/zenodo.7884270](https://doi.org/10.5281/zenodo.7884270), CC BY 4.0).

The model is YOLOv8m trained at 1280 px. It detects 15 classes, including
disconnect switches, breakers, insulators, lightning arresters, reclosers and
transformers. On the held-out test set it scores 0.72 mAP50 and 0.47 mAP50-95.

## Quick start

Requirements: Python 3.12, Node.js 20 or newer.

**Backend** (Git Bash, from the project root):

```bash
cd backend
python -m venv venv
venv/Scripts/python.exe -m pip install -r requirements.txt
cp .env.example .env
# put substation_yolov8m_1280_best.pt in models/yolov8/ first
venv/Scripts/python.exe -m api
```

The API runs at http://127.0.0.1:8000. It is ready once it prints
`Uvicorn running on ...`.

**Frontend** (second terminal):

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open http://localhost:3000 and upload a radiometric JPG straight from the camera.

Outdoor shots usually find no hotspots with the default **Adaptive** detector,
because the cold sky skews its statistics. Switch to **Simple** and set a
threshold (around 40 °C) in the app, or set `DEFAULT_DETECTOR=simple` in
`backend/.env`.

## Command-line tools

From `backend/`, with the venv's Python:

```bash
python watch.py                    # watch the FLIR Ignite Sync folder and process new images
python watch.py --image FLIR0150.jpg --detector simple
python equipment_detect.py         # detect equipment in every image in the sync folder
```

See [backend/README.md](backend/README.md) for every option.
