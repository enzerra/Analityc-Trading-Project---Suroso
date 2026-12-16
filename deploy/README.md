# Deploy Xemem

The [public site](https://xemem.vercel.app/) and [workspace](https://xemem.vercel.app/workspace/) share one Vercel project, `xemem`. Vercel serves static assets from `public/` and routes protected HTML and API requests to `app.main:app`. Neon PostgreSQL and FastAPI run in Singapore. The current release process uses the CLI. Pushing to GitHub and promoting a release are separate operations.

## Configure the server

- Use Neon's pooled `DATABASE_URL` for normal requests and `DATABASE_URL_UNPOOLED` for migrations. Keep the production database separate from the local test cluster.
- Set `COINGECKO_API_KEY` and the optional `GEMINI_API_KEY` as sensitive variables. Set `GEMINI_MODEL=gemini-3.5-flash-lite`, `ALLOWED_ORIGINS=https://xemem.vercel.app`, `MATCHING_ENGINE_VERSION=3.1.5` and `OPENBLAS_NUM_THREADS=1`.
- Set `PRIVY_APP_ID`, enable email and register the production origin and `http://127.0.0.1:8100` in Privy. The API verifies ES256 tokens with [Privy's public keys](https://docs.privy.io/authentication/user-authentication/access-tokens). The client needs no app secret.
- Generate `JUDGE_CODE_HASH` using the [private prompt](../README.md#local-access-without-an-external-account). Store only the hash in server configuration. Rotate the code after judging. Existing sessions remain active until logout or expiry.
- Serve Workspace HTML through FastAPI. The server requires authentication on Vercel. Revision `008` supplies access storage. An HttpOnly session lasts up to 24 hours. Judge logins receive separate workspaces. A returning Privy user or wallet address can reopen saved work.

## Release from PowerShell

Run the [web checks](../apps/web/README.md#testing) first. Review Alembic changes and ensure the prior application can still run on the upgraded schema. The staging script copies the selected API code, locked dependencies, public web files and routing configuration. Always deploy from staging to exclude local credentials and research files.

```powershell
python deploy/stage.py
Push-Location .local/xemem-auth
vercel link --yes --project xemem --scope project-data-sains
vercel.cmd env run -e production --scope project-data-sains "--" ..\..\apps\api\.venv\Scripts\python.exe ..\..\deploy\migrate.py
vercel deploy --prod --skip-domain --scope project-data-sains
```

Check the deployment URL from the CLI. Verify the homepage, anonymous redirect, login, logout, backtest, chart, Heatmap and AI Live snapshot. Confirm the deployment origin is authorized for the sign-in method under test. Assign the tested URL to `$deployment` before promoting.

```powershell
vercel promote $deployment --scope project-data-sains
Pop-Location
```

To roll back the application, promote the previous stable URL. Promotion leaves database changes in place. Review database recovery separately before changing a production schema.

## Verify live data

The backend uses short on-demand CoinGecko WebSocket subscriptions for SOL/USD. Revision `007` provides the PostgreSQL cache used for cross-worker refresh leases. Keys under `live/v1/` are separate from Orca pool entries. One worker owns each refresh. The shared cache holds SOL quotes for 10 seconds, the REST ticker batch for 30 seconds and intraday samples for five minutes. The server closes each socket after the first SOL/USD update so no background process needs to survive function suspension.

Verify `/api/v1/aggregator/chart` reports `source` and `updated_at`. A CoinGecko REST quote can take over if the WebSocket fails. The app switches to Coinbase if CoinGecko cannot supply a complete chart. Keep the key on the server. Confirm that historical runs use closed UTC days. The liquidation overlay uses five-minute SOL/USDT futures candles and open interest.

Revision `006` stores short-lived public snapshots. Expired snapshots cannot be reopened. New snapshots trigger cleanup. Gemini has a shared one-call-per-minute budget. Rule evidence and backtests remain available during quota limits.

Revision `007` adds `solana_pool_cache` for pool metrics and historical volume. Open [On-chain](https://xemem.vercel.app/workspace/#onchain), select a covered event and reconcile the chart marker against its date. Verify both the candidate counts and the snapshot ID before promotion.
