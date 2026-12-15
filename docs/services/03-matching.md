# Matching

The [matcher](../../apps/api/app/engine/matching.py) treats a user sketch as a time-ordered curve. For the variable-length search, take the duration in days and multiply it by 0.75, 0.875, 1, 1.125 and 1.25. Round half up, add the initial point and use at least five samples. Remove duplicate lengths.

Normalize the time and price ranges, resample the curve at 32 positions and compare it to eligible windows. MAE measures pointwise error. Banded dynamic time warping allows limited shifts along the time axis. The normalized distance yields a score of `100 × (1 − distance)` clipped to 0–100. A score of 85 describes shape resemblance.

Built-in families can require pivots, neckline confirmation, level tests or candle geometry. The selected engine version determines the rule. For shape searches, prefer the strongest eligible match per direction and date. Suppress overlapping near duplicates using the applicable day and overlap limits. Keep confirmation dates separate from the later [evaluation](04-evaluation.md).

[Engine guide](../engine-v3.1.md) · [Sketch workflow](../draw-pattern.md)
