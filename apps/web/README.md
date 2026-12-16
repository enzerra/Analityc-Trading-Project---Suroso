# Xemem web

Follow the [local setup](../../README.md#run-locally). FastAPI serves the [landing page](http://127.0.0.1:8100/) and the protected [workspace](http://127.0.0.1:8100/workspace/) from the same origin. Keep the hostname consistent so the browser sends the session cookie.

## Where to make changes

| Area | Files | What to check |
| --- | --- | --- |
| Home and access dialog | `dist/index.html`, `dist/assets/access.js` and `access.css` | Open a protected deep link while signed out. Verify login returns to that view, then sign out and try again. |
| Provider adapters | `auth/` and `build.mjs` | Run `npm ci` and `npm run build` in this directory. Commit the generated email and wallet bundles with the source. |
| Chart and drawings | `dist/workspace/chart.js`, `drawings.js` and `studio.js` | Change the test dates, pan, zoom, sketch and switch modes. Check that returning to Backtest preserves the drawing. |
| Strategies and results | `api.js`, `lab.js` and `compare.js` in `dist/workspace/` | Reconcile the result counts with the selected events. Check empty samples and shared dates. |
| Market overlays | `heatmap.js` and `liquidations.js` | Check availability, units and timestamps. Futures estimates use a different instrument and time interval from the spot chart. |
| AI and on-chain views | `live.js` and `onchain.js` | Open the exact snapshot, review pool coverage and test unavailable data. |

Edit ordinary HTML, CSS and JavaScript directly under `dist/`. The build only bundles the login SDKs. Keep secrets out of all web files.

## Sign-in paths

Email uses Privy. Judge access accepts a six-character code through six input cells. Phantom and MetaMask sign a one-time message. A successful connection alone does not grant a session. The API verifies the proof before setting its cookie.

The wallet fixtures use disposable signing keys. A reported Phantom extension error `-32000` after approval remains open. Use a different login method for a live demo if necessary.

## Working with the chart

On a laptop, scroll the settings panel to reach advanced controls. **Run backtest** stays at the bottom. On a phone, review the setup below the chart and tap **Edit setup** for the same controls and strategy library. Closing the sheet keeps your edits. **Run backtest** opens Results. **Back to chart** returns to the plot.

**Minimum pattern match** measures shape similarity on a 0–100 scale. Type a whole number or drag the slider. Candle rules use their own conditions. **Check price after** sets the time between confirmation and the outcome. Directional accuracy is the percentage of evaluated occurrences that moved as expected. The summary shows both counts and excludes unresolved observations.

Editing the setup clears the previous markers. Open **Results → Review last run** to inspect the previous inputs and outcomes while keeping your edits. A failed request leaves that report available. Run the new setup to replace the active results.

### Comparing a pattern with SOL

New server backtests of the 18 built-in directions on engine 3.1.5 show a SOL baseline in Results. **Both** retains the combined accuracy and compares bullish and bearish events separately. The difference is measured in percentage points. **Performance by year → How to read this** explains the denominator for each direction.

Select a year to see matches confirmed that year in UTC. The chart, table, Replay and CSV export follow the selected matches. Direction and outcome filters further narrow the list. Choose **Show all years** to reset the filters. The headline numbers always describe the full test period. A December confirmation with a January outcome belongs to December's year.

**Very small sample** means 1–9 evaluated matches. **Small sample** means 10–29. **N/A** indicates a missing denominator. A partial year has fewer closed candles than calendar days in that year. Overlapping windows can share price moves. The comparison describes past observations and does not measure trading profit.

Previous reports without these fields, local CSV and simulated runs, sketches and AI Live snapshots keep their original summaries.

Backtest uses closed daily SOL/USD observations. The date and period controls change the range. A result row highlights the source candles. Compare draws cumulative directional accuracy at evaluation time. Shared dates restrict the comparison to common observations. Local CSV and simulated sessions have their own source labels.

On preset ranges, Backtest polls `GET /api/v1/aggregator/chart` roughly every five seconds while visible. The chart appends provisional CoinGecko prices at the right edge for display only. The price tooltip shows the actual source and update time in UTC. Daily change uses the previous close from that source. **Delayed** keeps the last same-day quote on screen during outages. Custom dates, CSV imports and simulations stay historical.

At midnight UTC the preview rolls forward. The test window stays fixed until you choose **Manage data → Reload data** to load the latest available CoinGecko history. This clears the tab's test history. Selecting an occurrence or panning into the past keeps the chart focused on that interval.

AI Live uses the same feed. Coinbase is the backup when CoinGecko is unavailable. A candidate can move or disappear as prices change. Replays request the provider from the selected snapshot. The on-chain split uses prior-day volume from a single Orca SOL/USDC pool. Missing observations stay missing.

### Scrolling market prices

Open the sliders icon near **Manage data** and choose **Market ticker**. **Scrolling** moves the strip automatically. **Static** lets you scroll it manually while prices refresh. **Hidden** stops requests for the strip and keeps the SOL/USD chart running. Both modes share the preference in this browser. The same menu opens the Xemem guide.

Backtest and AI Live share one ticker in `dist/workspace/ticker.js`. It fetches a cached CoinGecko batch from `GET /api/v1/aggregator/ticker` every 30 seconds while visible. Each item shows the USD price and rolling 24-hour change. During outages, it uses the public [Coinbase Exchange ticker batch](https://docs.cdp.coinbase.com/exchange/websocket-feed/channels#ticker-batch-channel) and computes `100 × (price / open_24h − 1)`. It closes that socket when CoinGecko recovers. The separate SOL quote uses the previous UTC daily close. Ticker quotes never enter tests or candidate rankings.

Hover over the ticker or focus it with Tab to pause scrolling while prices keep updating. With reduced motion enabled, scroll horizontally by hand. The ticker reconnects after interruptions and hides stale data. If the browser blocks `wss://ws-feed.exchange.coinbase.com`, the SOL chart still works. Coin logos in `dist/assets/coins` come from [Cryptocurrency Icons 0.18.1](https://github.com/spothq/cryptocurrency-icons) (CC0).

## Workspace appearance

Light is the default. Use the moon or sun next to Display settings on desktop. At widths up to 850 px, open Display settings and select Light or Dark. The preference is local to each account and browser. If storage is blocked, the active tab can still change themes.

Dark uses a pure black chart with a fine dotted grid in Backtest and AI Live. Graphite separates the controls from the chart. Lavender marks keyboard focus, and the Foam backtest button has a Coral arrow. Both themes keep bullish candles green and bearish candles red. Switching themes only repaints the current view. It preserves saved drawing colors, test results and the live snapshot. Inter Tight is served locally under its [SIL Open Font License](dist/assets/InterTight-OFL.txt).

## Testing

From the repository root, use a locally installed Chrome or set `BROWSER_CHANNEL` to `msedge` for Edge.

```powershell
npm install --prefix .local/web-tests --no-save playwright
$env:NODE_PATH = (Resolve-Path .local/web-tests/node_modules).Path
$env:BROWSER_CHANNEL = "chrome"
Set-Location apps/web
npm ci
npm run build
node test.cjs
node tests/contract.cjs
node tests/levels.cjs
node tests/browser.cjs
```

With a test server running on port 8100 and a local test login configured, run `node tests/access.cjs`. For HTTP and database integration, start a new terminal in the repository root and configure the same Playwright path and browser channel.

```powershell
Set-Location apps/api
$env:BACKSKETCH_BROWSER = "1"
.\.venv\Scripts\python.exe -m pytest tests/test_web.py -q -s
```

Check desktop and narrow touch layouts. Open the strategy drawer, compare three methods and return to Results. The page should stay within the viewport. See the [release guide](../../deploy/README.md) before publishing.
