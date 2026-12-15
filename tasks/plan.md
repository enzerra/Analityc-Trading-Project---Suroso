# Implementation plan

The [product brief](../docs/PRD.md) defines acceptance. The [handoff](../docs/HANDOFF.md) maps delivered behavior to code.

1. Establish UTC daily data, a versioned strategy contract and repeatable PostgreSQL migrations.
2. Implement shape matching, rule confirmation, deduplication and evaluation. Keep raw returns separate from directional counts.
3. Bind each run to a dataset and strategy snapshot. Expose event details, comparison and reproducible examples through the [API](../docs/api.md).
4. Combine chart, sketching, settings and results in one responsive workspace. Protect user-owned data and test the login boundary.
5. Add Coinbase live candidates, optional Gemini evidence, Solana pool activity and the futures overlay. Exercise expiry and missing-data paths.
6. Validate independently, record sample sizes and keep experimental detectors separate from production. Follow the [checklist](todo.md) for every release.

## Architecture decisions

Keep the six responsibilities in one FastAPI application. A single deployment simplifies session ownership, database transactions and reproducible runs. The client uses the same origin for static assets and API requests. Serverless snapshots and shared market caches live in PostgreSQL.

Consider splitting a service only after measuring a specific bottleneck, isolated failure mode or separate scaling need. Keep versioned input and output contracts at that boundary. For the existing implementation, market gaps, provider limits, expired snapshots and sparse samples require explicit UI states.

The [original planning record](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/tasks/plan.md) contains the historical milestones and initial assumptions.
