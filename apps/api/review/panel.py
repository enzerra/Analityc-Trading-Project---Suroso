"""Sampling and scoring independent of both pattern engines."""

from dataclasses import dataclass
from datetime import UTC, date, datetime
from hashlib import sha256

from app.market import Bar, MarketSeries, coverage
from app.schemas import DAY

WIDTH = 17
RULES = {
    "DB": "double_bottom",
    "DT": "double_top",
    "HS": "head_shoulders",
    "IH": "inverse_head_shoulders",
}
CHOICES = ("NONE", *RULES, "DB+IH", "DT+HS", "?")


def freeze(bars: list[Bar]) -> MarketSeries:
    dates = [bar.date for bar in bars]
    if not dates or dates != sorted(set(dates)):
        raise ValueError("Expected distinct chronological bars")
    cov = coverage(dates[0], dates[-1], dates)
    series = MarketSeries(
        coverage=cov,
        bars=bars,
        fetched_at=datetime.now(UTC),
        warnings=["DATA_GAPS"] if cov.gaps else [],
        dataset_hash="",
    )
    series.dataset_hash = series.checksum()
    return series


def verify(series: MarketSeries, expected: str):
    if series.checksum() != expected or series.dataset_hash != expected:
        raise ValueError("Dataset hash mismatch. Stop and review the provider revision.")


def windows(bars: list[Bar]) -> dict[date, tuple[float, ...]]:
    """Include every complete window once. Never screen on predictions or returns."""
    panel = {}
    for i in range(WIDTH, len(bars) + 1):
        group = bars[i - WIDTH : i]
        if group[-1].date - group[0].date != (WIDTH - 1) * DAY:
            continue
        closes = [bar.close for bar in group]
        low = min(closes)
        spread = max(closes) - low
        panel[group[-1].date] = tuple((v - low) / spread if spread else 0.5 for v in closes)
    return panel


def blind(panel: dict, checksum: str, reviewer: str) -> dict[str, date]:
    """Return an operator-only lookup. The workbook contains only its shuffled keys."""
    codes = {}
    for day in panel:
        seed = f"t41/{checksum}/{reviewer}/{day.isoformat()}"
        code = "S" + sha256(seed.encode()).hexdigest()[:11].upper()
        if code in codes:
            raise ValueError("Case ID collision")
        codes[code] = day
    return dict(sorted(codes.items()))


def consensus(left: dict, right: dict) -> dict:
    if not left or left.keys() != right.keys():
        raise ValueError("Review panels differ")
    if not set(left.values()).union(right.values()).issubset(CHOICES):
        raise ValueError("Unknown review code")
    return {k: v if v == right[k] else "?" for k, v in left.items()}


@dataclass
class Score:
    tp: int = 0
    fp: int = 0
    fn: int = 0
    tn: int = 0
    excluded: int = 0

    @property
    def f1(self) -> float | None:
        denominator = 2 * self.tp + self.fp + self.fn
        return 2 * self.tp / denominator if denominator else None


def evaluate(labels: dict, hits: dict[str, set], *, only: str | None = None) -> Score:
    """Compare exact (rule, date) events. Unknown outcomes are outside the denominator."""
    if set(hits) - set(RULES.values()) or (only and only not in RULES):
        raise ValueError("Unknown rule")
    if not set(labels.values()).issubset(CHOICES):
        raise ValueError("Unknown review code")
    scored = {day for day, answer in labels.items() if answer != "?"}
    result = Score()
    for code, rule in RULES.items():
        if only and code != only:
            continue
        actual = {day for day in scored if code in labels[day].split("+")}
        predicted = hits.get(rule, set())
        result.tp += len(actual & predicted)
        result.fp += len((predicted & scored) - actual)
        result.fn += len(actual - predicted)
        result.tn += len(scored - actual - predicted)
        result.excluded += len(predicted - scored)
    return result
