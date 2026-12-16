# Xemem product brief

## User and decision

A chart analyst wants to test a claim such as “SOL usually closes higher after it rebounds from support.” Xemem turns that claim into a repeatable search. The analyst chooses a rule or draws a template, inspects historical occurrences and checks the prices that determined each result.

## Acceptance criteria

| Workflow | Observable result |
| --- | --- |
| Access | A public home page leads to one authenticated workspace. A saved deep link returns to its intended tool after sign-in. |
| Choose data | The chart identifies asset, quote, day boundary, range and source. Simulated data and incomplete candles have explicit labels. |
| Define a strategy | Choose one of nine automated families, select directions or save a versioned sketch. A visual-only method must not generate a measured result. |
| Backtest | Reuse the selected dataset and settings. Show evaluated, unresolved and correct counts. Open a specific event on the chart. |
| Compare | Show two to nine compatible methods with sample sizes and a shared-date option. Count a signal only once its evaluation date arrives. |
| Inspect Solana activity | Split covered observations by trailing pool activity. Show insufficient history separately. |
| AI Live | Update a provisional CoinGecko candle with Coinbase as a fallback. Present up to three candidates. Opening a card must reuse its snapshot. Model failure leaves rule evidence available. |
| Mobile | Keep the chart visible, expose drawing tools and let the user open or collapse secondary panels. |

## Responsibilities and limits

The backend separates [market data](services/01-market.md), [strategies](services/02-strategy.md), [matching](services/03-matching.md), [evaluation](services/04-evaluation.md), [runs](services/05-backtests.md) and [results](services/06-results.md). Browser tools handle visualization and local simulations. Server credentials stay outside the browser.

A release must preserve ownership, identify missing data and distinguish visual agreement from historical direction. Order execution, custody, leverage recommendations and expected portfolio returns are outside the product. See [verification](validation.md), [deployment](../deploy/README.md) and the [delivery checklist](../tasks/todo.md).
