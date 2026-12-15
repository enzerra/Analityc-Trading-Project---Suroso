# Bullish Retest · peak separation and confirmation

The first revision increased allowed peak separation from 0.48 to 0.65 volatility units. Both peaks must be clear and at least one must hold for three candles on either side. The breakout close, first touch, depth and recovery still matter. It recovered the Bitstamp example from 11 December 2023 during development.

The sealed sample contained 65 Bitfinex and 53 Kraken dates between 18 June 2021 and 14 June 2026. The readers agreed on all 118 charts with one positive. Both versions missed it and generated no false positives. Recall was 0% and precision was undefined.

Kraken chart 024 had peaks on bars 32 and 36, a breakout on bar 37 and a first return on bar 38. A rejection wick and the close on bar 36 motivated a second rule. Replaying this chart after that change counts as development. The [prospective protocol](RETEST-FORWARD.md) requires fresh dates.

The internal targets are at least 85% precision, 80% recall and 82% F1 for each pattern. A missing denominator leaves the target unproven. These metrics refer to visual recognition on closed daily SOL/USD charts.

## Reproduction

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.retest_panel
& $py -m focus3.retest_enrichment
& $py -m focus3.retest_check test
& $py -m focus3.retest_check replay
& $py -m focus3.retest_check development
& $py -m focus3.retest_check export
& $py -m pytest -q tests/test_retest_width.py
```

## Related files

[RETEST-FORWARD.md](RETEST-FORWARD.md) · [retest_width.py](../../apps/api/focus3/retest_width.py) · [retest-unseen-metrics.csv](retest-unseen-metrics.csv) · [retest_eve.py](../../apps/api/focus3/retest_eve.py) · [retest-unseen-replay-metrics.csv](retest-unseen-replay-metrics.csv) · [retest-enrichment-metrics.csv](retest-enrichment-metrics.csv) · [retest-expanded-labels.csv](retest-expanded-labels.csv) · [retest-expanded-positive.csv](retest-expanded-positive.csv) · [RETEST-WIDTH.md](RETEST-WIDTH.md) · [RETEST-EVE.md](RETEST-EVE.md) · [retest-unseen-decisions.csv](retest-unseen-decisions.csv) · [retest-enrichment-decisions.csv](retest-enrichment-decisions.csv)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/focus3/BULLISH-RETEST.md)
