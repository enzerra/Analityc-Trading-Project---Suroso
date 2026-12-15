# Xemem

**Draw a pattern on a Solana chart. Find when it happened before. See what followed.**

[Open Xemem](https://xemem.vercel.app/) · [Try simulated candles](https://xemem.vercel.app/workspace/?demo=1) · [Inspect Solana pool activity](https://xemem.vercel.app/workspace/#onchain) · [Run locally](#run-locally) · [API](docs/api.md)

A trader sees SOL bouncing off a price level. How often did similar bounces finish higher a week later? Did the answer change when trading activity on Solana was unusually high? Xemem lets you ask both questions in one chart, inspect the individual dates and see exactly which observations contributed to the answer.

The workspace combines daily SOL/USD prices from CoinGecko, on-chain activity from a Solana liquidity pool, live market data from Coinbase and a reproducible backtest engine. You can use a built-in method, sketch your own idea or start with a live candidate.

![Xemem comparing three methods over four years. The chart shows running directional accuracy and the table shows the observations behind it.](docs/images/compare.png)

*An example from the deployed workspace. In this 14-day run, Pin Bar had 53 correct calls out of 98 evaluated signals. Head & Shoulders had only two observations. Read the sample size alongside the percentage.*

## Try it in three minutes

| Time | Action | What to look for |
| --- | --- | --- |
| 0:00 | Click **Open workspace**. Choose Privy email, Phantom, MetaMask or **Use judge code**. | Enter the six-character code supplied privately if you are judging the demo. A wallet signs a login message. No payment or transaction is required. |
| 0:20 | Select **Support / resistance**, **Bullish**, **4Y** and **7 days**. Run the backtest. | The chart and test period change together. Check the data source and last closed UTC day. |
| 0:50 | Open **Results** and select an occurrence. | Locate the confirmation candle, then compare its close with the close seven calendar days later. Try an incorrect call too. |
| 1:15 | Open **On-chain** and select a covered event. | Compare prior-day SOL/USDC pool volume with its trailing median. Count the dates with missing volume. |
| 1:45 | Choose **Compare**, add Pin Bar and a third method, then click **Run comparison**. | Highlight a line, change the range or use **Shared dates**. Return to Results to restore the candles. |
| 2:20 | Switch to **AI Live**, inspect a candidate and open its backtest. | Compare the shape score, reference score, rule status and evaluated outcomes. The card and event list share one snapshot. |

> **Known login issue.** Some Phantom users see error `-32000` after approving a message. Use MetaMask, email or the judge code if that happens. Never send anyone a recovery phrase or a signed message.

Prefer to draw? Open [the sketch tool](https://xemem.vercel.app/workspace/?mode=draw), mark the turning points in chronological order, save a version and run it over historical data. The [drawing guide](docs/draw-pattern.md) explains how to avoid testing a sketch against its own source interval.

## How to read a result

**Shape similarity** measures how closely a historical window resembles the template. **Directional accuracy** measures how often the later close moved far enough in the expected direction. **Detector precision and recall** describe agreement with independently labeled charts. These three measurements answer different questions.

For a signal confirmed on day D, the engine compares the USD close on D with the close on D + 7, 14 or 30 calendar days. A bullish call needs a gain strictly above the minimum move. A bearish call needs a loss whose magnitude exceeds that threshold. An unchanged price fails a zero threshold. A missing target close or one outside the test period leaves the outcome unresolved.

```text
Evaluated signals = correct + incorrect
Directional accuracy = 100 × correct / evaluated
```

For example, 18 correct calls, 6 incorrect calls and 3 unresolved events produce **75% over 24 evaluated signals**. With no evaluated signals the percentage is unavailable. The underlying SOL return keeps its original sign even on a bearish call.

For [all 18 historical results](docs/historical-outcomes.md), compare the hit rate with the baseline on all eligible days for the same method and horizon.

The chart in Compare tracks cumulative accuracy by **evaluation date**. Signals enter the line only when the target close is known. Changing the display range restarts the count for that range. A method with no signals during part of the range has no new outcome to add.

> **Scope.** Xemem measures historical direction. It does not execute orders, estimate trading profit or assign a probability to the next move. Overlapping windows, small samples, parameter selection and changes in market conditions all affect interpretation. Fees, slippage and position sizing are outside this calculation.

## What runs in the workspace

| Tool | Behavior |
| --- | --- |
| Backtest | Up to 1,461 daily observations per request. Choose direction, dates, similarity for shape searches, horizon and minimum move. Save strategies and inspect individual outcomes. |
| Compare | Run 2–9 methods on compatible data and settings. See per-method counts, cumulative accuracy and dates shared by the selected methods. |
| On-chain | Split eligible signals by activity in a specific Orca SOL/USDC pool. Inspect the baseline, volume ratio, coverage and outcomes. |
| AI Live | Follow a provisional Coinbase daily candle. The active tab requests updates roughly every five seconds. A five-second refresh still represents a **one-day candle**. |
| Heatmap | Overlay estimated liquidation concentrations from five-minute SOL/USDT perpetual candles and changes in open interest. Bright bands indicate model intensity. They are estimates, separate from spot prices and actual liquidation records. |
| Market depth | View CoinGecko exchange estimates for moving a SOL/USD order book by 2% in either direction. |
| CSV and simulation | Rehearse the workflow with local data. Imported data stays in the browser. The chart labels the source so simulated results remain distinguishable. |

### Pattern library

The nine automated families cover 18 directional configurations. **Beta** and **Experimental** are product maturity labels. Each dataset and horizon has its own results.

| Workspace status | Family | Bullish / bearish interpretation |
| --- | --- | --- |
| Beta | Support / resistance | Support bounce / resistance rejection |
| Beta | Head & shoulders | Inverse / regular head and shoulders |
| Beta | Pin bar | Lower-wick / upper-wick rejection |
| Beta | Breakout retest | Retest above resistance / below support |
| Experimental | Double bottom / top | Double bottom / double top |
| Experimental | Breakout / breakdown | Resistance breakout / support breakdown |
| Experimental | Triangle | Upside / downside confirmation |
| Experimental | Triple bottom / top | Triple bottom / triple top |
| Experimental | Engulfing | Bullish / bearish body engulfing |

**Draw my own** adds a custom similarity search. Elliott Wave is a visual reference. The web app uses engine **3.1.5** by default. Check the recorded engine version when comparing API runs or research branches.

### What Solana adds

CoinGecko supplies two separate datasets. The [SOL/USD OHLC endpoint](https://docs.coingecko.com/reference/coins-id-ohlc-range) supplies prices for historical tests. The [pool OHLCV endpoint](https://docs.coingecko.com/reference/pool-ohlcv-contract-address) supplies activity from [Orca SOL/USDC on Solana](https://www.geckoterminal.com/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE).

For a confirmation on D, Xemem uses the completed volume on **D−1** and divides it by the median of **D−31 through D−2**. A ratio above 1 places the event in the high-activity group. All 31 prior observations must exist and the median must be positive. The report separates missing coverage, unresolved outcomes and in-sample observations.

In the [recorded nine-family check](docs/solana-onchain-check.md), 70 of 508 events had both a usable outcome and sufficient pool history. Another 436 lacked coverage and two were unresolved. This is why the interface shows group sizes. One pool represents only part of trading on Solana.

### How AI Live selects candidates

1. Read the latest 38 daily candles and build a historical catalog from up to four years of earlier observations. All evaluated target closes must precede the first day of the query window.
2. Check seven methods covering both sides of support and resistance, breakout and breakdown, bullish retest, and both pin bars.
3. **Live mode** orders developing candidates by how much their resemblance exceeds the reference score for that method. It falls back to raw similarity when the comparison is unavailable. A candidate can appear before the rule confirms. Historical accuracy requires at least ten eligible matches scoring 85/100 or higher. Samples of 10–29 carry a small-sample label.
4. **Historical date mode** requires a detected rule and at least ten eligible matches. It orders methods by directional accuracy, evaluated count, similarity and method ID. Fewer than three cards can qualify.
5. The server fixes the ranking, counts and event IDs. Gemini can select relevant evidence from the supplied facts. If the model is unavailable, the rules still provide evidence. Snapshot results expire after ten minutes. Reload the cards to get a new snapshot.

See the [ranking implementation](apps/api/app/aggregator_engine.py) and [API examples](docs/api.md).

## Run locally

Use **Python 3.12**, **uv**, Git and PostgreSQL 17. The Docker option below runs only the database. The Windows helper can install a private local cluster instead. Use one option at a time because both use port 55432. The web assets are already included.

```bash
git clone https://github.com/enzerra/Analityc-Trading-Project---Suroso.git
cd Analityc-Trading-Project---Suroso
```

### Option A · Windows PowerShell

```powershell
.\backsketch.ps1 setup
.\backsketch.ps1 status
```

On a fresh checkout, setup generates a database password if no root `.env` exists, installs dependencies, runs migrations and starts the app. Use `.\backsketch.ps1 stop` and `.\backsketch.ps1 start` after changing environment variables. The original script and database names remain compatible with existing installations.

### Option B · Docker Compose and a local API

Copy `.env.example` to `.env` in the repository root. Set a random `POSTGRES_PASSWORD` and leave `DATABASE_URL` empty for Compose. Keep this file private.

```bash
docker compose up -d --wait db
cd apps/api
uv sync --locked --python 3.12
uv run --locked alembic upgrade head
uv run --locked uvicorn app.main:app --host 127.0.0.1 --port 8100 --no-access-log
```

Open [the landing page](http://127.0.0.1:8100/), [Workspace](http://127.0.0.1:8100/workspace/) or [interactive API docs](http://127.0.0.1:8100/docs). Use the same hostname throughout the session. A direct Workspace link returns to the requested view after login.

### Local access without an external account

From `apps/api`, run the following command in a private terminal. Choose your own six-character code containing letters and digits. Put the **printed hash** in the root `.env` as `JUDGE_CODE_HASH` and restart the API. The cleartext code belongs only to the person signing in.

```bash
uv run --locked python -c "import re,getpass; from app.access import hash_code; code=getpass.getpass('Local judge code ').strip().upper(); assert re.fullmatch('[A-Z0-9]{6}',code); print(hash_code(code))"
```

Go to [local simulated data](http://127.0.0.1:8100/workspace/?demo=1), choose **Use judge code** and run a test. No market API subscription is needed for this path.

| Root environment variable | Purpose |
| --- | --- |
| `POSTGRES_PASSWORD` or `DATABASE_URL` | Local cluster password or an external PostgreSQL connection URL. |
| `COINGECKO_API_KEY` | Server access to SOL price history, exchange tickers and on-chain data. The key must have access to the requested Pro endpoints. |
| `PRIVY_APP_ID` | Public application ID for email login. Enable email and register the site origin in the Privy dashboard. The server checks tokens against Privy’s public keys. |
| `JUDGE_CODE_HASH` | Optional salted scrypt hash for judge access. Every judge login starts a separate session. |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Optional evidence selection. Keep the key on the server. |
| `MATCHING_ENGINE_VERSION`, `ALGORITHM` | Optional experiment overrides. The web default is 3.1.5 with DTW. |
| `ALLOWED_ORIGINS` | Explicit additional frontend origins. Use same-origin hosting for the normal setup. |

## Architecture and verification

```mermaid
flowchart LR
    Browser["Workspace"] --> API["FastAPI"]
    API --> PG[("PostgreSQL")]
    API --> Prices["CoinGecko prices and tickers"]
    API --> Pool["CoinGecko Onchain · Orca pool"]
    API --> Live["Coinbase candles and trades"]
    API --> Futures["Futures candles and open interest"]
    API --> AI["Optional Gemini evidence selection"]
    Browser --> Login["Privy or signed wallet message"]
    Login --> API
```

The server verifies login and sets a revocable HttpOnly session cookie for up to 24 hours. It scopes private strategies and runs to the signed-in identity. PostgreSQL also holds shared market caches and short-lived production snapshots. Vercel serves static assets and FastAPI handles protected Workspace HTML and APIs. The [deployment guide](deploy/README.md) covers Neon migrations, smoke tests and rollback.

Run the following from `apps/api` with a dedicated local database. The default suite excludes paid provider calls and performance benchmarks.

```bash
uv run --locked python -m pytest -q
uv run --locked ruff check app tests alembic
cd ../web
npm ci
npm run build
node test.cjs
node tests/contract.cjs
node tests/levels.cjs
```

See [browser testing](apps/web/README.md) for Playwright, wallet fixtures and mobile checks. The [validation guide](docs/validation.md) explains which tests use live data.

| Explore further | Start here |
| --- | --- |
| Product behavior and constraints | [Product brief](docs/PRD.md) · [Handoff](docs/HANDOFF.md) |
| HTTP contract and data ownership | [API guide](docs/api.md) · [OpenAPI](docs/openapi.json) |
| Pattern rules and scoring | [Engine 3.1](docs/engine-v3.1.md) · [Matching service](docs/services/03-matching.md) |
| Independent chart labels | [18-pattern dataset](research/labels18/README.md) · [3.1.5 holdout](research/labels18/holdout315/README.md) |
| Research and original records | [Archive index](research/README.md) · [Translation checks](research/README.md#provenance-of-this-english-edition) |
| Research separate from production | [Recognition audit](research/recognition316/README.md) · [Five-pattern study](research/stage1/README.md) · [Three-pattern experiments](research/focus3/README.md) |
