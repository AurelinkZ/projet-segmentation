"""
Small FastAPI backend for YOLO segmentation.

Routes:
  GET  /models                  -> list the models you can pick in the front
  POST /predict                 -> send an image, get back the segmented image + stats
  POST /video                   -> upload a video, get back an id
  GET  /video/{id}/stream       -> watch that video segmented, frame by frame (MJPEG)

Run it from the backend folder:
  uvicorn main:app --reload
"""

import base64
import time
import uuid
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from ultralytics import YOLO

BASE_DIR = Path(__file__).parent
MODELS_DIR = BASE_DIR / "models"  # put your fine-tuned .pt files here
UPLOADS_DIR = BASE_DIR / "uploads"  # uploaded videos are saved here
MODELS_DIR.mkdir(exist_ok=True)
UPLOADS_DIR.mkdir(exist_ok=True)

# Official pre-trained segmentation models (trained on COCO, 80 classes).
# Ultralytics downloads them automatically the first time we use them.
PRETRAINED = ["yolo11n-seg.pt", "yolo11s-seg.pt"]
CONF_TRESHOLD = 0.5  # Below 0.6 confidence, we ignore the detection (to reduce noise)

app = FastAPI()

# Only our Vite dev server is allowed to call the API from a browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Loading a model takes time, so we keep each one in memory after the first use.
_loaded_models: dict[str, YOLO] = {}


def get_model(name: str) -> YOLO:
    # Only accept names from our list, so nobody can load a random file path.
    if name not in list_models():
        raise HTTPException(404, f"Unknown model: {name}")
    if name not in _loaded_models:
        _loaded_models[name] = YOLO(MODELS_DIR / name)
    return _loaded_models[name]


@app.get("/models")
def list_models() -> list[str]:
    # Pre-trained models first, then every .pt file you dropped in models/.
    custom = sorted(p.name for p in MODELS_DIR.glob("*.pt") if p.name not in PRETRAINED)
    return PRETRAINED + custom


@app.post("/predict")
async def predict(file: UploadFile = File(...), model: str = Form(PRETRAINED[0])):
    # Turn the uploaded bytes into an OpenCV image (BGR numpy array).
    data = np.frombuffer(await file.read(), np.uint8)
    image = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(400, "This file is not a valid image")

    start = time.perf_counter()
    result = get_model(model)(image, conf=CONF_TRESHOLD)[
        0
    ]  # one image in -> one result out
    elapsed_ms = (time.perf_counter() - start) * 1000

    # result.plot() draws masks, boxes and labels on a copy of the image.
    _, jpg = cv2.imencode(".jpg", result.plot())

    # Build a small stats table: how many objects per class + mean confidence.
    classes = [result.names[int(c)] for c in result.boxes.cls]
    confs = result.boxes.conf.tolist()
    stats = [
        {
            "class": name,
            "count": count,
            "confidence": round(
                sum(cf for c, cf in zip(classes, confs) if c == name) / count, 2
            ),
        }
        for name, count in Counter(classes).most_common()
    ]

    return {
        "image": "data:image/jpeg;base64," + base64.b64encode(jpg).decode(),
        "stats": stats,
        "time_ms": round(elapsed_ms),
    }


@app.post("/video")
async def upload_video(file: UploadFile = File(...)):
    # Save the video on disk with a random id, the stream route reads it later.
    video_id = uuid.uuid4().hex + Path(file.filename or "").suffix
    (UPLOADS_DIR / video_id).write_bytes(await file.read())
    return {"id": video_id}


@app.get("/video/{video_id}/stream")
def stream_video(video_id: str, model: str = PRETRAINED[0]):
    path = UPLOADS_DIR / Path(video_id).name  # .name blocks "../" tricks
    if not path.exists():
        raise HTTPException(404, "Video not found")
    yolo = get_model(model)

    def frames():
        # Read the video frame by frame, segment it, and send it as a JPEG.
        # "multipart/x-mixed-replace" tells the browser to replace the image
        # each time a new one arrives, so a plain <img> tag plays it like a video.
        cap = cv2.VideoCapture(str(path))
        try:
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                annotated = yolo(frame, verbose=False, conf=CONF_TRESHOLD)[0].plot()
                _, jpg = cv2.imencode(".jpg", annotated)
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpg.tobytes() + b"\r\n"
        finally:
            cap.release()

    return StreamingResponse(
        frames(), media_type="multipart/x-mixed-replace; boundary=frame"
    )
