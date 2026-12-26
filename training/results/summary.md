# DIP-24 results

| Model | Seeds | Test accuracy | Macro-averaged F1 | Training time per run |
|---|---|---|---|---|
| mobilenetv3 | 3 | 0.926 ± 0.014 | 0.924 ± 0.014 | 17.0 min |
| yolo | 3 | 0.929 ± 0.010 | 0.926 ± 0.010 | 7.5 min |

## McNemar's test, YOLO versus MobileNetV3 (same test images)

| Seed | Only YOLO correct | Only MobileNetV3 correct | p-value |
|---|---|---|---|
| 1 | 5 | 7 | 0.774 |
| 2 | 12 | 5 | 0.143 |
| 42 | 6 | 9 | 0.607 |

## mobilenetv3, seed 1: per class (test)

| Class | Precision | Recall | F1 | Images |
|---|---|---|---|---|
| bench_press | 0.91 | 0.91 | 0.91 | 33 |
| bicycle | 0.98 | 0.93 | 0.95 | 45 |
| leg_press | 0.90 | 0.97 | 0.93 | 29 |
| pec_deck | 0.92 | 0.95 | 0.93 | 37 |
| rowing | 0.97 | 0.91 | 0.94 | 33 |
| treadmill | 0.95 | 0.97 | 0.96 | 39 |

| Confidence threshold | Share answered | Accuracy on answered | Wrong names, share of all |
|---|---|---|---|
| 0.0 | 1.00 | 0.940 | 0.060 |
| 0.3 | 1.00 | 0.940 | 0.060 |
| 0.4 | 1.00 | 0.944 | 0.056 |
| 0.5 | 0.99 | 0.949 | 0.051 |
| 0.6 | 0.97 | 0.957 | 0.042 |
| 0.7 | 0.96 | 0.962 | 0.037 |
| 0.8 | 0.95 | 0.971 | 0.028 |
| 0.9 | 0.92 | 0.975 | 0.023 |

## yolo, seed 1: per class (test)

| Class | Precision | Recall | F1 | Images |
|---|---|---|---|---|
| bench_press | 0.88 | 0.88 | 0.88 | 33 |
| bicycle | 0.98 | 0.93 | 0.95 | 45 |
| leg_press | 0.93 | 0.86 | 0.89 | 29 |
| pec_deck | 0.90 | 1.00 | 0.95 | 37 |
| rowing | 0.91 | 0.94 | 0.93 | 33 |
| treadmill | 0.97 | 0.95 | 0.96 | 39 |

| Confidence threshold | Share answered | Accuracy on answered | Wrong names, share of all |
|---|---|---|---|
| 0.0 | 1.00 | 0.931 | 0.069 |
| 0.3 | 1.00 | 0.931 | 0.069 |
| 0.4 | 1.00 | 0.935 | 0.065 |
| 0.5 | 0.96 | 0.947 | 0.051 |
| 0.6 | 0.95 | 0.956 | 0.042 |
| 0.7 | 0.92 | 0.970 | 0.028 |
| 0.8 | 0.88 | 0.979 | 0.019 |
| 0.9 | 0.86 | 0.978 | 0.019 |
