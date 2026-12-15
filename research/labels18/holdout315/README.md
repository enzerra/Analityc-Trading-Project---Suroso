# Confirmation on 40 new assets · engine 3.1.5

On 192 selected charts, 3.1.5 recognized 94 of 114 agreed positive patterns with seven false alarms. On 32 random charts it found seven of sixteen with one false alarm. The 93.07% precision on selected charts measures visual agreement on this particular sample. It does not quantify future price movement or performance on SOL alone.

Read the arrows in the pattern table as 3.1.3 to 3.1.5. Review the case file for regressions, including errors that were absent in 3.1.3. Older selected panels show increases in false alarms. Rare classes still need additional examples and independent human labels.

## New assets by sampling method

| Sample | Version | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Selected | 3.1.3 | 86 | 9 | 28 | 226 | 90.53% | 75.44% | 82.30% |
| Selected | 3.1.4 | 94 | 9 | 20 | 226 | 91.26% | 82.46% | 86.64% |
| Selected | 3.1.5 | 94 | 7 | 20 | 228 | 93.07% | 82.46% | 87.44% |
| Random | 3.1.3 | 6 | 2 | 10 | 537 | 75.00% | 37.50% | 50.00% |
| Random | 3.1.4 | 8 | 1 | 8 | 538 | 88.89% | 50.00% | 64.00% |
| Random | 3.1.5 | 7 | 1 | 9 | 538 | 87.50% | 43.75% | 58.33% |

## Selected charts by pattern

| Pattern | Positive | Detected (TP) | Missed (FN) | False alarm (FP) |
|---|---:|---:|---:|---:|
| Double Bottom | 7 | 5 → 5 | 2 → 2 | 0 → 0 |
| Double Top | 5 | 5 → 5 | 0 → 0 | 0 → 0 |
| Inverse Head & Shoulders | 4 | 1 → 2 | 3 → 2 | 1 → 1 |
| Head & Shoulders | 2 | 0 → 0 | 2 → 2 | 0 → 0 |
| Support Bounce | 4 | 3 → 4 | 1 → 0 | 3 → 2 |
| Resistance Rejection | 9 | 7 → 7 | 2 → 2 | 1 → 1 |
| Resistance Breakout | 7 | 6 → 6 | 1 → 1 | 0 → 0 |
| Support Breakdown | 7 | 6 → 7 | 1 → 0 | 1 → 1 |
| Bullish Retest | 5 | 4 → 4 | 1 → 1 | 0 → 0 |
| Bearish Retest | 3 | 2 → 2 | 1 → 1 | 0 → 0 |
| Ascending Triangle | 10 | 7 → 7 | 3 → 3 | 1 → 2 |
| Descending Triangle | 8 | 5 → 6 | 3 → 2 | 0 → 0 |
| Triple Bottom | 4 | 3 → 2 | 1 → 2 | 2 → 0 |
| Triple Top | 7 | 1 → 5 | 6 → 2 | 0 → 0 |
| Bullish Engulfing | 8 | 7 → 8 | 1 → 0 | 0 → 0 |
| Bearish Engulfing | 8 | 8 → 8 | 0 → 0 | 0 → 0 |
| Bullish Pin Bar | 8 | 8 → 8 | 0 → 0 | 0 → 0 |
| Bearish Pin Bar | 8 | 8 → 8 | 0 → 0 | 0 → 0 |

## Replay of previously seen panels

| Sample | Version | TP | FP | FN | TN | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| First panel, Selected | 3.1.3 | 101 | 9 | 52 | 361 | 91.82% | 66.01% | 76.81% |
| First panel, Selected | 3.1.4 | 117 | 25 | 36 | 345 | 82.39% | 76.47% | 79.32% |
| First panel, Selected | 3.1.5 | 117 | 17 | 36 | 353 | 87.31% | 76.47% | 81.53% |
| First panel, Random | 3.1.3 | 14 | 5 | 13 | 808 | 73.68% | 51.85% | 60.87% |
| First panel, Random | 3.1.4 | 18 | 7 | 9 | 806 | 72.00% | 66.67% | 69.23% |
| First panel, Random | 3.1.5 | 16 | 6 | 11 | 807 | 72.73% | 59.26% | 65.31% |
| Test v2, Selected | 3.1.3 | 165 | 13 | 64 | 517 | 92.70% | 72.05% | 81.08% |
| Test v2, Selected | 3.1.5 | 181 | 17 | 48 | 513 | 91.41% | 79.04% | 84.78% |
| Test v2, Random | 3.1.3 | 2 | 7 | 3 | 555 | 22.22% | 40.00% | 28.57% |
| Test v2, Random | 3.1.5 | 3 | 5 | 2 | 557 | 37.50% | 60.00% | 46.15% |

## Reproduction

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
foreach ($panel in "314","315") {
    & $py -m dataset.holdout314 verify --panel $panel
    foreach ($version in "3.1.3","3.1.4","3.1.5") {
        & $py -m scripts.benchmark18 --holdout $panel --version $version
    }
}
Pop-Location
.\backsketch.ps1 demo-methods -Horizons 14,7,30
```

## Related files

[PROTOCOL.md](PROTOCOL.md) · [pilot.json](pilot.json) · [manifest.json](manifest.json) · [comparison.csv](comparison.csv) · [cases.csv](cases.csv) · [PROTOCOL.md](../holdout314/PROTOCOL.md) · [v2 guide](../v2/README.md) · [PROTOCOL.md](../PROTOCOL.md) · [presets.py](../../../apps/api/app/engine/presets.py) · [swings.py](../../../apps/api/app/engine/swings.py) · [matching.py](../../../apps/api/app/engine/matching.py) · [inputs.json](../holdout314/inputs.json) · [inputs.json](inputs.json)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/labels18/holdout315/README.md)
