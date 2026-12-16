"""
Fine-tune a YOLO segmentation model on a custom dataset.

Fastest way: run it on Google Colab with a free GPU.
  1. Runtime > Change runtime type > T4 GPU
  2. Upload this file (folder icon on the left), then in a cell:
       !pip install -q ultralytics
       !python train.py --epochs 30
  3. Download the printed .pt file and drop it in backend/models/.
     It shows up in the model list of the website right away.

Dataset:
  By default we use "carparts-seg" (car parts, 23 classes, from Roboflow).
  Ultralytics downloads it by itself, no account needed.
  To use another Roboflow dataset: export it in "YOLOv11" format, unzip it,
  and pass its data.yaml:  python train.py --data path/to/data.yaml --name my-model
  (For segmentation the labels must be polygons, not just boxes.)
"""
import argparse
import shutil
from pathlib import Path

from ultralytics import YOLO

parser = argparse.ArgumentParser()
parser.add_argument("--data", default="carparts-seg.yaml", help="dataset yaml file")
parser.add_argument("--base", default="yolo11n-seg.pt", help="pre-trained model to start from")
parser.add_argument("--epochs", type=int, default=30)
parser.add_argument("--imgsz", type=int, default=640)
parser.add_argument("--name", default="carparts-seg", help="name of the output model")
args = parser.parse_args()

# Start from a model that already knows how to segment (trained on COCO),
# it only has to learn our new classes: much faster than training from zero.
model = YOLO(args.base)
model.train(data=args.data, epochs=args.epochs, imgsz=args.imgsz, name=args.name)

# Ultralytics keeps the best epoch in runs/segment/<name>/weights/best.pt.
# We copy it next to this script with a clear name.
best = Path(model.trainer.save_dir) / "weights" / "best.pt"
out = Path(__file__).parent / "models" / f"{args.name}.pt"
out.parent.mkdir(exist_ok=True)
shutil.copy(best, out)
print(f"\nDone! Your model is here: {out}")
