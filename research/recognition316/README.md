# SOL/USD recognition audit · 3.1.5 versus 3.1.6-rc

The 60-chart pilot contained 34 positive judgments. The candidate recovered one additional positive and added four false alarms. Pooled F1 fell from 58.82% to 57.14%. Keep 3.1.5 as the application default. The original pilot used one AI reviewer. Read the [subsequent two-reviewer audit](zones/README.md) separately.

Follow the [protocol](PROTOCOL.md), [engine trace](ENGINE.md), [per-pattern results](RESULTS.md) and [chronological replay](SIMULATION.md). The ablation table isolates feature choices on its own development sample. Raising sensitivity without preserving precision can reduce F1. Arrows show the baseline followed by the candidate.

## Results by panel

| Sample | Valid | TP | FP | FN | Precision % | Recall % | F1 % |
|---|---:|---:|---:|---:|---:|---:|---:|
| New SOL, Random | 21 | 11 → 12 | 2 → 3 | 10 → 9 | 84.62 → 80.00 | 52.38 → 57.14 | 64.71 → 66.67 |
| New SOL, Consecutive November days | 13 | 4 → 4 | 0 → 3 | 9 → 9 | 100 → 57.14 | 30.77 → 30.77 | 47.06 → 40.00 |
| **New SOL, Combined** | **34** | **15 → 16** | **2 → 6** | **19 → 18** | **88.24 → 72.73** | **44.12 → 47.06** | **58.82 → 57.14** |
| T35 SOL, four reversals Selected | 12 | 1 → 6 | 0 → 4 | 11 → 6 | 100 → 60.00 | 8.33 → 50.00 | 15.38 → 54.55 |
| T40 SOL, four reversals Selected | 15 | 2 → 6 | 1 → 12 | 13 → 9 | 66.67 → 33.33 | 13.33 → 40.00 | 22.22 → 36.36 |
| T41 SOL, four reversals | 28 | 11 → 18 | 2 → 34 | 17 → 10 | 84.62 → 34.62 | 39.29 → 64.29 | 53.66 → 45.00 |
| Panel 315 Selected, cross-asset | 114 | 94 → 102 | 7 → 9 | 20 → 12 | 93.07 → 91.89 | 82.46 → 89.47 | 87.44 → 90.67 |
| Panel 315 Random, cross-asset | 16 | 7 → 9 | 1 → 7 | 9 → 7 | 87.50 → 56.25 | 43.75 → 56.25 | 58.33 → 56.25 |
| 2026 cross-asset, 38 bars entirely in 2026 | 174 | 127 → 140 | 20 → 34 | 47 → 34 | 86.39 → 80.46 | 72.99 → 80.46 | 79.13 → 80.46 |

## Alternative candidate definitions

| Method | TP | FP | FN | Precision % | Recall % | F1 % |
|---|---:|---:|---:|---:|---:|---:|
| 3.1.5 DTW banded at 75 / 80 / 85 / 90 | 57 | 9 | 22 | 86.36 | 72.15 | 78.62 |
| Pivot, relaxed proportions | 69 | 62 | 10 | 52.67 | 87.34 | 65.71 |
| Geometry and blend, threshold 10 | 36 | 9 | 43 | 80.00 | 45.57 | 58.06 |
| Geometry and blend, threshold 15 | 60 | 21 | 19 | 74.07 | 75.95 | 75.00 |
| Geometry and blend, threshold 20 to 120 | 63 | 25 | 16 | 71.59 | 79.75 | 75.45 |
| Geometry and ATR, threshold 120 | 63 | 24 | 16 | 72.41 | 79.75 | 75.90 |
| Geometry and DTW unconstrained 85 | 63 | 25 | 16 | 71.59 | 79.75 | 75.45 |
| Geometry and DTW with band 3 at 85 | 61 | 24 | 18 | 71.76 | 77.22 | 74.39 |
| Geometry and eight banded templates at 85 | 62 | 25 | 17 | 71.26 | 78.48 | 74.70 |

## Related files

[zones guide](zones/README.md) · [RESULTS.md](RESULTS.md) · [ENGINE.md](ENGINE.md) · [t41.md](t41.md) · [SOURCES.md](SOURCES.md) · [PROTOCOL.md](PROTOCOL.md) · [blind guide](blind/README.md) · [recognition316](../../apps/api/recognition316) · [errors315.csv](errors315.csv) · [reversals.csv](reversals.csv) · [profile.json](profile.json) · [profile.sha256](profile.sha256) · [ablation.csv](ablation.csv) · [walk.csv](walk.csv) · [summary.csv](summary.csv) · [scales.csv](scales.csv) · [comparison.csv](comparison.csv) · [metrics.csv](metrics.csv) · [paired.csv](paired.csv) · [errors.csv](errors.csv) · [ai.json](blind/ai.json) · [pilot-errors.csv](pilot-errors.csv) · [SIMULATION.md](SIMULATION.md) · [RUNBOOK.md](RUNBOOK.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/recognition316/README.md)
