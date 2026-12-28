"""Audit, clean, de-duplicate and split an image-classification dataset (DIP-24).

Input: a folder whose sub-folders are class names (any depth, e.g. data/train/<class>, data/test/<class>).
Images of the same class name are merged and re-split, so the original split is not trusted.

Output (outside the repository):
  <out>/{train,val,test}/<class>/<file>.jpg   RGB JPEG copies
  <out>/manifest.csv                          one row per kept image: split, class, source path, hash
  <out>/audit.json                            counts per class and per removal reason

usage: python prepare_data.py --src <raw folder> --out <prepared folder> [--min-side 128] [--seed 42]
"""
import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import imagehash
from PIL import Image, UnidentifiedImageError

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
SPLITS = (("train", 0.70), ("val", 0.15), ("test", 0.15))
HASH_DISTANCE = 4          # perceptual-hash Hamming distance treated as a near-duplicate


def class_of(path: Path, src: Path) -> str:
    return path.parent.name.strip().lower().replace(" ", "_").replace("-", "_")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--min-side", type=int, default=128)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    removed = Counter()
    kept = defaultdict(list)            # class -> [(path, hash)]
    seen = []                           # (hash, class, path) of every kept image, for near-duplicate search
    files = sorted(p for p in args.src.rglob("*") if p.suffix.lower() in IMAGE_EXT and p.is_file() and not p.is_symlink())
    for path in files:
        label = class_of(path, args.src)
        try:
            with Image.open(path) as img:
                img.load()
                if min(img.size) < args.min_side:
                    removed["too_small"] += 1
                    continue
                h = imagehash.phash(img.convert("RGB"))
        except (UnidentifiedImageError, OSError, ValueError):
            removed["unreadable"] += 1
            continue
        dup = next(((c, p) for hh, c, p in seen if h - hh <= HASH_DISTANCE), None)
        if dup:
            removed["near_duplicate" if dup[0] == label else "near_duplicate_other_class"] += 1
            continue
        seen.append((h, label, path))
        kept[label].append((path, str(h)))

    rng = random.Random(args.seed)
    rows, per_split = [], defaultdict(Counter)
    for label in sorted(kept):
        items = sorted(kept[label])
        rng.shuffle(items)
        n = len(items)
        n_train, n_val = round(n * SPLITS[0][1]), round(n * SPLITS[1][1])
        bounds = {"train": items[:n_train], "val": items[n_train:n_train + n_val], "test": items[n_train + n_val:]}
        for split, chunk in bounds.items():
            for i, (path, h) in enumerate(chunk):
                dst = args.out / split / label / f"{label}_{i:04d}.jpg"
                dst.parent.mkdir(parents=True, exist_ok=True)
                with Image.open(path) as img:
                    img.convert("RGB").save(dst, "JPEG", quality=92)
                rows.append({"split": split, "class": label, "file": str(dst.relative_to(args.out)),
                             "source": str(path.relative_to(args.src)), "phash": h})
                per_split[split][label] += 1

    with open(args.out / "manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["split", "class", "file", "source", "phash"])
        w.writeheader()
        w.writerows(rows)
    audit = {"source": str(args.src), "seed": args.seed, "min_side": args.min_side, "hash_distance": HASH_DISTANCE,
             "files_found": len(files), "removed": dict(removed), "kept": sum(len(v) for v in kept.values()),
             "per_split": {s: dict(sorted(c.items())) for s, c in per_split.items()}}
    (args.out / "audit.json").write_text(json.dumps(audit, indent=2))
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
