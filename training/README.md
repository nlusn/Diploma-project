# training

Scripts that prepare data, train and evaluate the recognition model (YouTrack task DIP-24):
YOLO classification, with MobileNetV3 as the baseline on the same split. Owner: Sagi.

## First baseline: public 6-class dataset

**Dataset.** [Gym-Equipment-Classifier](https://github.com/siddharthkhincha/Gym-Equipment-Classifier)
(MIT licence for the repository; the images were collected from the web by its author, so their copyright stays
with the original sources and they are not stored in this repository). 1,482 images, 6 classes: bench press,
bicycle, leg press, pec deck, rowing, treadmill.

**Cleaning** (`prepare_data.py`, result in `results/data_audit_gym6.json`): the author's train/test split was
merged and re-split. 34 images smaller than 128 pixels on the short side and 24 near-duplicates
(perceptual hash, Hamming distance ≤ 4, also across classes and splits) were removed. 1,424 images kept,
split 70 / 15 / 15 per class with seed 42: 995 training, 213 validation, 216 test.

**Training.** Both models start from ImageNet weights, image size 224, 30 epochs, batch 32, CPU only,
the same augmentation (random crop scale 0.5–1, horizontal flip, colour jitter), and the best epoch chosen
on the validation split. The test split is used once per run. Three seeds per model: 1, 2, 42.

| Model | Parameters | Test accuracy | Macro-averaged F1 | Training time per run |
|---|---|---|---|---|
| YOLOv8n classification | 1.4 million | 0.929 ± 0.010 | 0.926 ± 0.010 | 7.5 min |
| MobileNetV3-Large (baseline) | 4.2 million | 0.926 ± 0.014 | 0.924 ± 0.014 | 17.0 min |

Mean ± standard deviation over 3 seeds, 216 test images. McNemar's test finds no significant difference
between the models on any seed (p = 0.77, 0.14, 0.61). YOLO reaches the same accuracy in less than half
the training time with a third of the parameters, so it stays the main model, as planned in README 5.1.

Most frequent errors (YOLO, seed 1): leg press confused with bench press and rowing, bench press confused
with pec deck. Full per-class results, confusion matrices and the confidence-threshold table are in
`results/summary.md` and `results/*_confusion.png`.

## Limitations of this baseline

- Only 6 classes, and only leg press and pec deck are on the planned list of about 12 machines.
- The test images come from the same web source as the training images, not from real gyms, so these
  numbers are an upper bound. The real-gym test set (README 9.1) is still to be collected.
- There are no out-of-list photos yet, so the wrong-name rate of the "unknown machine" answer cannot be measured.
- The confidence-threshold table in `results/summary.md` is computed on the test split and is descriptive only;
  the final threshold will be chosen on the validation split.

## How to run

```bash
python3 -m venv .venv
.venv/bin/pip install --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 torchvision==0.21.0
.venv/bin/pip install ultralytics==8.3.75 scikit-learn==1.6.1 ImageHash==4.3.1
.venv/bin/python prepare_data.py --src <raw images> --out <prepared folder> --min-side 128 --seed 42
.venv/bin/python train_yolo.py --data <prepared folder> --runs <runs folder> --epochs 30 --seed 42
.venv/bin/python train_mobilenet.py --data <prepared folder> --runs <runs folder> --epochs 30 --seed 42
.venv/bin/python summarize.py
```

Environment of the reported runs: Python 3.13.5, torch 2.6.0 (CPU), torchvision 0.21.0, ultralytics 8.3.75,
scikit-learn 1.6.1, scipy 1.18.1, Intel Core 5 210H, 12 threads. Weights and logs are not committed (`.gitignore`).
