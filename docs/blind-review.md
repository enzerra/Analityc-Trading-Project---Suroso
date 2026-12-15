# T41 · blind visual review of daily SOL/USD

The historical review asked for Double Bottom, Double Top, Head & Shoulders and its inverse on the final candle. Require distinct turning points, comparable outer levels and a confirmed neckline crossing. Hide engine output and future prices. Record ambiguous judgments separately and retain both raw votes.

The early AI pilot and tables below concern V1 and V2. V3 was later added to the replay after these labels informed its design. For an independent review export separate worksheets for two readers, reconcile differences in the consensus file and run the merge only after preserving the original responses. Compare eligible dates and unreviewed signals separately.

## AI pilot by engine

| Engine | TP | FP | FN | TN | Precision | Recall | Micro F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1.0.0 | 2 | 1 | 26 | 2,271 | 66.67% | 7.14% | 12.90% |
| 2.0.0 | 3 | 4 | 25 | 2,268 | 42.86% | 10.71% | 17.14% |

## Results by pattern

| Pattern | Positive | TP / FP / FN v1 | TP / FP / FN v2 | Precision v1 / v2 | Recall v1 / v2 |
|---|---:|---:|---:|---:|---:|
| DB | 13 | 1 / 0 / 12 | 1 / 0 / 12 | 100% / 100% | 7.69% / 7.69% |
| DT | 12 | 1 / 0 / 11 | 1 / 0 / 11 | 100% / 100% | 8.33% / 8.33% |
| HS | 1 | 0 / 1 / 1 | 1 / 2 / 0 | 0% / 33.33% | 0% / 100% |
| IH | 2 | 0 / 0 / 2 | 0 / 2 / 2 | — / 0% | 0% / 0% |

## Reproduction

```bash
uv run --locked python -m review pilot
uv run --locked python -m pytest -q tests/test_review.py
```

```bash
uv run --locked python -m pytest -q -s -m live -k t41
uv run --locked python -m review export /tmp/t41
```

```bash
uv run --locked python -m review merge /tmp/t41/BackSketch-Review-A.xlsx /tmp/t41/BackSketch-Review-B.xlsx /tmp/t41/BackSketch-Consensus.csv
```

## Related files

[engine-v3.md](engine-v3.md) · [engine-v2.md](engine-v2.md) · [pilot.csv](../apps/api/review/pilot.csv) · [study.py](../apps/api/review/study.py) · [t41-results.csv](t41-results.csv) · [test_review_live.py](../apps/api/tests/test_review_live.py) · [test_review.py](../apps/api/tests/test_review.py) · [Project guide](../README.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/docs/blind-review.md)
