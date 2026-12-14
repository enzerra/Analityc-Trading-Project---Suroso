"""Feature time is the close of a completed candle. Targets are stored separately."""

from datetime import UTC, datetime
from math import sqrt

import numpy as np

from dataset import HORIZONS
from dataset.sources import DAY


def iso(stamp):
    return datetime.fromtimestamp(stamp, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def block(close_at):
    year = close_at[:4]
    return "train" if year < "2024" else year


def segments(candles, step):
    start = 0
    for i in range(1, len(candles)):
        gap = candles[i].time - candles[i - 1].time
        if gap <= 0 or gap % step:
            raise ValueError("Invalid time order or granularity")
        if gap > step:
            yield candles[start:i]
            start = i
    if candles:
        yield candles[start:]


def smooth(series, n, alpha):
    """Seed with the first n samples, then only update with the current sample."""
    out = np.full(len(series), np.nan)
    out[n - 1] = series[:n].mean()
    for i in range(n, len(series)):
        out[i] = out[i - 1] + alpha * (series[i] - out[i - 1])
    return out


def indicators(chunk, step, volume_lag):
    if len(chunk) < 34:
        return
    close = np.array([c.close for c in chunk], dtype=float)
    volume = np.array([c.volume for c in chunk], dtype=float)
    delta = np.diff(close)
    gains = smooth(np.maximum(0, delta), 14, 1 / 14)
    losses = smooth(np.maximum(0, -delta), 14, 1 / 14)
    true_range = np.array(
        [
            max(c.high, chunk[i - 1].close) - min(c.low, chunk[i - 1].close)
            for i, c in enumerate(chunk[1:], 1)
        ]
    )
    atr = smooth(true_range, 14, 1 / 14)
    macd = smooth(close, 12, 2 / 13) - smooth(close, 26, 2 / 27)
    signal = smooth(macd[25:], 9, 2 / 10)
    log_moves = np.diff(np.log(close))
    for i in range(33, len(chunk)):
        at = iso(chunk[i].time + step)
        gain, loss = gains[i - 1], losses[i - 1]
        volatility = log_moves[i - 20 : i].std()
        move = np.log(close[i] / close[i - 20])
        band = sqrt(20) * volatility
        j = i - volume_lag
        previous = volume[j - 20 : j].mean()
        ratio = volume[j] / previous if previous > 0 and np.isfinite(volume[j]) else None
        yield (
            i,
            {
                "close_at": at,
                "block": block(at),
                "change_1_pct": 100 * delta[i - 1] / close[i - 1],
                "change_20_pct": 100 * (close[i] / close[i - 20] - 1),
                "rsi14": 100 * gain / (gain + loss) if gain + loss else 50.0,
                "atr14_pct": 100 * atr[i - 1] / close[i],
                "macd_pct": 100 * macd[i] / close[i],
                "signal_pct": 100 * signal[i - 25] / close[i],
                "histogram_pct": 100 * (macd[i] - signal[i - 25]) / close[i],
                "volatility20_pct": 100 * volatility,
                "volume_ratio": ratio,
                "regime": "up" if move > band else "down" if move < -band else "sideways",
            },
        )


def examples(candles, step, volume_lag):
    if step not in (DAY, 14400, 3600) or volume_lag not in (0, 2):
        raise ValueError("Unknown interval or volume lag")
    for chunk in segments(candles, step):
        for i, x in indicators(chunk, step, volume_lag):
            y = {"close_at": x["close_at"]}
            for horizon in HORIZONS:
                target = i + horizon * DAY // step
                target_at = chunk[i].time + horizon * DAY
                direction = change = None
                if target_at > candles[-1].time:
                    status = "pending"
                elif block(iso(target_at + step)) != x["block"]:
                    status = "boundary"
                elif target >= len(chunk):
                    status = "gap"
                else:
                    status = "ok"
                    diff = chunk[target].close - chunk[i].close
                    change = 100 * diff / chunk[i].close
                    direction = "up" if diff > 0 else "down" if diff < 0 else "flat"
                y[f"status_{horizon}d"] = status
                y[f"return_{horizon}d"] = change
                y[f"direction_{horizon}d"] = direction
            yield x, y
