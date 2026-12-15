# Shape matching in 2.0.0

The 13 December 2026 comparison used 42 new examples with 15 positives. V2 detected seven positives with one false alarm, compared with five true detections under V1. This led to using V2 with DTW for the historical shape search. The newer workspace has a [separate engine profile](engine-v3.1.md).

Read each sample separately. Calibration, regression and new examples have different roles. Compare classification against visual labels before examining the closing price 14 days later. The archived timings depend on the machine and window mix.

## Recognition with DTW

| Sample | Positive / Negative | TP / FP / FN / TN v1 | TP / FP / FN / TN v2 | F1 v1 → v2 |
|---|---:|---:|---:|---:|
| 2022–2024, calibration | 8 / 15 | 4 / 0 / 4 / 15 | 7 / 0 / 1 / 15 | 66.67% → 93.33% |
| 2025, regression | 4 / 13 | 1 / 0 / 3 / 13 | 1 / 0 / 3 / 13 | 40.00% → 40.00% |
| 2026, New sample | 15 / 27 | 5 / 2 / 10 / 25 | 7 / 1 / 8 / 26 | 45.45% → 60.87% |

## Fourteen-day directional outcomes

| Period and strategy | Correct / evaluated v1 | Correct / evaluated v2 |
|---|---:|---:|
| 2022–2025 Double Top / Bottom | 6/19 (31.58%) | 3/13 (23.08%) |
| 2022–2025 Head & Shoulders / Inverse | 1/1 | 4/4 |
| 2022–2025 T39 custom example | 208/414 (50.24%) | 208/414 (50.24%) |
| 2026 Double Top / Bottom | 2/6 | 1/6 |
| 2026 Head & Shoulders / Inverse | 1/1 | 2/2 |

## Historical timings

| Version and Method | Valid windows | p50 | p95 | Timeout |
|---|---:|---:|---:|---:|
| v1 MAE | 14,440 | 107 ms | 186 ms | 0 |
| v1 DTW | 14,440 | 246 ms | 348 ms | 0 |
| v2 MAE | 37,440 | 114 ms | 202 ms | 0 |
| v2 DTW | 37,440 | 415 ms | 600 ms | 0 |

## Reproduction

```bash
uv run --locked python -m pytest -q
MATCHING_ENGINE_VERSION=1.0.0 uv run --locked python -m pytest -q
uv run --locked python -m pytest -q -s -m live -k t40
MATCHING_ENGINE_VERSION=1.0.0 uv run --locked python -m pytest -q -s -m live -k 't35 or t39'
MATCHING_ENGINE_VERSION=2.0.0 uv run --locked python -m pytest -q -s -m live -k 't35 or t39'
MATCHING_ENGINE_VERSION=1.0.0 uv run --locked python -m pytest -q -s -m performance -k t36
MATCHING_ENGINE_VERSION=2.0.0 uv run --locked python -m pytest -q -s -m performance -k t36
```

## Related files

[api.md](api.md) · [engine-v2-results.csv](engine-v2-results.csv) · [validation.md](validation.md) · [blind-review.md](blind-review.md) · [labels_2026.json](../apps/api/tests/labels_2026.json) · [Project guide](../README.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/docs/engine-v2.md)
