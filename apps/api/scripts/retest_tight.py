"""Run the original locked 18-pattern study and the separate Bullish Retest v2."""

from datetime import UTC, datetime

from focus3.shape_review import to_rows
from focus3.tight_review import forward, verify_lock
from recognition316.metrics import save

from . import retest_shape
from .retest_live import LOCAL, candles


def main():
    verify_lock()
    retest_shape.main()
    now = datetime.now(UTC)
    rows = to_rows(candles(LOCAL, now.date()))
    report = forward(rows, retest_shape.DEST / "review", int(now.timestamp()))
    save(retest_shape.DEST / "tight-prospective.csv", report)
    for r in report:
        print(
            r["version"],
            r["panel"],
            r["independent_result"],
            "| dinilai:",
            r["reviewed"],
            "| menunggu:",
            r["awaiting"],
            "| kosong:",
            r["gaps"],
        )


if __name__ == "__main__":
    main()
