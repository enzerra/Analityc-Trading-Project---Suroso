# The 3.1 engine family

The web app uses the [3.1.5 confirmation profile](../research/labels18/holdout315/README.md). The historical tables below describe 3.1.3 and earlier audits. Keep the engine version with each result. A change to a confirmation rule changes the observations that enter the comparison.

The 3.1.3 omission audit recovered 19 additional patterns while retaining 478 prior signals. Of those 19 additional events, 9/19 moved in the expected direction after seven days, 7/19 after 14 days and 9/18 after 30 days. The last horizon left one event unresolved. The earlier 494-chart review inspected existing detections. Such a review can quantify false positives among detections. Finding missed patterns also requires reviewing charts with no detection. See the [18-pattern labeling project](../research/labels18/README.md).

Use the [current API](api.md) for saved runs or the standalone methods demo on port 8101 for report replay. Preserve the old report directory separately from `.local/methods-315`. For current historical direction examples see [14-day outcomes](historical-outcomes.md).

## Audit of missed patterns

| Family | Additional candidates | Recovered | All 3.1.3 signals |
|---|---:|---:|---:|
| Double | 8 | 4 Bottom and 3 Top | 29 |
| Head & Shoulders | 3 | 3 Inverse | 3 |
| Support / Resistance | 0 | 0 | 192 |
| Breakout / Breakdown | 0 | 0 | 48 |
| Retest | 2 | 2 bearish | 22 |
| Triangle | 7 | 3 ascending and 3 descending | 11 |
| Triple | 2 | 1 Top | 1 |
| Engulfing | 0 | 0 | 79 |
| Pin Bar | 0 | 0 | 112 |

## Earlier reversal labels

| Data | Positive labels | Detected 3.1.2 → 3.1.3 | Missed in 3.1.3 | False positives 3.1.2 → 3.1.3 |
|---|---:|---:|---:|---:|
| T35, 2022–2025 | 12 | 2 → 2 | 10 | 0 → 0 |
| T40, January–November 2026 | 15 | 5 → 5 | 10 | 3 → 3 |
| T41, April 2020–December 2021 | 28 | 8 → 9 | 19 | 2 → 3 |

## Review of 494 detections

| Pattern | Initial charts | Unchanged | Corrected pivot | Filtered | Remaining |
|---|---:|---:|---:|---:|---:|
| Double | 26 | 21 | 1 | 4 | 22 |
| Head & Shoulders | 1 | 0 | 0 | 1 | 0 |
| Support / Resistance | 192 | 192 | 0 | 0 | 192 |
| Breakout | 48 | 48 | 0 | 0 | 48 |
| Retest | 20 | 20 | 0 | 0 | 20 |
| Triangle | 8 | 5 | 0 | 3 | 5 |
| Triple | 0 | 0 | 0 | 0 | 0 |
| Engulfing | 87 | 79 | 0 | 8 | 79 |
| Pin Bar | 112 | 112 | 0 | 0 | 112 |

## Method identifiers and context lengths

| Method ID | Bullish | Bearish | Prior days |
|---|---|---|---:|
| double | Double Bottom | Double Top | 8 |
| shoulders | Inverse Head & Shoulders | Head & Shoulders | 10 |
| support | Support Bounce | Resistance Rejection | 30 |
| breakout | Resistance Breakout | Support Breakdown | 30 |
| retest | Bullish Retest | Bearish Retest | 37 |
| triangle | Ascending Triangle | Descending Triangle | 30 |
| triple | Triple Bottom | Triple Top | 30 |
| engulfing | Bullish Engulfing | Bearish Engulfing | 6 |
| pin-bar | Bullish Pin Bar | Bearish Pin Bar | 0 |

## Historical comparison on common dates

| Method | Correct / scored on common dates | Accuracy | All evaluated events |
|---|---:|---:|---:|
| Double | 7 / 28 | 25.00% | 7 / 29 |
| Head & Shoulders | 1 / 2 | 50.00% | 1 / 3 |
| Support / Resistance | 99 / 191 | 51.83% | 99 / 191 |
| Breakout | 21 / 47 | 44.68% | 21 / 47 |
| Retest | 9 / 21 | 42.86% | 9 / 21 |
| Triangle | 4 / 11 | 36.36% | 4 / 11 |
| Triple | 0 / 1 | 0.00% | 0 / 1 |
| Engulfing | 39 / 77 | 50.65% | 39 / 79 |
| Pin Bar | 63 / 103 | 61.17% | 64 / 110 |

## Reproduction

```powershell
.\backsketch.ps1 demo-methods -Horizons 14,7,30
Invoke-Item -LiteralPath .\.local\methods\BackSketch.html
Invoke-Item -LiteralPath .\.local\methods\Penilaian.html

.\backsketch.ps1 demo-methods -Methods support -Direction bearish -Horizons 14 -OutputFolder .local\resistance
.\backsketch.ps1 demo-methods -StartDate 2023-01-01 -EndDate 2025-12-31 -Methods breakout,retest,triangle -Horizons 7,30 -Minimum 1 -OutputFolder .local\selection
```

```powershell
Push-Location apps/api
.\.venv\Scripts\python.exe -m scripts.validate_samples ..\..\.local\methods-review ..\..\.local\methods-494
.\.venv\Scripts\python.exe -m scripts.validate_all ..\..\.local\methods-494 ..\..\.local\methods-312 ..\..\.local\methods-494
.\.venv\Scripts\python.exe -m scripts.audit_omissions ..\..\.local\methods-312 ..\..\.local\methods --history ..\..\.local\history
Pop-Location
Invoke-Item -LiteralPath .\.local\methods-review\Validasi-30.html
Invoke-Item -LiteralPath .\.local\methods-494\Validasi-494.html
Invoke-Item -LiteralPath .\.local\methods-312\False-Negative.html
```

## Related files

[holdout315 guide](../research/labels18/holdout315/README.md) · [api.md](api.md) · [openapi.json](openapi.json) · [methods-examples.json](methods-examples.json) · [methods-results-3.1.3.csv](methods-results-3.1.3.csv) · [methods-results-3.1.2.csv](methods-results-3.1.2.csv) · [methods-results-3.1.1.csv](methods-results-3.1.1.csv) · [methods-results.csv](methods-results.csv) · [hasil-fn.csv](hasil-fn.csv) · [audit-fn-312.csv](audit-fn-312.csv) · [fn-labels.csv](fn-labels.csv) · [fn-legacy-cases.csv](fn-legacy-cases.csv) · [blind-review.md](blind-review.md) · [validasi-494.csv](validasi-494.csv) · [validasi-30.csv](validasi-30.csv) · [Project guide](../README.md) · [engine-v3.md](engine-v3.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/docs/engine-v3.1.md)
