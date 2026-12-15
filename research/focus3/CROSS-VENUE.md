# Support Bounce and Bullish Retest across exchanges

The Bitfinex and Bitstamp tests use 240 and 144 different chart end dates respectively. The support revision recovered two additional Bitfinex positives without adding false alarms. Retest recall was weaker. The only agreed Bitstamp retest was missed. Once Bitfinex informed the second revision it became development evidence for that revision.

Read the [later tolerance experiment](BULLISH-RETEST.md) separately. Anchor agreement is conditional on detection. Different end dates can still share most of the same price history.

The internal targets are at least 85% precision, 80% recall and 82% F1 for each pattern. A missing denominator leaves the target unproven. These metrics refer to visual recognition on closed daily SOL/USD charts.

## Bitstamp after the retest change

| Pattern | Scored | TP / FP / FN | Precision | Recall | F1 | Anchor agreement |
|---|---:|---|---:|---:|---:|---:|
| Support Bounce | 112 | 7 / 0 / 0 | 100% | 100% | 100% | 6/7 |
| Bullish Retest | 128 | 0 / 0 / 1 | — | 0% | 0% | — |

## Bitfinex before the retest change

| Pattern | TP / FP / FN | Precision | Recall | F1 | Anchor agreement |
|---|---|---:|---:|---:|---:|
| Support previous | 26 / 2 / 2 | 92.86% | 92.86% | 92.86% | 22/26 |
| Support revision | 28 / 2 / 0 | 93.33% | 100% | 96.55% | 24/28 |
| Retest both | 6 / 0 / 3 | 100% | 66.67% | 80% | 3/6 |

## Reproduction

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.transfer
& $py -m focus3.crosscheck
& $py -m focus3.stamp
& $py -m focus3.crosscheck --stamp
& $py -m focus3.retest_data
& $py -m focus3.viewer
& $py -m pytest -q tests/test_transfer.py tests/test_focus3.py
Pop-Location
```

## Related files

[BULLISH-RETEST.md](BULLISH-RETEST.md) · [STAMP.md](STAMP.md) · [stamp.json](stamp.json) · [stamp-lock.json](stamp-lock.json) · [stamp-votes.json](stamp-votes.json) · [stamp-decisions.csv](stamp-decisions.csv) · [stamp-metrics.csv](stamp-metrics.csv) · [recovery.py](../../apps/api/focus3/recovery.py) · [pair.py](../../apps/api/focus3/pair.py) · [retest-labels.csv](retest-labels.csv) · [retest-positive.csv](retest-positive.csv) · [TRANSFER.md](TRANSFER.md) · [transfer.json](transfer.json) · [transfer-lock.json](transfer-lock.json) · [transfer-votes.json](transfer-votes.json) · [transfer-decisions.csv](transfer-decisions.csv) · [transfer-metrics.csv](transfer-metrics.csv)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/focus3/CROSS-VENUE.md)
