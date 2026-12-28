"""Summarise DIP-24 runs: mean and standard deviation across seeds, and McNemar's test YOLO versus MobileNetV3.

usage: python summarize.py [--results results]   -> writes results/summary.md
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

ap = argparse.ArgumentParser()
ap.add_argument("--results", type=Path, default=Path(__file__).parent / "results")
args = ap.parse_args()

runs = defaultdict(dict)
for f in sorted(args.results.glob("*_seed*.json")):
    r = json.loads(f.read_text())
    runs[r["name"].split("_seed")[0]][r["seed"]] = r

lines = ["# DIP-24 results", "", "| Model | Seeds | Test accuracy | Macro-averaged F1 | Training time per run |", "|---|---|---|---|---|"]
for model, by_seed in runs.items():
    acc = [r["accuracy"] for r in by_seed.values()]; f1 = [r["macro_f1"] for r in by_seed.values()]
    t = [r["train_time_s"] / 60 for r in by_seed.values()]
    lines.append(f"| {model} | {len(acc)} | {np.mean(acc):.3f} ± {np.std(acc):.3f} | {np.mean(f1):.3f} ± {np.std(f1):.3f} | {np.mean(t):.1f} min |")

if "yolo" in runs and "mobilenetv3" in runs:
    lines += ["", "## McNemar's test, YOLO versus MobileNetV3 (same test images)", "",
              "| Seed | Only YOLO correct | Only MobileNetV3 correct | p-value |", "|---|---|---|---|"]
    for seed in sorted(set(runs["yolo"]) & set(runs["mobilenetv3"])):
        a = np.loadtxt(args.results / f"yolo_seed{seed}_predictions.csv", delimiter=",")
        b = np.loadtxt(args.results / f"mobilenetv3_seed{seed}_predictions.csv", delimiter=",")
        assert (a[:, 0] == b[:, 0]).all(), "test images are not in the same order"
        ya, yb = a[:, 0] == a[:, 1], b[:, 0] == b[:, 1]
        n10, n01 = int((ya & ~yb).sum()), int((~ya & yb).sum())
        p = binomtest(n10, n10 + n01, 0.5).pvalue if n10 + n01 else 1.0
        lines.append(f"| {seed} | {n10} | {n01} | {p:.3f} |")

for model, by_seed in runs.items():
    r = by_seed[min(by_seed)]
    lines += ["", f"## {model}, seed {r['seed']}: per class (test)", "", "| Class | Precision | Recall | F1 | Images |", "|---|---|---|---|---|"]
    for c, m in r["per_class"].items():
        lines.append(f"| {c} | {m['precision']:.2f} | {m['recall']:.2f} | {m['f1']:.2f} | {m['support']} |")
    lines += ["", "| Confidence threshold | Share answered | Accuracy on answered | Wrong names, share of all |", "|---|---|---|---|"]
    for s in r["threshold_sweep"]:
        acc = "–" if s["accuracy_on_answered"] is None else f"{s['accuracy_on_answered']:.3f}"
        lines.append(f"| {s['threshold']:.1f} | {s['answered_share']:.2f} | {acc} | {s['wrong_names_share_of_all']:.3f} |")

(args.results / "summary.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
