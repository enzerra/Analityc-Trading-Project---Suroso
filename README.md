# Xemem

**Draw a pattern on a Solana chart. Find when it happened before. See what followed.**

[Open Xemem](https://xemem.vercel.app/) · [Three-minute demo](#try-it-in-three-minutes) · [CoinGecko API](#how-coingecko-api-is-used) · [Solana](#how-solana-is-used) · [Run locally](#run-locally) · [API guide](docs/api.md)

**Long Tail 2026 · Trading & Financial Markets**

A trader spots SOL rejecting a resistance level. How often did SOL close lower a week after similar setups? Did the answer change when the previous day's trading volume on Solana was high?

Xemem lets traders test that idea against historical prices, compare methods and inspect each decision on the chart. Start with a built-in rule, draw your own pattern or open a candidate from AI Live.

![A bearish SOL/USD signal on December 2, 2026, linked to its seven-day evaluation on December 9. The results table shows 93 correct calls across 203 events.](docs/images/backtest.png)

*The selected resistance rejection was correct. SOL closed at $70.48 on December 2 and $62.38 seven days later. Across both directions, the strategy was correct on **93 of 203** events (45.8%). Price data by [CoinGecko](https://www.coingecko.com/).*

### What we built from December 1, 2026

For the [Long Tail hackathon](https://superteam.fun/earn/listing/long-tail-trading-and-financial-markets-with-coingecko-data/), we built the [SOL/USD backtesting API](https://github.com/enzerra/Xemem/commit/cde9b9b), added custom sketches and a chart for comparing strategies, then [integrated Solana pool history and AI Live](https://github.com/enzerra/Xemem/commit/a51fc3c). The on-chain backtest lets traders inspect the pool activity available **before** each signal and compare outcomes across volume groups.

The [Long Tail submission snapshot](https://github.com/enzerra/Xemem/tree/d43fe0bd8795e1911b9b5663de6b1ace857a5291) preserves the original code and setup instructions. We added the live price preview in Backtest after submission.

## Try it in three minutes

| Time | Action | What to look for |
| --- | --- | --- |
| 0:00 | Click **Open workspace**. Choose Privy email, Phantom, MetaMask or **Use judge code**. | Enter the six-character code supplied privately if you are judging the demo. A wallet signs a login message. No payment or transaction is required. |
| 0:20 | Select **Support / resistance**, **Both**, **4Y** and **7 days**. Run the backtest. | The chart and test period change together. Check the data source and last closed UTC day. |
| 0:50 | Open **Results** and select an occurrence. | Locate the confirmation candle, then compare its close with the close seven calendar days later. Try an incorrect call too. |
| 1:15 | Open **On-chain** and select a covered event. | Compare prior-day SOL/USDC pool volume with its trailing median. Count the dates with missing volume. |
| 1:45 | In **Compare**, select Support / resistance, Pin bar and Breakout / breakdown. Click **Run comparison**. | Highlight a line, change the range or use **Shared dates**. Return to Results to restore the candles. |
| 2:20 | Switch to **AI Live**, inspect a candidate and open its backtest. | Compare the shape score, reference score, rule status and evaluated outcomes. The card and event list share one snapshot. |

On phones, tap **Edit setup** beneath the chart to choose a strategy. After changing any setting, open **Results → Review last run** to check the previous report while keeping your edits. The [workspace guide](apps/web/README.md#working-with-the-chart) explains the match score, evaluation window and ticker controls.

All four screenshots in this guide come from a running local Xemem workspace with real provider data. To reproduce the historical views, choose **Dates** and set December 15, 2022 through December 14, 2026 UTC, both directions, a seven-day horizon and a 0% minimum move. The **4Y** shortcut rolls forward. Live prices and pool metrics change over time.

> **Known login issue.** Some Phantom users see error `-32000` after approving a message. Use MetaMask, email or the judge code if that happens. Never send anyone a recovery phrase or a signed message.

Prefer to draw? Open [the sketch tool](https://xemem.vercel.app/workspace/?mode=draw), mark the turning points in chronological order, save a version and run it over historical data. The [drawing guide](docs/draw-pattern.md) explains how to avoid testing a sketch against its own source interval.

## How CoinGecko API is Used

FastAPI requests data from `https://pro-api.coingecko.com/api/v3` using a server-side `COINGECKO_API_KEY`. See the [environment template](.env.example). PostgreSQL caches market history and pool observations. Each historical run records a dataset hash so the app can detect changes in the price series.

| Request | What the trader sees | Code |
| --- | --- | --- |
| `GET /coins/solana/ohlc/range` | Closed daily SOL/USD candles for pattern detection, confirmation prices and 7-, 14- or 30-day outcomes. | [Market history](apps/api/app/market.py) |
| [CGSimplePrice](https://docs.coingecko.com/websocket/cgsimpleprice) and `GET /coins/solana/market_chart/range` | Current SOL/USD and intraday samples for the provisional UTC candle in Backtest and AI Live. | [Shared live prices](apps/api/app/live_prices.py) |
| [GET /simple/price](https://docs.coingecko.com/reference/simple-price) | USD prices and rolling 24-hour changes for 14 other coins, plus a backup SOL quote in the same request. | [Market ticker](apps/web/dist/workspace/ticker.js) |
| `GET /coins/solana/tickers?depth=true` | Estimated USD needed to move SOL/USD by 2% in either direction on each exchange. Current depth stays outside historical tests. | [Market depth](apps/api/app/depth.py) |
| `GET /onchain/networks/solana/pools/{pool}` | Orca pool liquidity, 24-hour volume and one-hour buy and sell counts in On-chain and AI Live. | [Pool snapshot](apps/api/app/onchain.py) |
| `GET /onchain/networks/solana/pools/{pool}/ohlcv/day` | Completed daily USD volume for grouping historical signals by prior activity. | [Historical volume](apps/api/app/onchain.py) |

**Reading the right edge of the chart.** On preset ranges (1Y through 4Y and All), Backtest and AI Live share CoinGecko SOL/USD prices. Hover over the price for the source and update time in UTC. The change uses the same provider's previous daily close. Today's provisional high and low come from observed prices and can miss moves between samples. Choose **Dates** to inspect closed history alone.

**What happens during an outage?** The backend tries a fresh CoinGecko REST quote if the stream fails. If CoinGecko cannot supply the chart, Coinbase provides an independent preview and AI Live history. Each ranking and replay uses one source. If both feeds fail, **Delayed** marks the last available Backtest quote. The ticker can switch providers independently.

The **Closed only** date range shows which CoinGecko candles the engine can use. Live prices never change a completed test, its sample size or its results.

Powered by [CoinGecko API](https://www.coingecko.com/en/api). On-chain data provided by [GeckoTerminal](https://www.geckoterminal.com/). The liquidation heatmap uses Binance SOL/USDT futures data. CSV imports and simulations carry their own source labels.

## How Solana is Used

[Open the on-chain demo](https://xemem.vercel.app/workspace/#onchain) and select a row to inspect the corresponding SOL/USD candle. Xemem reads the [Orca SOL/USDC pool on Solana](https://www.geckoterminal.com/solana/pools/Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE). The backend checks the pool address, Orca exchange ID and wrapped SOL and USDC token addresses before accepting pool data.

**Did higher pool volume change the result?** For a pattern confirmed on day D, Xemem compares the completed USD volume on D−1 with the median volume from D−31 through D−2. A ratio above 1 puts the observation in the above-median group. Missing days or a nonpositive median exclude it from this comparison. Today's liquidity and swaps cannot influence a historical classification.

![Xemem on-chain view with the Orca pool, 31 covered signals, 172 missing observations and seven-day results split by prior volume.](docs/images/onchain.png)

*Price data by [CoinGecko](https://www.coingecko.com/). On-chain data provided by [GeckoTerminal](https://www.geckoterminal.com/).*

In this run, **31 of 203** signals had the required pool history. The remaining 172 lacked coverage. Accuracy was **7/12 (58.33%)** above the median and **11/19 (57.89%)** at or below it. A difference of 0.44 percentage points in two small groups gives little evidence of an advantage. One pool covers only part of Solana trading activity.

The [nine-family validation](docs/solana-onchain-check.md) explains how to recompute the groups from raw pool candles and match them to backtest event IDs. AI Live attaches the same volume context after ranking the candidates. A Solana wallet can also sign a one-time login message. Xemem places no trades and moves no funds.

## How to read a result

**Shape similarity** measures how closely a historical window resembles the template. **Directional accuracy** measures how often the later close moved far enough in the expected direction. **Detector precision and recall** describe agreement with independently labeled charts. These three measurements answer different questions.

For a signal confirmed on day D, the engine compares the USD close on D with the close on D + 7, 14 or 30 calendar days. A bullish call needs a gain strictly above the minimum move. A bearish call needs a loss whose magnitude exceeds that threshold. An unchanged price fails a zero threshold. A missing target close or one outside the test period leaves the outcome unresolved.

```text
Evaluated signals = correct + incorrect
Directional accuracy = 100 × correct / evaluated
```

For example, 18 correct calls, 6 incorrect calls and 3 unresolved events produce **75% over 24 evaluated signals**. With no evaluated signals the percentage is unavailable. The underlying SOL return keeps its original sign even on a bearish call.

**Results → Performance by year** compares each direction with SOL over the same period. Select a year to filter the matches and chart markers by confirmation date. **Show all years** restores the full view. The black bar shows the pattern's correct calls as a share of evaluated matches. The gray bar shows how often SOL moved in that direction on all eligible days, including days with a pattern. Both use the same horizon and minimum move.

For example, in the [2022–2025 reference study](docs/historical-outcomes.md), SOL closed lower after 14 days in 45 of 85 Resistance Rejection matches (52.94%) and on 711 of 1,385 eligible days (51.34%). The difference before rounding was +1.61 percentage points. A positive gap alone cannot establish an advantage. Check the event counts, overlapping windows and year-to-year variation.

### Compare methods on the same period

![Xemem comparing Support and Resistance, Pin Bar and Breakout and Breakdown on daily SOL/USD. Each line shows cumulative directional accuracy.](docs/images/compare.png)

*Pin Bar finished at 53/100, Breakout / breakdown at 25/51, and Support / resistance at 93/203. Two Pin Bar outcomes were unresolved. Price data by [CoinGecko](https://www.coingecko.com/).*

Each method can trigger on different dates. Turn on **Shared dates** to compare their overlap. The chart tracks cumulative accuracy by **evaluation date**. Signals enter the line only when the target close is known. Changing the display range restarts the count for that range.

> **Scope.** Xemem measures historical direction. It does not execute orders, estimate trading profit or assign a probability to the next move. Overlapping windows, small samples, parameter selection and changes in market conditions all affect interpretation. Fees, slippage and position sizing are outside this calculation.

## What runs in the workspace

| Tool | Behavior |
| --- | --- |
| Backtest | Up to 1,461 daily observations per request. Choose direction, dates, similarity for shape searches, horizon and minimum move. Save strategies and inspect individual outcomes. |
| Compare | Run 2–9 methods on compatible data and settings. See per-method counts, cumulative accuracy and dates shared by the selected methods. |
| On-chain | Split eligible signals by activity in a specific Orca SOL/USDC pool. Inspect the baseline, volume ratio, coverage and outcomes. |
| AI Live | Follow a provisional daily candle. The tab checks about every five seconds. Users share a ten-second server cache, and a price can stay the same for multiple checks. |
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

## How AI Live selects candidates

![AI Live with a provisional Coinbase daily candle, three developing candidates, Gemini analysis controls and Orca liquidity and swap counts.](docs/images/ai-live.png)

*Coinbase SOL/USD at 21:59:17 UTC on December 15, 2026. Support Breakdown scored 6.72 points above its reference. Opening the card returned the same 2 correct outcomes in 9 evaluated matches. Xemem withholds the percentage below 10. On-chain data provided by [GeckoTerminal](https://www.geckoterminal.com/).*

1. Read the latest 38 daily candles and build a historical catalog from up to four years of earlier observations. All evaluated target closes must precede the first day of the query window.
2. Check seven methods covering both sides of support and resistance, breakout and breakdown, bullish retest, and both pin bars.
3. **Live mode** orders developing candidates by how much their resemblance exceeds the reference score for that method. It falls back to raw similarity when the comparison is unavailable. A candidate can appear before the rule confirms. Historical accuracy requires at least ten eligible matches scoring 85/100 or higher. Samples of 10–29 carry a small-sample label.
4. **Historical date mode** requires a detected rule and at least ten eligible matches. It orders methods by directional accuracy, evaluated count, similarity and method ID. Fewer than three cards can qualify.
5. The server fixes the ranking, counts and event IDs. Gemini can select relevant evidence from the supplied facts. If the model is unavailable, the rules still provide evidence. Snapshot results expire after ten minutes. Reload the cards to get a new snapshot.

See the [ranking implementation](apps/api/app/aggregator_engine.py) and [API examples](docs/api.md).

## Run locally

Use **Python 3.12**, **uv**, Git and PostgreSQL 17. The Docker option below runs only the database. The Windows helper can install a private local cluster instead. Use one option at a time because both use port 55432. The web assets are already included.

```bash
git clone https://github.com/enzerra/Xemem.git
cd Xemem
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

For real prices, set `COINGECKO_API_KEY` on the server, restart it and open [the local on-chain view](http://127.0.0.1:8100/workspace/#onchain). For a walkthrough without provider credentials, go to [local simulated data](http://127.0.0.1:8100/workspace/?demo=1), choose **Use judge code** and run a test.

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
    API --> Live["CoinGecko live prices and ticker"]
    API --> Backup["Coinbase fallback"]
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
