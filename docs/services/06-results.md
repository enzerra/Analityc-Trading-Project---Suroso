# Results and comparisons

`GET /api/v1/backtests/{id}` returns the run and summary. Read its paginated `/matches` resource, then open `/matches/{match_id}` for a particular event. Use the full eligible result set when checking totals. A filtered page or a top-five view can hide rows.

To compare runs, repeat `run_id` in `GET /api/v1/comparisons`. Use the same price series, date range, horizon and minimum move. Review per-method coverage first. A comparison on shared dates answers a narrower question and can have very few observations.

The browser updates cumulative accuracy at evaluation time. A signal with an unknown future close cannot affect the line. Inspect the selected interval and denominator before interpreting a change. Use `/backtests/{id}/onchain` to inspect prior-day volume classifications.

[Results](../../apps/api/app/results.py) · [Comparisons](../../apps/api/app/comparisons.py) · [Worked example](../api.md)
