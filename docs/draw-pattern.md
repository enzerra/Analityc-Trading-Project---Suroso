# Test a chart sketch

Open [Draw my own](https://xemem.vercel.app/workspace/?mode=draw). Choose a source period, select the zigzag tool and mark at least three turning points from left to right. Pick the expected direction after the last point. Save the template, select a historical interval and run the search.

Use a test interval separate from the source period. A close match to the original drawing can be a trivial result. Inspect any overlap, the number of evaluated occurrences and the actual closes behind both successes and failures.

## Save a version

Create a strategy with `POST /api/v1/strategies` and a UUID idempotency key. For a new bullish template, send this body to `PUT /api/v1/strategies/{id}/patterns/bullish`.

```json
{
  "duration_days": 6,
  "points": [{"t": 0, "p": 100}, {"t": 3, "p": 91}, {"t": 6, "p": 98}],
  "prediction": {"direction": "up"},
  "expected_version": 0,
  "source_start": "2025-01-01",
  "source_end": "2025-01-07"
}
```

The example shows a synthetic V shape. Use 3–128 positive-price points and a duration of at least two days. The first offset is zero, the last equals the duration and the source dates must span that duration. Use the current version for an edit. Read the [API walkthrough](api.md) to submit a run.

## Standalone audit demo

From the repository root, prepare the methods report before opening the older offline comparison tool.

```powershell
.\backsketch.ps1 demo-methods -Horizons 14,7,30
.\backsketch.ps1 demo-draw
```

Alternatively, from `apps/api` run `uv run --locked python -m scripts.draw_demo --audit ../../.local/methods-315/audit.json`. Keep the report's dates, source and horizon fixed when comparing results.
