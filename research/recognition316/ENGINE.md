# From raw candles to a confirmation

Start with the UTC OHLC series and label the last closed candle D. Verify ordering, valid prices and gaps before scoring. Construct pivots from the available prefix. A pivot that needs right-hand observations becomes usable only once those bars have closed. Audit candidate generation, similarity, structural checks, confirmation and overlap suppression separately.

The experimental detector compares several pivot scales and volatility-normalized distances. A two-extremum reversal needs an intervening swing and neckline close. A head-and-shoulders formation needs a distinct central extreme. Triple formations need three separated contacts. A triangle needs converging boundaries and a qualifying close. A high shape score cannot substitute for these conditions.

For support and resistance, inspect the approach, contact, prior pivot and close back inside the level. For a break, check which side closed beyond the level first. For a retest, require an earlier break and a return. Engulfing and pin bars depend on body and wick proportions. Preserve first-seen time for all evidence.

See the [implementation](../../apps/api/recognition316/core.py) for the precise parameters. The linked original specification records every historical parameter by direction. The [rejection audit](t41.md) shows why changing only the DTW cutoff can leave most misses unchanged.

## Reproduction

```python
from recognition316.fit import load_profile
from recognition316.inputs import DAY, RULES, gecko, iso
from recognition316.stream import Scanner

def explain(k, at, decision):
    if k == 0:
        print(iso(at), RULES[k], decision.state, decision.reason)

scanner = Scanner("CoinGecko-SOL-USD", DAY, load_profile(), logger=explain)
for candle in gecko():
    for event in scanner.push(candle, asof=candle.time + DAY):
        print(event.uid, event.state, iso(event.at), iso(event.first_seen))
```

## Related files

[market.py](../../apps/api/app/market.py) · [inputs.py](../../apps/api/recognition316/inputs.py) · [runs.py](../../apps/api/app/runs.py) · [004_builtin.py](../../apps/api/alembic/versions/004_builtin.py) · [matching.py](../../apps/api/app/engine/matching.py) · [rules.py](../../apps/api/app/engine/rules.py) · [swings.py](../../apps/api/app/engine/swings.py) · [t41.md](t41.md) · [presets.py](../../apps/api/app/engine/presets.py) · [diagnose.py](../../apps/api/recognition316/diagnose.py) · [errors315.csv](errors315.csv) · [t41-cases.csv](t41-cases.csv) · [pilot-errors.csv](pilot-errors.csv) · [errors.csv](errors.csv) · [reversals.csv](reversals.csv) · [core.py](../../apps/api/recognition316/core.py) · [profile.json](profile.json) · [ablation.csv](ablation.csv) · [stream.py](../../apps/api/recognition316/stream.py)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/recognition316/ENGINE.md)
