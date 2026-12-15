# Prospective Resistance Rejection review

Start on 15 December 2026 UTC. Deterministically select four of every seven dates before observing prices or labels. Never replace a date because of an outcome or disagreement. Retry missing days in chronological order. Use 38 closed daily Coinbase spot candles ending on D for both the candidate and 3.1.5.

Two separate AI sessions receive only the numbered chart. A positive approaches a prior high from below, tests it and closes below it with visible rejection. Use `Y:24,30` for two example anchors, `N` for absence or `?` for uncertainty. Each date has `A.tsv` and `B.tsv` with tab-separated `id`, `r` and `note`. The one-chart ID is 1. Only Y/Y and N/N count. Report excluded predictions and uncertain decisions.

Require all targets cumulatively and in the two most recent complete consecutive blocks. Each block needs at least 28 selected charts and five agreed positives. End dates cannot overlap between blocks. Report intervals and acknowledge overlapping context. Never tune on this sample. Keep outputs under `.local/focus3/resistance-forward`. Run score only after both votes arrive.

The internal targets are at least 85% precision, 80% recall and 82% F1 for each pattern. A missing denominator leaves the target unproven. These metrics refer to visual recognition on closed daily SOL/USD charts.

## Reproduction

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.resistance_forward status
& $py -m focus3.resistance_forward prepare --day 2026-12-15

& $py -m focus3.resistance_forward score --day 2026-12-15
Pop-Location
```

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/focus3/RESISTANCE-FORWARD.md)
