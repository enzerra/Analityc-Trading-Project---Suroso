# Three-pattern selection protocol

Compare three directions against the stage-one profile. Preserve both breakout rules and the shipping engine. Use 38 consecutive positive-volume Coinbase daily candles ending on a closed UTC day. The initial packet hash is `45ce0f2c75277d1ac1d8129af5d1caf9f51d7b02b36ca1751ad7ad3dab61c197`. Exclude previously reviewed end dates.

Use 90 development charts from 2021–22, 106 validation charts from 2023–24 and 150 test charts from 2025–26 ending before 25 October 2026. Select 30, 34 and 50 randomly first. Enrich the remainder around raw price levels. Report the 14 December dates as a separate extension. Do not tune on either test group. Within-group windows can overlap.

Assign charts 1–120 to X/Y, 121–240 to X/Z and 241–360 to Y/Z. Hide dates, model output and other votes. Record Y, N or uncertain and anchor positions. Score Y/Y and N/N only. Freeze ballots before scoring.

For profile selection, subtract 0.15 times the sum of shortfalls from F1. Retain the six best distinct development outputs and two controls. Prefer validation passes, then the weighted score with 65% validation and 35% development, fewer validation false positives and lower profile index. Use development if validation has no positives. Report random and selected cases separately.

The internal targets are at least 85% precision, 80% recall and 82% F1 for each pattern. A missing denominator leaves the target unproven. These metrics refer to visual recognition on closed daily SOL/USD charts.

## Related files

[packet.py](../../apps/api/focus3/packet.py) · [extra.json](extra.json)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/focus3/PROTOCOL.md)
