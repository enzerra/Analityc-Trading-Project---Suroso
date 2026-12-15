# Support and resistance · second review

Two AI readers examined each of 180 anonymized Coinbase daily charts independently. Each chart has 38 candles, with D at 38. Support and resistance are separate questions. Both can be present. Only Y/Y and N/N count as firm outcomes. Report contradictions and uncertainty independently.

The wick correction recovered two pilot cases. On the separate 60-chart panel it matched the prior engine. Retain 3.1.5. In the method columns, the fraction compares detections of agreed positives with all agreed positives. Open the [chart ledger](CASES.md) to trace a specific result.

## Consensus and coverage

| 60 Charts per Group | Date range | Both positive | Both negative | Disagreement | At least one uncertain | Scored |
|---|---|---:|---:|---:|---:|---:|
| Initial | 16 June–30 November 2026 | 14 | 85 | 3 | 18 | 99/120 |
| Additional | 7 February–15 April 2026 | 21 | 72 | 2 | 25 | 93/120 |
| Holdout | 3 December 2021–27 March 2025 | 18 | 82 | 1 | 19 | 100/120 |

## Detection on agreed cases

| Group and Pattern | Scored | 3.1.5 | 3.1.6-rc | Role reversal | Wick correction | FN corrected | Recall corrected | F1 corrected |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Initial · Support Bounce | 46 | 7/9 | 6/9 | 6/9 | 8/9 | 1 | 88.89% | 94.12% |
| Initial · Resistance Rejection | 53 | 2/5 | 2/5 | 2/5 | 3/5 | 2 | 60.00% | 75.00% |
| Additional · Support Bounce | 43 | 4/9 | 2/9 | 2/9 | 4/9 | 5 | 44.44% | 61.54% |
| Additional · Resistance Rejection | 50 | 5/12 | 5/12 | 5/12 | 5/12 | 7 | 41.67% | 58.82% |
| Holdout · Support Bounce | 48 | 1/10 | 1/10 | 1/10 | 1/10 | 9 | 10.00% | 18.18% |
| Holdout · Resistance Rejection | 52 | 4/8 | 4/8 | 4/8 | 4/8 | 4 | 50.00% | 66.67% |

## Pooled F1 and excluded confirmations

| F1 Combined | 3.1.5 | 3.1.6-rc | Role reversal | Wick correction | Corrections outside consensus |
|---|---:|---:|---:|---:|---:|
| Initial | 78.26% | 72.73% | 72.73% | 88.00% | 3 |
| Additional | 60.00% | 50.00% | 50.00% | 60.00% | 4 |
| Holdout | 43.48% | 43.48% | 43.48% | 43.48% | 1 |

## Reproduction

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m recognition316.zones
& $py -m recognition316.zone_review prepare
& $py -m recognition316.zone_review evaluate
& $py -m recognition316.zone_check prepare
& $py -m recognition316.zone_check retro
& $py -m recognition316.zone_check evaluate
& $py -m recognition316.zone_diagnostics
& $py -m recognition316.zone_view
& $py -m pytest -q tests/test_zone_review.py tests/test_recognition316.py
```

## Related files

[CASES.md](CASES.md) · [RESULTS.md](../RESULTS.md) · [PROTOCOL.md](PROTOCOL.md) · [CHECK.md](CHECK.md) · [misses.csv](misses.csv) · [training.csv](training.csv) · [trial.json](trial.json) · [reclaim.py](../../../apps/api/recognition316/reclaim.py) · [history.csv](history.csv) · [retro-charts.csv](retro-charts.csv) · [check-charts.csv](check-charts.csv) · [metrics.csv](metrics.csv) · [retro-metrics.csv](retro-metrics.csv) · [check-metrics.csv](check-metrics.csv) · [check-change.csv](check-change.csv) · [M.tsv](M.tsv) · [N.tsv](N.tsv) · [P.tsv](P.tsv) · [Q.tsv](Q.tsv) · [manifest.json](manifest.json) · [check.json](check.json) · [zones.py](../../../apps/api/recognition316/zones.py) · [zone_review.py](../../../apps/api/recognition316/zone_review.py) · [zone_check.py](../../../apps/api/recognition316/zone_check.py) · [test_zone_review.py](../../../apps/api/tests/test_zone_review.py) · [RUNBOOK.md](../RUNBOOK.md) · [blind guide](../blind/README.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/recognition316/zones/README.md)
