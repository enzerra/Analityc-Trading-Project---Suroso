# Windows verification archive

The 14 December 2026 check used CPython 3.12.10 on Windows, engine 2.0.0 and DTW at revision `0297d16` with local setup and UTC normalization changes. The recorded numbers refer to that environment. Follow the [current setup](../README.md#run-locally) to run today's application.

The helper checks the service and can generate an example report. The extended replay requires local copies of T35, T40 and T41. Run live checks and benchmarks separately. See [validation](validation.md) for current test selection.

## Historical directional results

| Strategy | Detected | Correct | Incorrect | Missing target | Directional accuracy |
|---|---:|---:|---:|---:|---:|
| Double Top / Bottom | 13 | 3 | 10 | 0 | 23.08% |
| Head & Shoulders / Inverse | 4 | 4 | 0 | 0 | 100% |
| Five-candle sketch | 421 | 208 | 206 | 7 | 50.24% |

## Reproduction

```powershell
.\backsketch.ps1 check
.\backsketch.ps1 demo
```

```powershell
$env:BACKSKETCH_OHLC_DIR = (Resolve-Path .local\history\T35).Path
$env:BACKSKETCH_HOLDOUT_DIR = (Resolve-Path .local\history\T40).Path
$env:BACKSKETCH_REVIEW_DIR = (Resolve-Path .local\history\T41).Path
Set-Location apps\api
.\.venv\Scripts\python.exe -m pytest -q -s -m live
.\.venv\Scripts\python.exe -m pytest -q -s -m performance
.\.venv\Scripts\python.exe -m review pilot
```

## Related files

[engine-v3.md](engine-v3.md) · [Project guide](../README.md) · [pre-v3 guide](../research/pre-v3/README.md) · [blind-review.md](blind-review.md) · [todo.md](../tasks/todo.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/docs/windows-validation.md)
