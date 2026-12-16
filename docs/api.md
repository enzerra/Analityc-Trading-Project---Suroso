# Xemem API v1

[OpenAPI schema](openapi.json) · [Local Swagger UI](http://127.0.0.1:8100/docs) · [Synthetic examples](examples.json) · [Method examples](methods-examples.json)

Use `/api/v1` on the same origin as the web app. Keep cookies across requests, send JSON for writes and treat dates as UTC calendar dates. Examples from earlier engines illustrate the response structure. The current schema and the version saved on the run determine the exact fields.

## Authentication

| Request | Purpose |
| --- | --- |
| `GET /auth/session` | Read the current login state and available providers. |
| `POST /auth/judge` | Submit a six-character code in `code`. Each successful login starts a separate workspace. |
| `POST /auth/privy` | Exchange a Privy access token in `token` for an app session. |
| `POST /auth/challenge` and `POST /auth/wallet` | Request a short-lived challenge and verify the wallet proof. Sign only the supplied message and keep the same browser session. |
| `POST /auth/logout` | Revoke the current session and clear its cookie. |

Use the browser sign-in flow for manual testing. The session cookie is HttpOnly. Do not log challenge proofs, access tokens or judge codes. A private strategy or run belongs to the authenticated identity.

## Reproduce a historical run

1. Get `/coins`. Retrieve `/market/solana?start=2025-01-01&end=2025-12-31` and keep the returned dataset hash.
2. Read `/strategies?page=1&page_size=50`. Select a strategy ID or create a [sketch](draw-pattern.md). Both `POST /strategies` and `POST /backtests` use a fresh UUID in `Idempotency-Key`. Reuse that key only to retry the same request.
3. Send the following body to `POST /backtests`. Replace the example UUID with your strategy ID. Include `expected_dataset_hash` from step one to require the same data.

```json
{
  "strategy_id": "c7365ca3-b6e2-4ab5-96b5-0c24fe0edeac",
  "coin_id": "solana",
  "timeframe": "1d",
  "start_date": "2025-01-01",
  "end_date": "2025-12-31",
  "directions": ["bullish", "bearish"],
  "horizon_days": 14,
  "similarity_threshold": 85,
  "min_move_pct": 0
}
```

4. Retrieve `GET /backtests/{id}` and page through `GET /backtests/{id}/matches?page=1&page_size=50`. Use `direction` and `view` where appropriate. Inspect individual matches at `/backtests/{id}/matches/{match_id}`. Verify the outcome with the [evaluation rules](services/04-evaluation.md).
5. Request `GET /comparisons?run_id={a}&run_id={b}` for compatible runs. Repeat `run_id` for additional methods. The [results guide](services/06-results.md) explains denominators.
6. Retrieve `GET /onchain/solana` and `GET /backtests/{id}/onchain` to check the selected pool, coverage, groups and event IDs. See the [recorded verification](solana-onchain-check.md).

## SOL baseline and calendar years

Completed built-in backtests on engine 3.1.5 include two optional fields in the stored summary returned by `POST /backtests` and `GET /backtests/{id}`. Older reports and custom sketches can omit both. Existing counts and combined accuracy retain their definitions.

- `summary.baseline` maps each requested direction to `hits`, `days`, `rate_pct` and `difference_pp`. Days require the method's full continuous lookback and a closed price exactly one horizon later inside the selected period. Include days with and without a signal. A move equal to the threshold counts as a miss.
- `summary.yearly_performance` is an ascending list of `year`, `partial` and `directions`. Each requested direction contains the usual outcome totals and its own `baseline`. Group by UTC confirmation date, including when the target falls in a later year. Count missing or out-of-period targets as unresolved for patterns and exclude them from baseline days.

The baseline rate is `100 × hits / days`. Subtract it from `100 × correct / evaluated` before rounding the difference to two decimals. Undefined rates and differences use `null`. A partial year lacks at least one calendar day of observations, including when the selected date range covers only part of that year. Overlap counts refer to the full test. For a worked example see [historical outcomes](historical-outcomes.md).

## AI Live

Request `GET /aggregator/chart` for candles or `GET /aggregator/recommendations?horizon=7` for the ranked chart snapshot. Add `date=YYYY-MM-DD` for a historical day. The allowed horizons are 7, 14 and 30 days. The current day is provisional. Empty results are valid.

Read `chart.source` (`CoinGecko` or `Coinbase Exchange`), `updated_at` and `provisional_date` from the response. A live CoinGecko chart includes `transport` (`websocket` or `rest`). To replay a historical match, add `provider=coingecko` or `provider=coinbase` to the dated chart request. A pinned replay fails if its source is unavailable. It never silently switches histories.

`GET /aggregator/ticker` returns `source`, `currency` and `quotes` indexed by symbol. Each quote includes `price` in USD, `change` in percentage points over 24 hours, and `time` in Unix seconds. Missing assets are omitted. A 503 signals that a fresh batch is unavailable.

Read `GET /aggregator/explanations/{snapshot_id}` asynchronously. Render only evidence tied to the visible snapshot. Send the IDs from one displayed card to `POST /aggregator/backtests`.

```json
{
  "snapshot_id": "<snapshot_id returned by recommendations>",
  "method_id": "<method_id from the selected card>"
}
```

An older card cannot borrow another snapshot's events. If the snapshot has expired, reload recommendations and ask the user to select again. When Gemini is unavailable the rules can still explain the candidates.

## Handling failures

Check the HTTP status and structured error code before displaying a message. Reauthenticate an expired session, reload a changed strategy or dataset before retrying, and respect rate limits. Keep the last successful live timestamp visible during an outage. Never fill missing prices or outcomes with zeros.

The [market](services/01-market.md), [strategy](services/02-strategy.md), [matching](services/03-matching.md) and [run](services/05-backtests.md) guides describe the underlying invariants.
