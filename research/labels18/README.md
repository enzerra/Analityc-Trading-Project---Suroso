# Visual labels for 18 price patterns

This first release covers 336 charts. The [second release](v2/README.md) adds 576 and retains the original charts. Begin with the manifest, sample counts and [label guide](PROTOCOL.md). The separate [3.1.5 confirmation](holdout315/README.md) measures detector performance on new assets.

A chart can support multiple patterns. Random charts ask all 18 questions. Selected charts ask both directions of one family. Count an uncertain answer separately. Use the random group to examine frequency. The selected group deliberately emphasizes difficult shapes. AI pilot labels still need independent human review.

## Decisions by split and selection

| Sample | Charts | Yes | No | Uncertain |
|---|---:|---:|---:|---:|
| Random, Development | 24 | 5 | 418 | 9 |
| Random, Test | 24 | 5 | 420 | 7 |
| Selected, Development | 144 | 67 | 196 | 25 |
| Selected, Test | 144 | 56 | 198 | 34 |
| **Total** | **336** | **133** | **1,232** | **75** |

## Positive examples and exclusions by pattern

| Pattern | Positive Development | Positive Test | Negative total | Uncertain total |
|---|---:|---:|---:|---:|
| Double Bottom | 4 | 1 | 73 | 2 |
| Double Top | 3 | 0 | 71 | 6 |
| Inverse Head & Shoulders | 1 | 1 | 75 | 3 |
| Head & Shoulders | 1 | 1 | 77 | 1 |
| Support Bounce | 4 | 5 | 63 | 8 |
| Resistance Rejection | 7 | 3 | 63 | 7 |
| Resistance Breakout | 6 | 6 | 63 | 5 |
| Support Breakdown | 6 | 6 | 61 | 7 |
| Bullish Retest | 4 | 1 | 69 | 6 |
| Bearish Retest | 1 | 0 | 73 | 6 |
| Ascending Triangle | 5 | 3 | 69 | 3 |
| Descending Triangle | 6 | 3 | 67 | 4 |
| Triple Bottom | 0 | 2 | 73 | 5 |
| Triple Top | 2 | 4 | 74 | 0 |
| Bullish Engulfing | 2 | 5 | 72 | 1 |
| Bearish Engulfing | 5 | 5 | 69 | 1 |
| Bullish Pin Bar | 8 | 8 | 59 | 5 |
| Bearish Pin Bar | 7 | 7 | 61 | 5 |

## Reproduction

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m dataset.labels18 verify
& $py -m dataset.labels18 pilot --out ..\..\.local\datasets\labels18\pilot-ulangan
& $py -m dataset.labels18 export --out ..\..\.local\datasets\labels18\review-ulangan
Pop-Location
```

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
$folder = "..\..\.local\datasets\labels18\review"
$a = Join-Path $folder "BackSketch-18-A.json"
$b = Join-Path $folder "BackSketch-18-B.json"
& $py -m dataset.labels18 merge --pair $a $b
& $py -m dataset.labels18 verify --pair $a $b
Pop-Location
```

## Related files

[v2 guide](v2/README.md) · [PROTOCOL.md](PROTOCOL.md) · [counts.csv](counts.csv) · [manifest.json](manifest.json) · [pilot.json](pilot.json) · [v4 guide](../v4/README.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/labels18/README.md)
