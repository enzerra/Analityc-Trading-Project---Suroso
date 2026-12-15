# Resistance Rejection · context and rebound results

Two AI reviewers independently evaluated each anonymized chart. Only firm agreements entered the tables. The rebound revision used the Gemini errors, so its Gemini replay is developmental. Its first separate test is Kraken. The individual outputs remain local under `.local/focus3`. See the [forward study](RESISTANCE-FORWARD.md) for the consistency rule.

The internal targets are at least 85% precision, 80% recall and 82% F1 for each pattern. A missing denominator leaves the target unproven. These metrics refer to visual recognition on closed daily SOL/USD charts.

## Gemini exchange · 96 charts

| Version | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| 3.1.5 | 6 | 6 | 11 | 50% | 35.29% | 41.38% |
| previous sweep | 10 | 6 | 7 | 62.50% | 58.82% | 60.61% |
| Context, locked before testing | 10 | 7 | 7 | 58.82% | 58.82% | 58.82% |
| Rebound, development replay | 13 | 3 | 4 | 81.25% | 76.47% | 78.79% |

## Kraken · 72 charts

| Version | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| 3.1.5 | 8 | 6 | 6 | 57.14% | 57.14% | 57.14% |
| previous sweep, additional baseline | 13 | 1 | 1 | 92.86% | 92.86% | 92.86% |
| Context | 13 | 0 | 1 | 100% | 92.86% | 96.30% |
| Rebound, locked before testing | 13 | 0 | 1 | 100% | 92.86% | 96.30% |

## Reproduction

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.resistance_check
& $py -m focus3.resistance_check --replay
& $py -m focus3.resistance_check --kraken
Pop-Location
```

## Related files

[RESISTANCE-CONTEXT-PROTOCOL.md](RESISTANCE-CONTEXT-PROTOCOL.md) · [RESISTANCE-REBOUND-PROTOCOL.md](RESISTANCE-REBOUND-PROTOCOL.md) · [resistance-rebound-lock.json](resistance-rebound-lock.json)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/focus3/RESISTANCE-REBOUND-RESULTS.md)
