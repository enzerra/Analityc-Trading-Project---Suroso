# Market data

`GET /api/v1/market/solana?start=2025-01-01&end=2025-12-31` requests an inclusive daily SOL/USD period. Dates represent UTC days. Use completed days and at most 1,461 observations. Keep the returned dataset hash with the chart so a [run](05-backtests.md) can check the exact input.

The [market adapter](../../apps/api/app/market.py) reads cached observations and retrieves missing data from CoinGecko when configured. Preserve gaps. A missing close can invalidate a window or make its outcome unavailable. A provider failure must remain distinguishable from a valid search with no matches.

CoinGecko live samples, Coinbase fallback bars, Solana pool volume, exchange depth estimates and futures open interest each have separate timestamps and units. Keep these outside historical spot prices. Local CSV imports and simulations are browser data sources.

[API walkthrough](../api.md) · [Strategy service](02-strategy.md)
