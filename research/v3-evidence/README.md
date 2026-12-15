# Evidence behind the V3 rule choice

This follow-up isolates Double Bottom and Double Top. It recombines frozen events from the earlier study while retaining the V2 head-and-shoulders logic and a DTW band of three for custom templates. Compare the 25% directional-change rule with the V2 and local-pivot alternatives.

The table reports detector F1. An improvement on T41 can coexist with a decline in 2025. Separate sketch retrieval, paired event differences and chance checks are available in the linked CSV files. Reuse of known dates makes this an exploratory choice.

## Double formations across review periods

| Double rule | F1 T41 | F1 2022-24 | F1 2025 | F1 Jan-Nov 2026 | Selection criterion |
|---|---:|---:|---:|---:|---|
| V2, local 12.5% | 17.14% | 93.33% | 40.00% | 60.87% | Baseline |
| local 25% | 41.86% | 93.33% | 40.00% | 66.67% | Pass |
| PIP 25% | 50.00% | 93.33% | 33.33% | 66.67% | Decline in 2025 |
| **DC 25%** | **51.06%** | **93.33%** | **40.00%** | **70.97%** | **Pass** |
| PIP and DC | 47.83% | 93.33% | 40.00% | 70.97% | Pass |
| PIP or DC | 53.06% | 93.33% | 33.33% | 66.67% | Decline in 2025 |
| Two of three | 47.83% | 93.33% | 40.00% | 66.67% | Pass |

## Reproduction

```powershell
$env:PYTHONUTF8 = "1"
$env:OPENBLAS_NUM_THREADS = "1"
$api = (Resolve-Path apps/api).Path
$python = Join-Path $api ".venv\Scripts\python.exe"
$env:PYTHONPATH = "$api;$((Resolve-Path research/pre-v3).Path)"
Set-Location research/v3-evidence
& $python -m pytest -q test_evidence.py ../pre-v3/test_audit.py ../pre-v3/test_study.py
& "$api\.venv\Scripts\ruff.exe" check .
& $python votes.py
```

## Related files

[BackSketch-Riset-V3.pdf](BackSketch-Riset-V3.pdf) · [SOURCES.md](SOURCES.md) · [PROTOCOL.md](PROTOCOL.md) · [pre-v3 guide](../pre-v3/README.md) · [events.csv](../pre-v3/events.csv) · [study.py](../pre-v3/study.py) · [matching.py](../../apps/api/app/engine/matching.py) · [Project guide](../../README.md) · [votes.csv](votes.csv) · [retrieval.csv](retrieval.csv) · [retrieval_by_target.csv](retrieval_by_target.csv) · [audit.csv](audit.csv) · [paired.csv](paired.csv) · [chance.csv](chance.csv) · [checksums.sha256](checksums.sha256)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/v3-evidence/README.md)
