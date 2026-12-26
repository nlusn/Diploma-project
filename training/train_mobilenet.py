"""Train and test the MobileNetV3 baseline (DIP-24) with the same split, image size, epochs and augmentation as YOLO.

usage: python train_mobilenet.py --data <prepared folder> --runs <runs folder> [--epochs 30] [--seed 42]
"""
import argparse
import random
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader
from torchvision import datasets, models, transforms

from evaluate import report

ap = argparse.ArgumentParser()
ap.add_argument("--data", type=Path, required=True)
ap.add_argument("--runs", type=Path, required=True)
ap.add_argument("--epochs", type=int, default=30)
ap.add_argument("--seed", type=int, default=42)
ap.add_argument("--results", type=Path, default=Path(__file__).parent / "results")
args = ap.parse_args()

random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed)
torch.use_deterministic_algorithms(True, warn_only=True)

norm = transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
train_tf = transforms.Compose([
    transforms.RandomResizedCrop(224, scale=(0.5, 1.0)), transforms.RandomHorizontalFlip(0.5),
    transforms.ColorJitter(brightness=0.4, saturation=0.7, hue=0.015), transforms.ToTensor(), norm])
eval_tf = transforms.Compose([transforms.Resize(224), transforms.CenterCrop(224), transforms.ToTensor(), norm])

train_ds = datasets.ImageFolder(args.data / "train", train_tf)
val_ds = datasets.ImageFolder(args.data / "val", eval_tf)
test_ds = datasets.ImageFolder(args.data / "test", eval_tf)
classes = train_ds.classes
g = torch.Generator().manual_seed(args.seed)
train_dl = DataLoader(train_ds, batch_size=32, shuffle=True, num_workers=8, generator=g)
val_dl = DataLoader(val_ds, batch_size=64, num_workers=8)
test_dl = DataLoader(test_ds, batch_size=64, num_workers=8)

model = models.mobilenet_v3_large(weights=models.MobileNet_V3_Large_Weights.IMAGENET1K_V2)   # ImageNet-pretrained
model.classifier[3] = nn.Linear(model.classifier[3].in_features, len(classes))
opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.epochs)
loss_fn = nn.CrossEntropyLoss()


def predict(dl):
    model.eval()
    ys, ps, cs = [], [], []
    with torch.no_grad():
        for x, y in dl:
            prob = model(x).softmax(1)
            c, p = prob.max(1)
            ys += y.tolist(); ps += p.tolist(); cs += c.tolist()
    return ys, ps, cs


name = f"mobilenetv3_seed{args.seed}"
out = args.runs / name
out.mkdir(parents=True, exist_ok=True)
best_acc, start = -1.0, time.time()
for epoch in range(args.epochs):
    model.train()
    for x, y in train_dl:
        opt.zero_grad()
        loss_fn(model(x), y).backward()
        opt.step()
    sched.step()
    ys, ps, _ = predict(val_dl)
    acc = float(np.mean(np.array(ys) == np.array(ps)))
    print(f"epoch {epoch + 1}/{args.epochs} val top-1 {acc:.3f}", flush=True)
    if acc > best_acc:                       # keep the best epoch by validation accuracy, as YOLO does
        best_acc = acc
        torch.save(model.state_dict(), out / "best.pt")
train_time = time.time() - start

model.load_state_dict(torch.load(out / "best.pt"))
y_true, y_pred, conf = predict(test_dl)         # the test split is used once, here
res = report(y_true, y_pred, conf, classes, args.results, name,
             {"model": "mobilenet_v3_large (ImageNet1K_V2)", "seed": args.seed, "epochs": args.epochs,
              "image_size": 224, "best_val_top1": best_acc, "train_time_s": round(train_time, 1)})
print(f"{name}: test accuracy {res['accuracy']:.3f}, macro F1 {res['macro_f1']:.3f}, train {train_time/60:.1f} min")
