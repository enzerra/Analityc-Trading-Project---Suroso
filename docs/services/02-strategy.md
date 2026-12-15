# Strategies and versions

List strategies with `GET /api/v1/strategies`. Create a named custom strategy with `POST /api/v1/strategies` and a UUID `Idempotency-Key`. Keep the ID from the response. Built-in strategies use the supplied definitions.

Use `PUT /api/v1/strategies/{id}/patterns/{direction}` for one custom direction. Send `expected_version`, the source dates, duration, points and prediction. A bullish template predicts `up`. A bearish template predicts `down`. See the [complete example](../draw-pattern.md).

Times start at zero and increase strictly through the duration. A flat line has no distinct shape. The server validates ownership and version before saving. On a version conflict, reload and reconcile the edit. Existing runs retain the template used at creation.

[Implementation](../../apps/api/app/strategy.py) · [Matching](03-matching.md)
