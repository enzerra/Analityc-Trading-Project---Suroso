# Internal support and resistance comparison

Compare the recovery candidate for support and the locked resistance candidate against the same 3.1.5 price windows. The panel contains 118 charts. Require separate reviews and inspect the anchors behind missed or false detections. Keep individual signals local. A later refinement reuses the disclosed cases for development.

The internal targets are at least 85% precision, 80% recall and 82% F1 for each pattern. A missing denominator leaves the target unproven. These metrics refer to visual recognition on closed daily SOL/USD charts.

## First internal panel

| Pattern and engine | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Support Bounce 3.1.5 | 0 | 7 | 3 | 0% | 0% | 0% |
| Support Bounce candidate | 1 | 4 | 2 | 20% | 33.33% | 25% |
| Resistance Rejection 3.1.5 | 1 | 4 | 2 | 20% | 33.33% | 25% |
| Resistance Rejection candidate | 3 | 1 | 0 | 75% | 100% | 85.71% |

## Reproduction

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.shadow_zones live
& $py -m focus3.shadow_zones score-live --day 2026-12-14
& $py -m focus3.shadow_zones score-history
```

## Related files

[SHADOW-ZONES-RESULTS.md](SHADOW-ZONES-RESULTS.md) · [shadow-zones-lock.json](shadow-zones-lock.json) · [RETEST-FORWARD.md](RETEST-FORWARD.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/focus3/SHADOW-ZONES.md)
