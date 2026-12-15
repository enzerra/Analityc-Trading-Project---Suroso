# Research archive

The product reports the direction of historical price movements. Many studies here ask a different question, whether a detector recognized a visible pattern at the time the candle closed. The visual labels contain no evidence about later returns.

| Question | Where to start |
| --- | --- |
| How often did SOL move in the indicated direction? | [Historical outcomes and baseline](../docs/historical-outcomes.md) |
| How do sketch retrieval and pivot selection affect matching? | [Pre-V3](pre-v3/README.md) and [V3 evidence](v3-evidence/README.md) |
| How were the visual examples labeled? | [Initial dataset](labels18/README.md), [expanded dataset](labels18/v2/README.md) and [3.1.5 confirmation](labels18/holdout315/README.md) |
| Did a new detector improve SOL recognition? | [3.1.6-rc audit](recognition316/README.md) and [180-chart ledger](recognition316/zones/CASES.md) |
| Which rules are still experimental? | [Five patterns](stage1/README.md) and [three-pattern follow-up](focus3/README.md) |
| How did supervised models perform? | [V4 data](v4/README.md) and [out-of-period results](v4/results/README.md) |

## Interpretation

Precision is TP / (TP + FP). Recall is TP / (TP + FN). F1 is 2TP / (2TP + FP + FN). A zero denominator leaves the corresponding result undefined. Keep disputed votes and unreviewed signals out of the scored sample and disclose how many were excluded.

A deliberately selected chart set can contain many more positives than a random date sample. Two independent AI sessions can share model biases. Disjoint end dates can still share candles. A rule selected on a disclosed failure needs an untouched evaluation set before it can support a claim of improvement.

## Provenance of this English edition

These guides summarize historical records in English. Original protocols and full notes are available at [revision ab908fe](https://github.com/enzerra/Analityc-Trading-Project---Suroso/tree/ab908fe0afd66e66f0749939587fc45685262b07/research). The original revision is authoritative for what was recorded before evaluation. Frozen ballots, measured CSVs, archived reports and legacy filenames retain their original contents and language.

The [translation manifest](translation-manifest.json) records both SHA-256 values for 19 protocol documents, the preset explanation strings and their dependent checksums. The current locks identify the English edition. They document the translation of existing studies. No new observations were collected for this edition.

From a checkout with Git history, run `python research/verify_translation.py` at the repository root. It checks both file versions with LF line endings. It also verifies that the dependent manifests and stage-one hash constant differ only by digest substitution, and that the preset detector syntax is unchanged outside the 14 display messages. The historical source revision must exist locally.
