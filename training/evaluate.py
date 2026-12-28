"""Shared evaluation for DIP-24: metrics, confusion matrix and confidence-threshold sweep from test predictions."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support

THRESHOLDS = [0.0, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]


def bootstrap_ci(y_true, y_pred, n=2000, seed=0):
    """95% bootstrap confidence interval of accuracy on the test set."""
    rng = np.random.default_rng(seed)
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    accs = [np.mean(y_true[i] == y_pred[i]) for i in (rng.integers(0, len(y_true), len(y_true)) for _ in range(n))]
    return [float(np.percentile(accs, 2.5)), float(np.percentile(accs, 97.5))]


def report(y_true, y_pred, conf, classes, out_dir: Path, name: str, extra: dict) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    labels = list(range(len(classes)))
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    conf = np.asarray(conf)
    correct = np.asarray(y_true) == np.asarray(y_pred)
    sweep = []
    for t in THRESHOLDS:
        answered = conf >= t
        sweep.append({"threshold": t, "answered_share": float(answered.mean()),
                      "accuracy_on_answered": float(correct[answered].mean()) if answered.any() else None,
                      "wrong_names_share_of_all": float((answered & ~correct).mean())})
    res = {
        "name": name, **extra, "classes": classes, "test_images": len(y_true),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "accuracy_95ci": bootstrap_ci(y_true, y_pred),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "per_class": {c: {"precision": float(p[i]), "recall": float(r[i]), "f1": float(f[i]), "support": int(s[i])}
                      for i, c in enumerate(classes)},
        "confusion_matrix": cm.tolist(),
        "threshold_sweep": sweep,
    }
    (out_dir / f"{name}.json").write_text(json.dumps(res, indent=2))
    np.savetxt(out_dir / f"{name}_predictions.csv",
               np.column_stack([y_true, y_pred, conf]), delimiter=",", header="true,pred,confidence", fmt=["%d", "%d", "%.4f"])

    fig, ax = plt.subplots(figsize=(6, 5))
    ax.imshow(cm, cmap="Greys")
    ax.set_xticks(labels, classes, rotation=45, ha="right"); ax.set_yticks(labels, classes)
    for i in labels:
        for j in labels:
            ax.text(j, i, cm[i, j], ha="center", va="center", color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set_xlabel("Predicted"); ax.set_ylabel("True"); ax.set_title(f"{name}: confusion matrix (test)")
    fig.tight_layout(); fig.savefig(out_dir / f"{name}_confusion.png", dpi=150); plt.close(fig)
    return res
