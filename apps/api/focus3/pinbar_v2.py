"""Second one-day hypothesis. Its calibration panels are closed to v2 evaluation."""

from datetime import datetime

from app.engine.presets import dimensions
from app.market import Bar

from . import pinbar

NAME = "pin-wick-v2"
VERSIONS = (pinbar.CONTROL, pinbar.NAME, NAME)


def classify(bar: Bar, *, asof: datetime) -> dict[str, str | None]:
    old, first = pinbar.classify(bar, asof=asof)
    latest = first
    if first is None:
        body, upper, lower, span = dimensions(bar)
        long, short = max(upper, lower), min(upper, lower)
        # Slightly shorter tails need a visible body. A thinner body needs an
        # unmistakably longer wick. Doji and negligible bodies remain excluded.
        visible = 25 * body >= span
        slender = 100 * body >= 3 * span and 5 * long >= 4 * span
        if (
            body > 0
            and (visible or slender)
            and 3 * body <= span
            and 8 * long >= 5 * span
            and 5 * short <= span
        ):
            latest = pinbar.RULES[0 if lower > upper else 1]
    return {pinbar.CONTROL: old, pinbar.NAME: first, NAME: latest}
