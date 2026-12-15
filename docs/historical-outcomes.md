# How often did SOL move in the expected direction?

The archived run used SOL/USD daily candles from 1 January 2022 to 31 December 2025 with engine 3.1.5 and a zero minimum move. The [CSV](historis-3.1.5.csv) contains 18 configurations, three horizons and both full and common-date scopes.

Resistance Rejection produced 86 signals at 14 days. Of 85 evaluated events, 45 closed lower, or 52.94%. One remained unresolved. Across all 1,385 eligible dates, SOL closed lower 711 times, or 51.34%. The difference calculated before rounding is 1.61 percentage points. This descriptive comparison includes days with and without a pattern.

Use the scope, horizon and direction columns to select a slice. The baseline applies the same horizon and threshold on eligible days. The percentage is blank for a zero denominator. To preserve a reference report, write separate experiments into different output folders.

## Directional results and eligible-day baselines

| Pattern | Direction | Days | Correct / evaluated | Accuracy | Unresolved | Eligible-day baseline | Difference (pp) |
|---|---|---:|---:|---:|---:|---:|---:|
| Ascending Triangle | bullish | 7 | 4 / 10 | 40.0% | 0 | 48.13% | -8.13 |
| Ascending Triangle | bullish | 14 | 5 / 10 | 50.0% | 0 | 48.59% | 1.41 |
| Ascending Triangle | bullish | 30 | 5 / 10 | 50.0% | 0 | 49.45% | 0.55 |
| Bearish Engulfing | bearish | 7 | 19 / 34 | 55.88% | 0 | 52.01% | 3.87 |
| Bearish Engulfing | bearish | 14 | 18 / 34 | 52.94% | 0 | 51.71% | 1.23 |
| Bearish Engulfing | bearish | 30 | 16 / 34 | 47.06% | 0 | 51.16% | -4.11 |
| Bearish Pin Bar | bearish | 7 | 39 / 62 | 62.9% | 0 | 52.41% | 10.49 |
| Bearish Pin Bar | bearish | 14 | 39 / 62 | 62.9% | 0 | 52.11% | 10.79 |
| Bearish Pin Bar | bearish | 30 | 33 / 60 | 55.0% | 2 | 51.57% | 3.43 |
| Bearish Retest | bearish | 7 | 5 / 12 | 41.67% | 0 | 51.74% | -10.07 |
| Bearish Retest | bearish | 14 | 3 / 11 | 27.27% | 1 | 51.06% | -23.78 |
| Bearish Retest | bearish | 30 | 5 / 11 | 45.45% | 1 | 50.41% | -4.95 |
| Bullish Engulfing | bullish | 7 | 25 / 48 | 52.08% | 0 | 47.99% | 4.1 |
| Bullish Engulfing | bullish | 14 | 24 / 48 | 50.0% | 0 | 48.22% | 1.78 |
| Bullish Engulfing | bullish | 30 | 20 / 47 | 42.55% | 1 | 48.84% | -6.28 |
| Bullish Pin Bar | bullish | 7 | 24 / 49 | 48.98% | 1 | 47.59% | 1.39 |
| Bullish Pin Bar | bullish | 14 | 24 / 48 | 50.0% | 2 | 47.82% | 2.18 |
| Bullish Pin Bar | bullish | 30 | 23 / 48 | 47.92% | 2 | 48.43% | -0.51 |
| Bullish Retest | bullish | 7 | 5 / 7 | 71.43% | 0 | 48.26% | 23.17 |
| Bullish Retest | bullish | 14 | 5 / 7 | 71.43% | 0 | 48.87% | 22.56 |
| Bullish Retest | bullish | 30 | 5 / 7 | 71.43% | 0 | 49.59% | 21.83 |
| Descending Triangle | bearish | 7 | 3 / 12 | 25.0% | 0 | 51.87% | -26.87 |
| Descending Triangle | bearish | 14 | 5 / 12 | 41.67% | 0 | 51.34% | -9.67 |
| Descending Triangle | bearish | 30 | 6 / 12 | 50.0% | 0 | 50.55% | -0.55 |
| Double Bottom | bullish | 7 | 8 / 20 | 40.0% | 0 | 47.98% | -7.98 |
| Double Bottom | bullish | 14 | 4 / 20 | 20.0% | 0 | 48.36% | -28.36 |
| Double Bottom | bullish | 30 | 4 / 19 | 21.05% | 1 | 48.97% | -27.92 |
| Double Top | bearish | 7 | 4 / 9 | 44.44% | 0 | 52.02% | -7.58 |
| Double Top | bearish | 14 | 4 / 9 | 44.44% | 0 | 51.57% | -7.13 |
| Double Top | bearish | 30 | 3 / 9 | 33.33% | 0 | 51.03% | -17.69 |
| Head Shoulders | bearish | 7 | 0 / 1 | 0.0% | 0 | 52.03% | -52.03 |
| Head Shoulders | bearish | 14 | 0 / 1 | 0.0% | 0 | 51.44% | -51.44 |
| Head Shoulders | bearish | 30 | 1 / 1 | 100.0% | 0 | 50.89% | 49.11 |
| Inverse Head Shoulders | bullish | 7 | 1 / 2 | 50.0% | 0 | 47.97% | 2.03 |
| Inverse Head Shoulders | bullish | 14 | 0 / 2 | 0.0% | 0 | 48.49% | -48.49 |
| Inverse Head Shoulders | bullish | 30 | 1 / 2 | 50.0% | 0 | 49.11% | 0.89 |
| Resistance Breakout | bullish | 7 | 12 / 23 | 52.17% | 0 | 48.13% | 4.04 |
| Resistance Breakout | bullish | 14 | 8 / 23 | 34.78% | 0 | 48.59% | -13.81 |
| Resistance Breakout | bullish | 30 | 13 / 23 | 56.52% | 0 | 49.45% | 7.07 |
| Resistance Rejection | bearish | 7 | 50 / 85 | 58.82% | 1 | 51.87% | 6.96 |
| Resistance Rejection | bearish | 14 | 45 / 85 | 52.94% | 1 | 51.34% | 1.61 |
| Resistance Rejection | bearish | 30 | 36 / 84 | 42.86% | 2 | 50.55% | -7.69 |
| Support Bounce | bullish | 7 | 44 / 111 | 39.64% | 0 | 48.13% | -8.49 |
| Support Bounce | bullish | 14 | 51 / 111 | 45.95% | 0 | 48.59% | -2.65 |
| Support Bounce | bullish | 30 | 52 / 107 | 48.6% | 4 | 49.45% | -0.85 |
| Support Breakdown | bearish | 7 | 9 / 25 | 36.0% | 0 | 51.87% | -15.87 |
| Support Breakdown | bearish | 14 | 12 / 24 | 50.0% | 1 | 51.34% | -1.34 |
| Support Breakdown | bearish | 30 | 10 / 23 | 43.48% | 2 | 50.55% | -7.07 |
| Triple Bottom | bullish | 7 | 1 / 1 | 100.0% | 0 | 48.13% | 51.87 |
| Triple Bottom | bullish | 14 | 0 / 1 | 0.0% | 0 | 48.59% | -48.59 |
| Triple Bottom | bullish | 30 | 0 / 1 | 0.0% | 0 | 49.45% | -49.45 |
| Triple Top | bearish | 7 | 0 / 0 | — | 0 | 51.87% | — |
| Triple Top | bearish | 14 | 0 / 0 | — | 0 | 51.34% | — |
| Triple Top | bearish | 30 | 0 / 0 | — | 0 | 50.55% | — |

## Reproduction

```powershell
.\backsketch.ps1 demo-methods -Horizons 14,7,30
Invoke-Item -LiteralPath .\.local\methods-315\BackSketch.html
```

```powershell
.\backsketch.ps1 demo-methods -Methods support -Direction bearish -Horizons 14 -Minimum 1 -OutputFolder .local\resistance-1pct
```

## Related files

[historis-3.1.5.csv](historis-3.1.5.csv) · [holdout315 guide](../research/labels18/holdout315/README.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/docs/hasil-historis.md)
