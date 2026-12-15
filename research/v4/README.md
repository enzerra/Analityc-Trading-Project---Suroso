# V4 research data

The 14 December 2026 release supplies independent inputs for shape retrieval and future-direction experiments. Start with the frozen input inventory, manifest and audit script. Keep provider, asset and interval together as the series key. A daily price candle and its later direction label become available at different times.

The local build includes `sol_patterns.npz` for 17-day SOL windows, `pilot_labels.npz` for visual judgments, `qetch.npz` for sketch queries and `synthetic_train.npz` for generated training examples. Preserve their separate provenance. See the [model protocol](PROTOCOL-ML.md) and [recorded results](results/README.md).

## Market coverage by series

| Series | Candle | Feature rows | Available 14-day labels |
|---|---:|---:|---:|
| CoinGecko SOL/USD 1 day, BackSketch reference | 2,425 | 2,359 | 2,289 |
| Coinbase SOL/USD 1 hour | 47,803 | 47,669 | 45,317 |
| Coinbase SOL/USD 4 hours | 11,948 | 11,816 | 11,228 |
| Coinbase SOL/USD 1 day | 1,989 | 1,857 | 1,759 |
| Coinbase 10 other assets, 1 day | 22,529 | 22,199 | 21,639 |
| **Total 14 Series** | **86,694** | **85,900** | **82,232** |

## Reproduction

```powershell
Set-Location research/v4
if (!(Test-Path .venv/Scripts/python.exe)) { uv venv --python 3.12 .venv }
$py = ".\.venv\Scripts\python.exe"
uv pip sync --python $py --only-binary :all: requirements-win-py312.txt
uv pip check --python $py
& $py -m pytest -q
& $py benchmark.py train --series all
& $py publish.py
```

```python
from dataset.build import DEST, verify_output
from dataset.folds import walk_forward

verify_output(DEST)
for year, (x_train, y_train), (x_test, y_test) in walk_forward(
    DEST / "coingecko_SOL_USD_1d", horizon=14
):
    print(year, x_train["curve"].shape, x_test["curve"].shape)
```

```powershell
$review = "../../.local/v4-review"
& .\.venv\Scripts\python.exe -m dataset merge "$review/BackSketch-V4-A.json" "$review/BackSketch-V4-B.json" "$review/BackSketch-Consensus.npz"
```

```powershell

Set-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m dataset verify
$env:PYTHONPATH = (Get-Location).Path
& $py ../../research/v4/audit.py
& $py -m pytest -q -k dataset

& $py -m dataset fetch
& $py -m dataset --folder ../../.local/datasets/ulangan build
& $py -m dataset --folder ../../.local/datasets/ulangan review --out ../../.local/penilai-ulangan
```

## Related files

[manifest.json](manifest.json) · [inputs.json](inputs.json) · [dataset](../../apps/api/dataset) · [audit.py](audit.py) · [results guide](results/README.md) · [PROTOCOL-ML.md](PROTOCOL-ML.md) · [scores.csv](results/scores.csv) · [decision.json](results/decision.json) · [models.py](models.py) · [Project guide](../../README.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/v4/README.md)
