# Expanded visual dataset · 912 charts

The 14 December 2026 expansion combines the original 336 charts with 576 additional windows. Use the manifest to identify each chart and the growth and benchmark files to distinguish extra positive examples from measured performance. Compare like-for-like random or selected groups.

Version 3.1.3 is the baseline in this report. A missed pattern is a positive label without a detection. An uncertain judgment contributes to neither class. A larger selected set improves coverage of rare shapes but can change precision through its class mix.

## Growth of rare positive classes

| Previously rare pattern | Initial | Additional | Total | Development | Test |
|---|---:|---:|---:|---:|---:|
| Bearish Retest | 1 | 24 | 25 | 12 | 13 |
| Head & Shoulders | 2 | 17 | 19 | 12 | 7 |
| Inverse Head & Shoulders | 2 | 17 | 19 | 9 | 10 |
| Triple Bottom | 2 | 14 | 16 | 9 | 7 |
| Double Top | 3 | 19 | 22 | 13 | 9 |

## Review decisions

| Period and selection | Charts | Yes | No | Uncertain |
|---|---:|---:|---:|---:|
| Development Random | 32 | 7 | 558 | 11 |
| Development Selected | 424 | 252 | 517 | 79 |
| Test Random | 32 | 5 | 562 | 9 |
| Test Selected | 424 | 229 | 530 | 89 |
| **Total** | **912** | **493** | **2,167** | **188** |

## 3.1.3 evaluation

| Sample | True positive | False positive | Missed | True negative | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Selected | 165 | 13 | 64 | 517 | 92.70% | 72.05% | 81.08% |
| Random | 2 | 7 | 3 | 555 | 22.22% | 40.00% | 28.57% |

## Reproduction

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m dataset.expand18 verify
& $py -m scripts.benchmark18
Pop-Location
```

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
$folder = "..\..\.local\datasets\labels18-v2\review"
$a = Join-Path $folder "BackSketch-18-A.json"
$b = Join-Path $folder "BackSketch-18-B.json"
& $py -m dataset.expand18 merge --pair $a $b
& $py -m dataset.expand18 verify --pair $a $b
Pop-Location
```

## Related files

[growth.csv](growth.csv) · [counts.csv](counts.csv) · [benchmark.csv](benchmark.csv) · [PROTOCOL.md](PROTOCOL.md) · [manifest.json](manifest.json) · [Project guide](../README.md) · [PROTOCOL.md](../PROTOCOL.md) · [pilot.json](pilot.json) · [pilot.json](../pilot.json) · [v4 guide](../../v4/README.md) · [inputs.json](inputs.json)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/labels18/v2/README.md)
