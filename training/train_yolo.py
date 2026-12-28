"""Train and test a YOLO classification model (DIP-24). Weights stay in --runs, outside the repository.

usage: python train_yolo.py --data <prepared folder> --runs <runs folder> [--epochs 30] [--seed 42] [--model yolov8n-cls.pt]
"""
import argparse
import time
from pathlib import Path

from ultralytics import YOLO

from evaluate import report

ap = argparse.ArgumentParser()
ap.add_argument("--data", type=Path, required=True)
ap.add_argument("--runs", type=Path, required=True)
ap.add_argument("--epochs", type=int, default=30)
ap.add_argument("--seed", type=int, default=42)
ap.add_argument("--model", default="yolov8n-cls.pt")
ap.add_argument("--results", type=Path, default=Path(__file__).parent / "results")
args = ap.parse_args()

name = f"yolo_seed{args.seed}"
start = time.time()
model = YOLO(args.model)                    # ImageNet-pretrained weights
model.train(data=str(args.data), epochs=args.epochs, imgsz=224, batch=32, device="cpu", workers=8,
            seed=args.seed, deterministic=True, project=str(args.runs), name=name, exist_ok=True,
            # same augmentation as the MobileNetV3 baseline: crop scale 0.5-1, horizontal flip, colour jitter
            scale=0.5, fliplr=0.5, hsv_h=0.015, hsv_s=0.7, hsv_v=0.4, auto_augment=None, erasing=0.0,
            patience=args.epochs, plots=False, verbose=False)
train_time = time.time() - start

best = YOLO(args.runs / name / "weights" / "best.pt")   # best epoch by validation top-1 accuracy
classes = [best.names[i] for i in range(len(best.names))]
test_dir = args.data / "test"
y_true, y_pred, conf = [], [], []
for ci, c in enumerate(classes):
    files = sorted((test_dir / c).glob("*.jpg"))
    for r in best.predict([str(f) for f in files], imgsz=224, device="cpu", verbose=False, stream=True):
        y_true.append(ci); y_pred.append(int(r.probs.top1)); conf.append(float(r.probs.top1conf))

res = report(y_true, y_pred, conf, classes, args.results, name,
             {"model": args.model, "seed": args.seed, "epochs": args.epochs, "image_size": 224,
              "train_time_s": round(train_time, 1)})
print(f"{name}: test accuracy {res['accuracy']:.3f}, macro F1 {res['macro_f1']:.3f}, train {train_time/60:.1f} min")
