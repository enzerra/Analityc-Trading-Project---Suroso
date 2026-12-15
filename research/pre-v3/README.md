# Before V3 · matching experiments

The 13 December 2026 experiments used revision `45df83b` outside the application. They examined three distinct tasks. Can the engine recognize a shape by its decision day, retrieve a known curve from a sketch and estimate subsequent direction? Each question requires different labels.

The next comparison tests directional change and perceptually important points for double formations while retaining the V2 head-and-shoulders comparator. This report describes that historical decision. See [follow-up evidence](../v3-evidence/README.md) for the next step and the protocol and metric files for reproducibility.

## Reproduction

```bash
export API="$PWD/apps/api"
cd research/pre-v3
(cd "$API" && uv sync --locked --python 3.12)
export PYTHONPATH="$API"
sha256sum -c protocol.sha256
sha256sum -c metrics.sha256
"$API/.venv/bin/python" -m pytest -q test_study.py test_audit.py
"$API/.venv/bin/ruff" check *.py
```

```bash
export BS_T41=/privat/2020-04-10_2021-12-31
export BS_T35=/privat/2022-01-01_2025-12-31
export BS_T40=/privat/2026-01-01_2026-11-30
export QETCH_CSV=/privat/Batch_2634095_batch_results.csv
OPENBLAS_NUM_THREADS=1 "$API/.venv/bin/python" study.py
"$API/.venv/bin/python" sol.py
sha256sum -c metrics.sha256
"$API/.venv/bin/python" -m pytest -q test_study.py test_audit.py
```

## Related files

[BackSketch-Riset-Model.pdf](BackSketch-Riset-Model.pdf) · [blind-review.md](../../docs/blind-review.md) · [todo.md](../../tasks/todo.md)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/pre-v3/README.md)
