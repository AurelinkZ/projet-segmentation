# YOLO Segmentation Web App

A small full-stack web app for **instance segmentation** with YOLO.
Upload an **image** or a **video** and see the segmentation result live in your browser.

The project uses **transfer learning**: we start from a YOLO11 segmentation model pre-trained on COCO (80 classes) and fine-tune it on a custom dataset ([Car Parts Segmentation](https://docs.ultralytics.com/datasets/segment/carparts-seg/), 23 classes, from Roboflow). Every model you train shows up in the app automatically.

## Results

**Fine-tuned model** (`carparts-seg.pt`): it finds each part of the car (wheels, doors, bumper, lights, windshield), with a stats table per class:

![Car parts segmentation](result_segmentation/result_car_part_supra.png)

**Fine-tuned model on Zelda** (`zeldaoot-seg.pt`): trained on frames of *Ocarina of Time* gameplay that I annotated myself on Roboflow ([dataset](https://universe.roboflow.com/aurelien-1obgh/zelda-oot-remake-segmentation/dataset/1), 6 classes: `Fairy`, `Heart`, `Link Adult`, `Link Young`, `Map`, `Shield`, 158 images). It starts from `yolo11s-seg.pt` and was trained for 80 epochs (mask mAP50 = 0.56). It finds Link, his shield, the fairy and the HUD elements (hearts, map):

![Zelda segmentation](result_segmentation/zelda_seg_result.png)

**Pre-trained COCO model** (`yolo11n-seg.pt`): segmentation of a dog on an image:

![Dog segmentation](result_segmentation/dog_segmentation.png)

And on a video, streamed frame by frame:

![Dog video segmentation](result_segmentation/dog_video_segmentation.gif)

## Features

- Pick a model: pre-trained YOLO11 (`n` / `s`) or your own fine-tuned models
- **Image**: segmented image + table with the number of objects and mean confidence per class + inference time
- **Video**: the video is segmented frame by frame and streamed live (MJPEG)
- **Training script** to fine-tune YOLO on any dataset annotated with polygons

## Stack

| Part     | Tech                                         |
|----------|----------------------------------------------|
| Model    | YOLO11-seg (Ultralytics), PyTorch, OpenCV    |
| Backend  | FastAPI, CORS                                |
| Frontend | React + TypeScript, Vite, Tailwind CSS, Axios |

## Project structure

```
backend/
├── main.py      # API: list models, segment images, stream videos
├── train.py     # fine-tune a YOLO model on a custom dataset
├── models/      # .pt files (pre-trained + your own)
└── uploads/     # uploaded videos
frontend/
└── src/App.tsx  # the whole web page
result_segmentation/  # screenshots and GIF of the results
```

## How it works

1. The front asks the backend for the list of models (`GET /models`).
2. **Image**: it is sent to `POST /predict`. The backend runs YOLO, draws the masks, and sends back the image (base64) and the stats.
3. **Video**: it is uploaded with `POST /video`, then the page opens `GET /video/{id}/stream`. The backend reads the video, segments each frame, and sends it as a JPEG in a `multipart/x-mixed-replace` stream: the browser replaces the image each time a new frame arrives, so a simple `<img>` tag plays it like a video.
4. Vite proxies every `/api/*` call to the backend on port 8000.

## Getting started

**Backend** (Python 3.10+)

```bash
python -m venv .venv
source .venv/bin/activate
pip install fastapi uvicorn python-multipart ultralytics
cd backend
uvicorn main:app --reload
```

The pre-trained models (`yolo11n-seg.pt`, `yolo11s-seg.pt`) are downloaded automatically the first time you use them.

**Frontend** (Node 20+)

```bash
cd frontend
npm install
npm run dev
```

Then open <http://localhost:5173>.

## Fine-tuning your own model

`train.py` loads a pre-trained model and trains it on your dataset. Only the classes change; the network already knows how to see shapes and edges, so training is fast and needs few images.

The easiest way is **Google Colab** with a free GPU (Runtime → T4 GPU):

```bash
!pip install -q ultralytics
!python train.py --epochs 30                      # car parts dataset (downloaded automatically)
!python train.py --data my_dataset/data.yaml --name my-model --epochs 50   # your own dataset
```

Then copy the output file (`models/<name>.pt`) into `backend/models/`: it appears in the model list of the app.

**Using your own data**: annotate your images with **polygons** (not just boxes) on [Roboflow](https://roboflow.com) (the *Smart Polygon* tool helps a lot), and export the dataset in **YOLOv11** format. Training curves, confusion matrix and sample predictions are saved in `runs/segment/<name>/`.

| Option     | Default            | Meaning                         |
|------------|--------------------|---------------------------------|
| `--data`   | `carparts-seg.yaml`| dataset description file        |
| `--base`   | `yolo11n-seg.pt`   | pre-trained model to start from |
| `--epochs` | `30`               | number of training passes       |
| `--imgsz`  | `640`              | training image size             |
| `--name`   | `carparts-seg`     | name of the output model        |
