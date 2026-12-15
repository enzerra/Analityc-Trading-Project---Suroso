# Checking Solana pool activity in Xemem

This check used real [Orca SOL/USDC pool data](https://www.geckoterminal.com/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE) and CoinGecko daily SOL/USD prices. The test ran on 16 December 2026 in Jakarta. Prices covered 15 December 2022 through 14 December 2026 UTC. Engine 3.1.5 evaluated both directions with a seven-day horizon and a zero minimum move. Shape methods used 85/100 similarity. OHLC rules used their own criteria.

## Results

Fractions show correct calls divided by evaluated events. Different methods can fire on the same day. A 0/0 cell has no measurable accuracy.

| Strategy family | Found | Covered | Above median | At or below median | Incomplete volume | Unresolved |
|---|---:|---:|---:|---:|---:|---:|
| Double Bottom / Top | 24 | 1/2 | 0/1 | 1/1 | 22 | 0 |
| Head & Shoulders / Inverse | 2 | 0/0 | 0/0 | 0/0 | 2 | 0 |
| Support / Resistance | 203 | 18/31 | 7/12 | 11/19 | 172 | 0 |
| Breakout / Breakdown | 51 | 5/7 | 2/2 | 3/5 | 44 | 0 |
| Breakout Retest | 23 | 2/4 | 1/2 | 1/2 | 19 | 0 |
| Triangle | 27 | 3/5 | 1/2 | 2/3 | 22 | 0 |
| Triple Bottom / Top | 1 | 0/0 | 0/0 | 0/0 | 1 | 0 |
| Engulfing | 75 | 5/9 | 1/3 | 4/6 | 66 | 0 |
| Pin Bar | 102 | 5/12 | 4/6 | 1/6 | 88 | 2 |

Of 508 events, 70 had both complete volume history and a known outcome. Another 436 lacked volume coverage and two were unresolved. No custom sketches were included. Only Support / Resistance had at least ten observations in both groups. The groups differed by about 0.44 percentage points. These samples provide insufficient evidence that the volume filter improves accuracy.

## Reproduce the check

1. Fetch [daily pool OHLCV](https://docs.coingecko.com/reference/pool-ohlcv-contract-address) for network `solana`, token `base` and currency `usd`. Set `before_timestamp` to one second before the oldest timestamp on the previous page. Exclude the open day. This check found 228 consecutive days from 1 May to 14 December 2026 UTC.
2. Fetch all match pages for every run. On confirmation day D, compare D−1 volume to the median from D−31 through D−2. Require all 31 previous days and a positive median. The first eligible confirmation day was 1 June 2026.
3. Compare event IDs, groups, ratios and outcomes with `GET /api/v1/backtests/{id}/onchain`. Independent calculations from raw pool observations and API outcomes matched the IDs and group counts for all nine families. This verifies the volume integration. Visual detection requires separate labels.
4. In [AI Live](https://xemem.vercel.app/workspace/#live), compare the card and its backtest using the same snapshot and method ID. Keep Coinbase and CoinGecko histories separate.

The [demo](https://xemem.vercel.app/workspace/#onchain) uses rolling dates. Choose the dates above manually. Provider revisions can change later results.
