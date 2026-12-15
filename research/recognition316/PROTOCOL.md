# Locked recognition comparison

The production reference uses 3.1.5, profile `ohlc-6`, band-three DTW at 85 and migration 004 templates. Evaluate visual confirmation at the exact decision day. The 1/12 finding belongs to T35. Preserve T40, T41 and the cross-asset panels as distinct populations.

Use the same 38-bar context for both engines. Record true positives, false alarms and misses only on definite judgments. Report unmatched detections, ambiguous cases and zero denominators. Track the first time each pivot and confirmation become observable. Zero delay among exact matches alone cannot show early detection.

Separate development from evaluation windows. Freeze parameters before reading the blind sample. Run chronological replay against batch processing and perturb later prices to test earlier decisions. Do not promote a candidate on recall alone.

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/recognition316/PROTOCOL.md)
