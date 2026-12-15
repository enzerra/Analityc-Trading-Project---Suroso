# Chronological replay and timing

The daily report ends before 15 December 2026 at 00:00 UTC. D is the opening date. Its close becomes available at the next UTC midnight. Process each provider independently from the start of its series before selecting report dates. Keep gaps and incomplete coverage visible.

In the 30 CoinGecko days ending 14 December, the baseline returned 13 signals and the candidate returned 18. Twelve matched on exact pattern and date. The coverage cells below show bars / baseline signals / candidate confirmations. An asterisk marks limited coverage. The replay compared 100,700 events across five series. Replacing the final 32 bars left the tested 256-bar prefixes unchanged. Counts measure detector activity. Assess correctness against the separate label panels.

## Coverage by provider and period

| Series | Exclusive end UTC | 30 days | 90 days | 180 days | 365 days | All |
|---|---|---|---|---|---|---|
| CoinGecko 1D | 15 Dec | 30 / 13 / 18 | 90 / 28 / 37 | 180 / 70 / 97 | 365 / 135 / 192 | 2,439 / 862 / 1,220 * |
| Coinbase 1D | 1 Dec | 30 / 6 / 9 | 90 / 31 / 42 | 180 / 69 / 91 | 364 / 135 / 189 * | 1,989 / 735 / 1,028 * |
| Coinbase 4h | 1 Dec | 180 / 61 / 81 | 540 / 190 / 302 | 1,080 / 412 / 616 | 2,188 / 802 / 1,170 * | 11,948 / 4,425 / 6,427 * |
| Coinbase 1h | 1 Dec | 720 / 307 / 417 | 2,160 / 911 / 1,244 | 4,320 / 1,795 / 2,512 | 8,755 / 3,552 / 4,991 * | 47,803 / 18,662 / 26,640 * |
| Yahoo Finance CCC 15m | 15 Dec | 2,871 / 1,130 / 1,581 * | — | — | — | 5,655 / 2,239 / 3,191 * |

## CoinGecko daily counts by regime

| CoinGecko 1D | Candle | 3.1.5 | candidate |
|---|---:|---:|---:|
| Bullish | 533 | 139 | 193 |
| Bearish | 414 | 127 | 202 |
| Sideways | 1,450 | 588 | 809 |
| High volatility | 1,105 | 350 | 490 |
| Low volatility | 1,172 | 464 | 650 |
| Extreme | 56 | 38 | 70 |

## Related files

[last30.csv](last30.csv) · [transitions30.csv](transitions30.csv) · [activity.csv](activity.csv) · [periods.csv](periods.csv) · [v4 guide](../v4/README.md) · [SOURCES.md](SOURCES.md) · [regimes.csv](regimes.csv) · [parity.csv](parity.csv) · [simulate.py](../../apps/api/recognition316/simulate.py) · [test_recognition316.py](../../apps/api/tests/test_recognition316.py)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/recognition316/SIMULATION.md)
