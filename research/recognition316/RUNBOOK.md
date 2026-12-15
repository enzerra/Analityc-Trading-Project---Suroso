# Reproduce the recognition audit

Use Windows PowerShell at the repository root and Python 3.12 with the locked API environment. Run the [application setup](../../README.md#run-locally) first. Verify the input hashes before comparing a local output with the archived result. Some commands require historical files stored outside Git.

Generate the packet before collecting votes. Preserve the blinded order and do not expose predictions. Verify the locked labels, then run the comparison and chronological replay. Keep the research output in its dedicated local directory. The candidate requires no production migration or engine setting.

## Reproduction

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m recognition316.inputs daily
& $py -m scripts.extra15
& $py -m scripts.t41_forensics
& $py -m scripts.t41_visual
& $py -m scripts.blind316 prepare
& $py -m scripts.blind316 pilot
& $py -m recognition316.diagnose
& $py -m recognition316.sweep
& $py -m recognition316.fit
& $py -m recognition316.evaluate
& $py -m recognition316.additional
& $py -m recognition316.simulate
& $py -m recognition316.history
& $py -m recognition316.viewer
Pop-Location
```

```powershell
.\backsketch.ps1 check
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m pytest -q tests/test_recognition316.py tests/test_blind316.py tests/test_t41_forensics.py
& .\.venv\Scripts\ruff.exe check recognition316 scripts/blind316.py scripts/extra15.py scripts/t41_forensics.py scripts/t41_visual.py tests/test_recognition316.py tests/test_blind316.py tests/test_t41_forensics.py

$env:MATCHING_ENGINE_VERSION = "3.1.5"
$env:BACKSKETCH_REVIEW_DIR = (Resolve-Path ../../.local/history/T41).Path
$env:BACKSKETCH_OHLC_DIR = (Resolve-Path ../../.local/history/T35).Path
$env:BACKSKETCH_HOLDOUT_DIR = (Resolve-Path ../../.local/history/T40).Path
& $py -m pytest -q -o addopts="" -m "live or performance" -k "not test_t09_live"
Pop-Location
```

## Related files

[v4 guide](../v4/README.md) · [v2 guide](../labels18/v2/README.md) · [holdout315 guide](../labels18/holdout315/README.md) · [SOURCES.md](SOURCES.md) · [profile.json](profile.json) · [PROTOCOL.md](PROTOCOL.md) · [blind guide](blind/README.md) · [metrics.csv](metrics.csv) · [comparison.csv](comparison.csv) · [parity.csv](parity.csv) · [periods.csv](periods.csv)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/recognition316/RUNBOOK.md)
