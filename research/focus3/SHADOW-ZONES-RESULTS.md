# Level tests after the first revision

The first revision removed a support false alarm but missed one of four positives on the 80-chart panel. The resistance candidate detected only three of ten agreed positives. The reserve panel tests transfer of the subsequent wick rule. Read these samples separately.

Further experiments split the work into [resistance](RESISTANCE-REBOUND-RESULTS.md) and [support](SUPPORT-BOUNCE-RESULTS.md).

The internal targets are at least 85% precision, 80% recall and 82% F1 for each pattern. A missing denominator leaves the target unproven. These metrics refer to visual recognition on closed daily SOL/USD charts.

## 80 charts from Crypto.com and Binance.US

| Pattern and version | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Support Bounce 3.1.5 | 0 | 1 | 4 | 0% | 0% | 0% |
| Support Bounce previous candidate | 3 | 1 | 1 | 75% | 75% | 75% |
| Support Bounce first revision | 3 | 0 | 1 | 100% | 75% | 85.71% |
| Resistance Rejection 3.1.5 | 5 | 0 | 5 | 100% | 50% | 66.67% |
| Resistance Rejection previous candidate | 3 | 0 | 7 | 100% | 30% | 46.15% |
| Resistance Rejection first revision | 3 | 0 | 7 | 100% | 30% | 46.15% |

## 24 CoinGecko reserve charts

| Pattern and version | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Support Bounce 3.1.5 | 2 | 1 | 0 | 66.67% | 100% | 80% |
| Support Bounce first revision | 2 | 0 | 0 | 100% | 100% | 100% |
| Support Bounce with wick sweep | 2 | 0 | 0 | 100% | 100% | 100% |
| Resistance Rejection 3.1.5 | 1 | 1 | 3 | 50% | 25% | 33.33% |
| Resistance Rejection first revision | 0 | 0 | 4 | — | 0% | 0% |
| Resistance Rejection with wick sweep | 3 | 0 | 1 | 100% | 75% | 85.71% |

## Reproduction

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.shadow_panel
& $py -m focus3.shadow_recheck --replay
& $py -m focus3.shadow_recheck
& $py -m focus3.shadow_recheck --wick-replay
& $py -m focus3.shadow_reserve
& $py -m focus3.shadow_recheck --reserve
Pop-Location
```

## Related files

[RESISTANCE-REBOUND-RESULTS.md](RESISTANCE-REBOUND-RESULTS.md) · [SUPPORT-BOUNCE-RESULTS.md](SUPPORT-BOUNCE-RESULTS.md) · [SHADOW-ZONES-REFINE.md](SHADOW-ZONES-REFINE.md) · [shadow-zones-refine-lock.json](shadow-zones-refine-lock.json) · [SHADOW-ZONES-RESERVE.md](SHADOW-ZONES-RESERVE.md) · [shadow-zones-reserve-lock.json](shadow-zones-reserve-lock.json)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/focus3/SHADOW-ZONES-RESULTS.md)
