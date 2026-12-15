# Release checklist

Use a fresh copy for each release. A checked item should point to evidence for that revision.

- [ ] Install locked dependencies and migrate a dedicated database.
- [ ] Run the [API and browser suites](../docs/validation.md). Confirm private runs remain isolated across sessions.
- [ ] Confirm the landing page, deep links, mobile layout, login and logout. Reproduce Phantom approval in a real extension before closing the known issue.
- [ ] Save a sketch and reconcile a backtest with its event table. Include a missing target and a zero-result case.
- [ ] Compare two methods on shared dates. Check the evaluation-date cutoff and denominators.
- [ ] Reconcile pool coverage, AI Live cards and opened snapshots. Simulate a disconnected feed and unavailable model.
- [ ] Inspect staged files for credentials. Check documentation links, OpenAPI and research fingerprints.
- [ ] Follow the [deployment guide](../deploy/README.md), verify the candidate URL and retain a rollback URL.

## Historical implementation milestones

The following table preserves the task IDs used by the API tests. The [original checklist](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/tasks/todo.md) records the prerequisites, acceptance evidence and status at the time of the backend handoff. Use the current release checklist above for today's sign-off.

| Gate | Tasks | Scope and evidence |
| --- | --- | --- |
| G01 | T01–03 | API boot, request and error contract, isolated sessions |
| G02 | T04–06 | UTC close mapping, bounded provider calls, validated cache segments |
| G03 | T07–09 | Asset identity, daily chart and end-to-end price checks |
| G04 | T10–12 | Private strategies, versioned direction updates, active version selection |
| G05 | T13–15 | Normalized vectors, MAE scanning and causal first-signal selection |
| G06 | T16–18 | One-event evaluation, weighted counts and an offline sketch test |
| G07 | T19–21 | Atomic run ownership, frozen inputs and one-direction HTTP execution |
| G08 | T22–24 | Summary, paginated directional matches and per-event evidence |
| G09 | T25–27 | Bounded DTW, two-direction runs, deterministic and causal results |
| G10 | T28–30 | Double formations, head and shoulders and immutable built-in definitions |
| G11 | T31–33 | Access boundaries, upstream failure recovery, concurrency and timeout handling |
| G12 | T34–36 | Snapshot replay, separate labeled examples and cost benchmarks |
| G13 | T37–39 | API client compatibility, installation and live demo acceptance. These were pending at the original handoff. |

Later work compared versions [1.0 and 2.0](../docs/engine-v2.md) in T40 and recorded a separate [visual review](../docs/blind-review.md) in T41.
