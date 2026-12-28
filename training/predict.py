"""Classify your own photos with a trained YOLO model (DIP-24).

usage: python predict.py <photo or folder> [--model <best.pt>] [--threshold 0.7]
"""
import argparse
from pathlib import Path

from ultralytics import YOLO

ap = argparse.ArgumentParser()
ap.add_argument("source", type=Path)
ap.add_argument("--model", default=str(Path.home() / "equipscan-data/runs/yolo_seed2/weights/best.pt"))
ap.add_argument("--threshold", type=float, default=0.7)
args = ap.parse_args()

model = YOLO(args.model)
photos = sorted(p for p in args.source.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}) \
    if args.source.is_dir() else [args.source]
for r in model.predict([str(p) for p in photos], imgsz=224, device="cpu", verbose=False, stream=True):
    top = [(r.names[i], float(r.probs.data[i])) for i in r.probs.top5[:3]]
    answer = top[0][0] if top[0][1] >= args.threshold else "unknown machine"
    print(f"{Path(r.path).name}: {answer}   (" + ", ".join(f"{n} {c:.0%}" for n, c in top) + ")")
