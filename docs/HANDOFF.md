# Engineering handoff

Start with the [three-minute walkthrough](../README.md#try-it-in-three-minutes) and [local setup](../README.md#run-locally). Run the same dates and horizon twice before comparing code changes. Record the engine version, dataset hash, provider, direction and resolved sample count.

## Where the behavior lives

| Concern | Entry point |
| --- | --- |
| Routes, static files, application lifecycle | [FastAPI](../apps/api/app/main.py) |
| Sessions and proof verification | [Access](../apps/api/app/access.py) |
| Daily market data | [Market](../apps/api/app/market.py) |
| Matching and evaluation | [Engine](../apps/api/app/engine/) |
| Run lifecycle and comparison | [Runs](../apps/api/app/runs.py) · [Comparisons](../apps/api/app/comparisons.py) |
| Pool activity and futures overlays | [On-chain](../apps/api/app/onchain.py) · [Liquidations](../apps/api/app/liquidations.py) |
| Live candidates | [Routes](../apps/api/app/aggregator.py) · [Scoring](../apps/api/app/aggregator_engine.py) · [Explanations](../apps/api/app/aggregator_gemini.py) |
| Rendering and browser tests | [Web guide](../apps/web/README.md) |

## Reading previous experiments

Start with the [14-day outcomes](historical-outcomes.md), [on-chain check](solana-onchain-check.md) and [visual holdout](../research/labels18/holdout315/README.md). Each uses a different denominator. The product's Beta tags describe feature status. Internal experiments under [focus3](../research/focus3/README.md) do not replace the shipped detectors.

## Internal demos on Windows

From the repository root, run `.\backsketch.ps1 demo-methods` for the methods report on port 8101 or `.\backsketch.ps1 demo-aggregator` for the standalone Coinbase view on port 8103. Stop the live demo with `.\backsketch.ps1 stop-aggregator`. Keep these tools on localhost. The integrated application uses port 8100.

## Open work

- A real Phantom extension returned `-32000` after signing. The disposable-key tests cover adapter and server contracts. Keep this issue open until an actual extension completes login.
- Recheck pool coverage whenever the historical range changes. Provider revisions can change the available sample.
- Preserve original labels and frozen study inputs. Use new, independently reviewed dates to evaluate a revised rule.
- Before a release, run the [checks](validation.md) and follow the [release procedure](../deploy/README.md).
