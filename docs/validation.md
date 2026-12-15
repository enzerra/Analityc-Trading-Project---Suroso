# Verification and historical benchmarks

Use Python 3.12, locked dependencies and a dedicated PostgreSQL database. Apply migrations first. From `apps/api` run `uv run --locked python -m pytest -q` and `uv run --locked ruff check app tests alembic`. The default selection omits separately marked live and performance tests. Check the skip summary for missing local datasets or browser prerequisites.

For a configured provider account run `uv run --locked python -m pytest -q -s -m live`. These checks can use quota and require local archives. Run `uv run --locked python -m pytest -q -s -m performance` separately. Report the hardware, provider, dates and engine version with timings. Follow the [browser guide](../apps/web/README.md#testing) for real layout and authentication fixtures.

The following baseline tables come from engine 1.0.0 and schema 004 on 13 December 2026. Read counts in TP/FP/FN/TN order. Later evidence is recorded in the [V2 comparison](engine-v2.md), [visual confirmation](../research/labels18/holdout315/README.md) and [on-chain validation](solana-onchain-check.md).

## T35 baseline by labeled sample

| Period and rule | MAE · counts · P / R | DTW · counts · P / R |
|---|---|---|
| 2022–24 Double Bottom | 0/0/3/3 · — / 0 | 1/0/2/3 · 100 / 33.3 |
| 2022–24 Double Top | 1/0/2/4 · 100 / 33.3 | 3/0/0/4 · 100 / 100 |
| 2022–24 Inverse H&S | 0/0/1/4 · — / 0 | 0/0/1/4 · — / 0 |
| 2022–24 H&S | 0/0/1/4 · — / 0 | 0/0/1/4 · — / 0 |
| 2025 Double Bottom | 0/0/1/4 · — / 0 | 0/0/1/4 · — / 0 |
| 2025 Double Top | 0/0/1/4 · — / 0 | 0/0/1/4 · — / 0 |
| 2025 Inverse H&S | 0/0/1/3 · — / 0 | 0/0/1/3 · — / 0 |
| 2025 H&S | 0/0/1/2 · — / 0 | 1/0/0/2 · 100 / 100 |

## T36 historical request timings

| Engine | Completed runs | Timeout | p50 | p95 | Maximum | Valid windows / gaps skipped | Passed score / structure / deduplication |
|---|---|---|---|---|---|---|---|
| MAE | 20/20 | 0 | 83 ms | 156 ms | 196 ms | 14,440 / 90 | 57 / 4 / 4 |
| DTW | 20/20 | 0 | 224 ms | 277 ms | 281 ms | 14,440 / 90 | 1,848 / 39 / 19 |

## Related files

[engine-v2.md](engine-v2.md) · [Project guide](../README.md) · [api.md](api.md) · [todo.md](../tasks/todo.md) · [labels.json](../apps/api/tests/labels.json) · [openapi.json](openapi.json) · [examples.json](examples.json)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/docs/validation.md)
