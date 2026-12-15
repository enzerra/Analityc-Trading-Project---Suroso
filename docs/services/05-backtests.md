# Historical runs

`POST /api/v1/backtests` binds a strategy, market interval and [evaluation settings](04-evaluation.md). Create a UUID idempotency key for each user action. Retrying the same body and key lets the service recognize the request. A changed configuration requires a fresh key.

Validate ownership and selected directions, load the requested [daily observations](01-market.md), check the expected dataset hash when provided and record the engine and strategy version. The matcher produces candidates before the evaluator reads later closes. Read the saved result to inspect that run again.

A stale market hash requires the user to review refreshed prices. A failed or timed-out request is distinct from a completed search with zero occurrences. For live cards, use the dedicated snapshot route described in the [API guide](../api.md).

[Run implementation](../../apps/api/app/runs.py) · [Results](06-results.md)
