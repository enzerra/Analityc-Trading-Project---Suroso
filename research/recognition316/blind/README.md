# Blind review · 60 daily SOL/USD charts

One AI reviewer saw the charts without the detector output, implementation or earlier labels. The reviewer knew historical aggregates. This panel has no human consensus. Use the later [two-reader level audit](../zones/README.md) for its separate support and resistance questions.

Charts 1–30 were sampled without replacement using Python 3.12 and `Random(316).sample` from 15 June through 24 September 2026. They yielded 21 positives, 499 negatives and 20 uncertain decisions. Charts 31–60 cover November 2026 in order with 13 positives, 513 negatives and 14 uncertain decisions. Retain the original answers and processed labels independently.

## Hashes recorded before scoring

| Artifact before scoring | SHA-256 |
|---|---|
| OHLC sample and date map | `362f964cd83d5cb50a297306c489e9f770e015cbc4a2a25a4b1b97fd56105f36` |
| Original answer `pilot.json` | `f606d8d75c8d97df7edc12e6fb616fbfd27610f4c965a3e91bfc0e0ece7b7116` |
| AI labels `ai.json` | `131822f2b15b7c6a707ea86b4fd9db792dfc6dff71fd289645fd83410932fcf2` |

## Reproduction

```powershell
uv run --frozen python -m scripts.blind316 prepare
uv run --frozen python -m scripts.blind316 pilot
uv run --frozen python -m pytest tests/test_blind316.py -q
```

```powershell
uv run --frozen python -m scripts.blind316 lock ../../.local/recognition316/blind/jawaban-A.json
uv run --frozen python -m scripts.blind316 lock ../../.local/recognition316/blind/jawaban-B.json
uv run --frozen python -m scripts.blind316 consensus
uv run --frozen python -m recognition316.human
```

## Related files

[PROTOCOL.md](../../labels18/PROTOCOL.md) · [pilot.json](pilot.json) · [ai.json](ai.json)

[Original record and full experimental notes](https://github.com/enzerra/Analityc-Trading-Project---Suroso/blob/ab908fe0afd66e66f0749939587fc45685262b07/research/recognition316/blind/README.md)
