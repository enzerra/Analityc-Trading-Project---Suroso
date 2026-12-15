# Support Bounce · successive exchange tests

The three revisions used 240 spot charts across Gemini, Kraken and Bitstamp. Each window contains 38 closed UTC daily candles. Two separate AI sessions reviewed each chart. End dates differ between panels. Read each revision at the time its panel opened. Reuse of known cases is development evidence. The candidate remains internal.

The internal targets are at least 85% precision, 80% recall and 82% F1 for each pattern. A missing denominator leaves the target unproven. These metrics refer to visual recognition on closed daily SOL/USD charts.

## Results at first disclosure of each panel

| Panel and version | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| Gemini 96 · previous sweep | 15 | 3 | 7 | 83.33% | 68.18% | 75% |
| Gemini 96 · revision 1 | 16 | 4 | 6 | 80% | 72.73% | 76.19% |
| Kraken 72 · previous sweep | 11 | 0 | 10 | 100% | 52.38% | 68.75% |
| Kraken 72 · revision 1 | 12 | 0 | 9 | 100% | 57.14% | 72.73% |
| Kraken 72 · revision 2 | 11 | 0 | 10 | 100% | 52.38% | 68.75% |
| Bitstamp 72 · 3.1.5 | 18 | 1 | 11 | 94.74% | 62.07% | 75% |
| Bitstamp 72 · previous sweep | 21 | 0 | 8 | 100% | 72.41% | 84% |
| Bitstamp 72 · revision 3 | 21 | 0 | 8 | 100% | 72.41% | 84% |

## Reproduction

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.support_check gemini
& $py -m focus3.support_response_check gemini
& $py -m focus3.support_response_check kraken
& $py -m focus3.support_response_check kraken --restored
& $py -m focus3.support_response_check bitstamp
Pop-Location
```

## Related files

[support_reclaim.py](../../apps/api/focus3/support_reclaim.py) · [support_response.py](../../apps/api/focus3/support_response.py) · [support_restored.py](../../apps/api/focus3/support_restored.py) · [SUPPORT-RECLAIM-PROTOCOL.md](SUPPORT-RECLAIM-PROTOCOL.md) · [SUPPORT-RESPONSE-PROTOCOL.md](SUPPORT-RESPONSE-PROTOCOL.md) · [SUPPORT-RESTORED-PROTOCOL.md](SUPPORT-RESTORED-PROTOCOL.md) · [support-restored-lock.json](support-restored-lock.json)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/focus3/SUPPORT-BOUNCE-RESULTS.md)
