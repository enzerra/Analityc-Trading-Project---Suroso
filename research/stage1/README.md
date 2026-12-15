# First stage · five SOL/USD patterns

The historical test contains 19 agreed positive labels. The candidate retained the six baseline detections and recovered six more. It produced six false alarms and missed seven positives. Of 300 possible decisions, 260 received a firm consensus. Retain 3.1.5 in the app.

Read each direction separately. Aggregate counts conceal low support or resistance coverage and scarcity of confirmed retests. Further experiments focus on [three directions](../focus3/README.md). The original protocol, ballots and profile identify the inputs used to select the candidate.

## Primary test on 60 charts

| Pattern | Scored / 60 | Positive | TP | FP | FN | TN | Precision | Recall | F1 3.1.5 → candidate | Anchor agreement / TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Support Bounce | 39 | 5 | 3 | 1 | 2 | 33 | 75% | 60% | 57.14% → 66.67% | 2/3 |
| Resistance Rejection | 52 | 3 | 2 | 3 | 1 | 46 | 40% | 66.67% | 0% → 50% | 2/2 |
| Resistance Breakout | 56 | 4 | 4 | 1 | 0 | 51 | 80% | 100% | 66.67% → 88.89% | 2/4 |
| Support Breakdown | 55 | 4 | 2 | 0 | 2 | 51 | 100% | 50% | 40% → 66.67% | 2/2 |
| Bullish Retest | 58 | 3 | 1 | 1 | 2 | 54 | 50% | 33.33% | 40% → 40% | 1/1 |
| **Combined** | **260/300** | **19** | **12** | **6** | **7** | **235** | **66.67%** | **63.16%** | **42.86% → 64.86%** | **9/12** |

## Selection and evaluation groups

| Group | Charts | Scored | Positive | TP | FP | FN | F1 3.1.5 → candidate |
|---|---:|---:|---:|---:|---:|---:|---:|
| Development 2021–22 | 60 | 252 | 14 | 12 | 1 | 2 | 60.00% → 88.89% |
| Validation 2023–24 | 60 | 256 | 19 | 13 | 0 | 6 | 46.15% → 81.25% |
| Test 2025–26 | 60 | 260 | 19 | 12 | 6 | 7 | 42.86% → 64.86% |
| ↳ Test Random | 30 | 129 | 10 | 7 | 3 | 3 | 40.00% → 70.00% |
| ↳ Test Selected | 30 | 131 | 9 | 5 | 3 | 4 | 46.15% → 58.82% |
| All new samples, descriptive | 180 | 768 | 52 | 37 | 7 | 15 | 48.65% → 77.08% |
| Previous audit, descriptive | 180 | 813 | 59 | 35 | 10 | 24 | 63.64% → 67.31% |

## Chronological replay

| Pattern | 30 days | 90 days | 180 days | 365 days | Full archive 3.1.5 → candidate |
|---|---:|---:|---:|---:|---:|
| Support Bounce | 6 | 22 | 33 | 68 | 168 → 332 |
| Resistance Rejection | 3 | 15 | 31 | 53 | 150 → 239 |
| Resistance Breakout | 0 | 1 | 5 | 10 | 39 → 58 |
| Support Breakdown | 1 | 4 | 5 | 9 | 30 → 54 |
| Bullish Retest | 0 | 1 | 3 | 7 | 20 → 30 |

## Reproduction

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m stage1.panels
& $py -m stage1.fit
& $py -m stage1.evaluate
& $py -m stage1.history
& $py -m stage1.sensitivity
& $py -m stage1.viewer
& $py -m stage1.ballots prepare
& $py -m pytest -q tests/test_stage1.py
Pop-Location
```

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m stage1.ballots lock "$HOME\Downloads\jawaban-A.json"
& $py -m stage1.ballots lock "$HOME\Downloads\jawaban-B.json"
& $py -m stage1.ballots consensus
& $py -m stage1.sensitivity --human
```

## Related files

[stage1](../../apps/api/stage1) · [PROTOCOL.md](PROTOCOL.md) · [profile.json](profile.json) · [metrics.csv](metrics.csv) · [decisions.csv](decisions.csv) · [errors.csv](errors.csv) · [review.json](review.json) · [activity.csv](activity.csv) · [paired.csv](paired.csv) · [new.json](new.json) · [audit.json](audit.json) · [ablation.csv](ablation.csv) · [sealed.json](sealed.json) · [engine.py](../../apps/api/stage1/engine.py) · [replay.json](replay.json) · [context.csv](context.csv) · [continuous.csv](continuous.csv) · [events.csv](events.csv) · [zones guide](../recognition316/zones/README.md) · [v4 guide](../v4/README.md) · [RUNBOOK.md](../recognition316/RUNBOOK.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/stage1/README.md)
