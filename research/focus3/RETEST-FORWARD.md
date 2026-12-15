# Prospective Bullish Retest review

The calendar audit found 2,403 dates from 17 May 2020 through 14 December 2026. The existing retest set used 2,047 and the exclusion lists covered the remaining 356. Additional Binance.US and Crypto.com histories supplied no unused eligible end dates.

Begin on 15 December 2026 UTC, closed at 07:00 Jakarta time on 16 December. A 38-day window first falls entirely after the archive on 21 January 2027. Take chronological batches of 1–30 closed Coinbase days without screening for signals. Reject gaps and missing volume. Freeze the candidate and record a price manifest.

Two independent AI sessions review anonymized charts. Each writes a tab-separated `A.tsv` or `B.tsv` with columns `id`, `t` and `note`. Use `Y:peak1,peak2,breakout` with candle numbers, `N` or `?`. Only firm agreement enters the score. Report disagreements, unique dates, positive counts and intervals. Verify chronological replay before aggregating batches. Run the scoring step only after both files exist.

The internal targets are at least 85% precision, 80% recall and 82% F1 for each pattern. A missing denominator leaves the target unproven. These metrics refer to visual recognition on closed daily SOL/USD charts.

## Reproduction

```powershell
Push-Location apps/api
$py = ".\.venv\Scripts\python.exe"
& $py -m focus3.retest_forward status

& $py -m focus3.retest_forward prepare --start 2026-12-15 --end 2026-12-15

& $py -m focus3.retest_forward score --start 2026-12-15 --end 2026-12-15
Pop-Location
```

## Related files

[BULLISH-RETEST.md](BULLISH-RETEST.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/focus3/RETEST-FORWARD.md)
