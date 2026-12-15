# Engine 3.0.0 · historical replay

This 14 December 2026 experiment evaluated directional-change pivots for double formations. Keep the V2 head-and-shoulders baseline and custom shape search separate. Compare the same chart windows and event dates. The T41 pilot had already informed model selection.

For a custom sketch, examine the five most similar events by direction and then check the full run. A top-five sample is a retrieval aid. Use all eligible observations for directional accuracy. The archived commands require the indicated local review and price folders.

## Visual recognition versus later direction

| Period | V3 signals | Labeled signals | V2 shape F1 | V3 shape F1 | V3 correct direction |
|---|---:|---:|---:|---:|---:|
| 2020–2021, pilot T41 | 22 | 19 | 17.14% | 51.06% | 13/22 |
| 2022–2024 | 39 | 7 | 93.33% | 93.33% | 10/38 |
| 2025 | 14 | 1 | 40.00% | 40.00% | 4/14 |
| Jan–Nov 2026 | 18 | 16 | 60.87% | 70.97% | 8/18 |

## Archived examples

| Strategy | Detected | Evaluated | Correct direction |
|---|---:|---:|---:|
| Double Top / Bottom | 49 | 49 | 11 (22.45%) |
| Head & Shoulders / Inverse | 4 | 4 | 4 (very small sample) |
| Five-candle sketch | 421 | 414 | 208 (50.24%) |

## Reproduction

```powershell
.\backsketch.ps1 stop
.\backsketch.ps1 start
.\backsketch.ps1 demo
```

```http
GET /api/v1/backtests/{id}/matches?view=top5&direction=bullish
GET /api/v1/backtests/{id}/matches?view=top5&direction=bearish
```

```powershell
$env:BACKSKETCH_REVIEW_DIR = (Resolve-Path .local/history/T41).Path
$env:BACKSKETCH_OHLC_DIR = (Resolve-Path .local/history/T35).Path
$env:BACKSKETCH_HOLDOUT_DIR = (Resolve-Path .local/history/T40).Path
$env:MATCHING_ENGINE_VERSION = "3.0.0"
Set-Location apps/api
& .\.venv\Scripts\python.exe -m pytest -q -s -m live -k v3_history
& .\.venv\Scripts\python.exe -m pytest -q -s -m performance -k t36
& .\.venv\Scripts\python.exe -m review pilot
```

## Related files

[api.md](api.md) · [v3-evidence guide](../research/v3-evidence/README.md) · [votes.csv](../research/v3-evidence/votes.csv) · [test_v3_history.py](../apps/api/tests/test_v3_history.py) · [engine-v2.md](engine-v2.md) · [events.csv](../research/pre-v3/events.csv) · [blind-review.md](blind-review.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/docs/engine-v3.md)
