# Three-pattern SOL/USD study

The 15 December 2026 study compares Support Bounce, Resistance Rejection and Bullish Retest with the five-pattern baseline. Only Resistance Rejection cleared all three point targets on the final 723 Coinbase dates. It did so on eight agreed positives. Keep 3.1.5 in the app. The later cross-venue experiments have their own test populations.

Each chart ends on decision day D. Two separate AI readings determine whether there is a pattern on that day. Only firm agreement enters the score. Anchor agreement checks whether both readers identified the detector's reference on a true positive. Overlapping price windows and shared reviewer bias limit independence.

Start with the [study design](PROTOCOL.md), [replication](REPLICATION.md), [final round](FINAL-PROTOCOL.md) and [transfer experiments](CROSS-VENUE.md). Follow the individual reports for [Support Bounce](SUPPORT-BOUNCE-RESULTS.md), [Resistance Rejection](RESISTANCE-REBOUND-RESULTS.md) and [Bullish Retest](BULLISH-RETEST.md). The prospective protocols are [resistance](RESISTANCE-FORWARD.md) and [retest](RETEST-FORWARD.md).

The internal targets are at least 85% precision, 80% recall and 82% F1 for each pattern. A missing denominator leaves the target unproven. These metrics refer to visual recognition on closed daily SOL/USD charts.

## Coinbase final round · 25 July 2021 to 30 December 2024

| Pattern | Scored | TP | FP | FN | Precision | Recall | F1 | Both anchors agree |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Resistance Rejection | 619 | 7 | 0 | 1 | 100% | 87.50% | 93.33% | 6/7 |
| Support Bounce | 561 | 23 | 1 | 9 | 95.83% | 71.88% | 82.14% | 21/23 |
| Bullish Retest | 714 | 0 | 0 | 0 | — | — | — | — |

## Pooled counts on the same dates

| Engine on matching dates | TP | FP | FN | F1 Combined |
|---|---:|---:|---:|---:|
| Stage 1 | 35 | 52 | 5 | 55.12% |
| Round 1 | 24 | 17 | 16 | 59.26% |
| Round 2 | 34 | 7 | 6 | 83.95% |
| Round 3 | 30 | 1 | 10 | 84.51% |

## Reproduction

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.packet --download
& $py -m focus3.extra
& $py -m focus3.study
& $py -m focus3.evaluate
& $py -m focus3.replication
& $py -m focus3.verify
& $py -m focus3.verify --development
& $py -m focus3.last
& $py -m focus3.verify --final
& $py -m focus3.viewer
& $py -m pytest -q tests/test_focus3.py
Pop-Location
```

## Related files

[CROSS-VENUE.md](CROSS-VENUE.md) · [last-votes.json](last-votes.json) · [review.json](review.json) · [last-decisions.csv](last-decisions.csv) · [last-metrics.csv](last-metrics.csv) · [PROTOCOL.md](PROTOCOL.md) · [packet.json](packet.json) · [extra.json](extra.json) · [engine.py](../../apps/api/focus3/engine.py) · [study.py](../../apps/api/focus3/study.py) · [profiles.csv](profiles.csv) · [profile.json](profile.json) · [profile.sha256](profile.sha256) · [revised.py](../../apps/api/focus3/revised.py) · [REPLICATION.md](REPLICATION.md) · [replication-lock.json](replication-lock.json) · [finalist.py](../../apps/api/focus3/finalist.py) · [FINAL-PROTOCOL.md](FINAL-PROTOCOL.md) · [last-lock.json](last-lock.json) · [development-replay.csv](development-replay.csv) · [replication-metrics.csv](replication-metrics.csv) · [replication-decisions.csv](replication-decisions.csv) · [metrics.csv](metrics.csv) · [decisions.csv](decisions.csv) · [errors.csv](errors.csv) · [replay.json](replay.json) · [stage1 guide](../stage1/README.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/focus3/README.md)
