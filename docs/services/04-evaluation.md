# Directional evaluation

For a match confirmed on UTC day D, retrieve the close on D and exactly D + H, where H is 7, 14 or 30 calendar days. The raw percentage change is `100 × (target / initial − 1)`. A missing target or a target beyond the test range leaves the event unresolved.

| Prediction | Correct when the minimum move is m percent |
| --- | --- |
| Up | Change is strictly greater than m |
| Down | Change is strictly less than −m |

A flat return fails both directions at m = 0. Preserve the sign of the original return. Report correct and incorrect counts separately. Divide correct by the sum of both counts. A zero denominator yields no percentage. Flag observations affected by the sketch's source dates and inspect their eligibility separately.

For example, 8 correct bullish calls out of 10 and 1 correct bearish call out of 5 yield 9/15, or 60% overall. Averaging percentages would give each direction the same weight despite different sample sizes.

[Evaluation code](../../apps/api/app/engine/evaluate.py) · [Historical results](../historical-outcomes.md)
