# Fourteen-day direction results

The 2024–25 comparison selected compact MultiROCKET-Hydra. It was correct on 149 of 321 CoinGecko daily observations in 2026, or 46.42%. An always-down rule was correct on 178 of 321. A constant prediction has 50% balanced accuracy when both classes are present. The selected model failed the internal test for shadow use.

The annual columns in the first table report balanced accuracy. The final columns show ordinary hit counts and accuracy. Signal-date comparisons use a smaller population than the full daily evaluation. Alternate frequencies can share market periods and should be read separately.

## Selection and 2026 evaluation

| Method | 2024 | 2025 | Mean 2024–25 | 2026 | Correct 2026 | Accuracy 2026 |
|---|---:|---:|---:|---:|---:|---:|
| Random Forest | 40.91% | 47.49% | 44.20% | 41.55% | 132/321 | 41.12% |
| XGBoost | 43.64% | 46.70% | 45.17% | 43.22% | 136/321 | 42.37% |
| LightGBM | 44.46% | 44.70% | 44.58% | 44.96% | 140/321 | 43.61% |
| MultiROCKET-Hydra compact | 46.56% | 56.42% | 51.49% | 47.15% | 149/321 | 46.42% |
| Training majority | 50.00% | 50.00% | 50.00% | 50.00% | 143/321 | 44.55% |
| 20-candle momentum | 45.53% | 57.38% | 51.46% | 41.00% | 133/321 | 41.43% |
| Always up | 50.00% | 50.00% | 50.00% | 50.00% | 143/321 | 44.55% |
| Always down | 50.00% | 50.00% | 50.00% | 50.00% | 178/321 | 55.45% |

## Shared dates with V3

| Year | Method | Correct | Accuracy |
|---|---|---:|---:|
| 2024 | MultiROCKET-Hydra compact | 2/10 | 20.00% |
| 2024 | V3 | 2/10 | 20.00% |
| 2025 | MultiROCKET-Hydra compact | 9/14 | 64.29% |
| 2025 | V3 | 4/14 | 28.57% |
| 2026 | MultiROCKET-Hydra compact | 6/18 | 33.33% |
| 2026 | V3 | 8/18 | 44.44% |
| Combined | Training majority | 19/42 | 45.24% |
| Combined | 20-candle momentum | 19/42 | 45.24% |
| Combined | MultiROCKET-Hydra compact | 17/42 | 40.48% |
| Combined | V3 | 14/42 | 33.33% |

## Other horizons and sampling intervals in 2026

| Source and interval SOL/USD | Horizon | Predictions | Accuracy | Balanced accuracy | Majority | Momentum |
|---|---:|---:|---:|---:|---:|---:|
| CoinGecko 1 day | 7 days | 328 | 53.35% | 54.68% | 42.07% | 50.91% |
| CoinGecko 1 day | 14 days | 321 | 46.42% | 47.15% | 44.55% | 41.43% |
| CoinGecko 1 day | 30 days | 305 | 51.48% | 52.66% | 42.95% | 38.36% |
| Coinbase 1 day | 7 days | 287 | 52.96% | 53.13% | 56.45% | 51.92% |
| Coinbase 1 day | 14 days | 273 | 50.55% | 50.76% | 54.95% | 42.86% |
| Coinbase 1 day | 30 days | 241 | 58.92% | 59.55% | 46.06% | 41.08% |
| Coinbase 4 hours | 7 days | 1886 | 47.77% | 48.41% | 57.79% | 54.08% |
| Coinbase 4 hours | 14 days | 1802 | 50.33% | 50.53% | 57.05% | 55.88% |
| Coinbase 4 hours | 30 days | 1610 | 47.45% | 47.58% | 45.40% | 51.24% |
| Coinbase 1 hour | 7 days | 7643 | 50.01% | 50.17% | 58.18% | 49.13% |
| Coinbase 1 hour | 14 days | 7307 | 50.70% | 50.05% | 57.89% | 51.68% |
| Coinbase 1 hour | 30 days | 6539 | 50.05% | 50.15% | 44.67% | 50.13% |

## Related files

[PROTOCOL-ML.md](../PROTOCOL-ML.md) · [Project guide](../README.md) · [scores.csv](scores.csv) · [v3_comparison.csv](v3_comparison.csv) · [decision.json](decision.json)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/v4/results/README.md)
