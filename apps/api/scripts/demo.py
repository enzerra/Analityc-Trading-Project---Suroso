"""Exercise the local API with a fresh session and real SOL/USD candles (T39)."""

from getpass import getpass
from uuid import uuid4

import httpx


def post(client, path, **body):
    response = client.post(path, json=body, headers={"Idempotency-Key": str(uuid4())})
    return response.raise_for_status().json()


def demo(client):
    client.get("coins").raise_for_status()
    catalog = client.get("strategies").raise_for_status().json()["items"]
    start, end = "2022-01-01", "2025-12-31"
    chart = client.get("market/solana", params={"start": start, "end": end})
    series = chart.raise_for_status().json()
    coverage = series["coverage"]
    print(f"SOL/USD {start} to {end} | {len(series['bars'])} candle | gap {coverage['gaps']}")
    catalog = [s for s in catalog if s["patterns"]["bullish"]["match_mode"] == "similarity"]
    if len(catalog) != 2:
        raise RuntimeError("The demo requires two built-in strategies.")

    custom = post(client, "strategies", name="Demo 5 candle")
    bars = series["bars"][:5]
    for direction, prediction in (("bullish", "up"), ("bearish", "down")):
        sample = bars if direction == "bullish" else bars[::-1]
        client.put(
            f"strategies/{custom['id']}/patterns/{direction}",
            json={
                "expected_version": 0,
                "duration_days": 4,
                "points": [{"t": i, "p": bar["close"]} for i, bar in enumerate(sample)],
                "prediction": {"direction": prediction},
                "source_start": bars[0]["date"],
                "source_end": bars[-1]["date"],
            },
        ).raise_for_status()

    for strategy in [*catalog, custom]:
        run = post(
            client,
            "backtests",
            strategy_id=strategy["id"],
            coin_id="solana",
            start_date=start,
            end_date=end,
            directions=["bullish", "bearish"],
            expected_dataset_hash=series["dataset_hash"],
        )
        path = f"backtests/{run['id']}"
        saved = client.get(path).raise_for_status().json()
        matches = client.get(f"{path}/matches").raise_for_status().json()
        stats = run["summary"]["overall"]
        if saved != run or matches["total_items"] != stats["found"]:
            raise RuntimeError("Ringkasan dan hasil tersimpan berbeda.")
        print(strategy["name"], run["engine_version"], run["config"]["algorithm"], stats)
        if run["warnings"]:
            print("  Peringatan", ", ".join(run["warnings"]))
        if matches["items"]:
            match_id = matches["items"][0]["id"]
            detail = client.get(f"{path}/matches/{match_id}").raise_for_status().json()
            print("  ", detail["confirmation_date"], detail["direction"], detail["outcome"])
            evidence = detail["evidence"]
            if "dc_step" in evidence:
                print("  DC step", round(evidence["dc_step"], 6), "| ekstrem -> konfirmasi")
                for p in evidence["pivots"]:
                    print("   ", p["kind"], p["date"], "->", p["confirmed_on"])
        if strategy["id"] == custom["id"]:
            for direction in run["directions"]:
                page = (
                    client.get(f"{path}/matches", params={"view": "top5", "direction": direction})
                    .raise_for_status()
                    .json()
                )
                print("  Top 5", direction, "| skor kemiripan di luar sampel")
                for hit in page["items"]:
                    print(
                        "   ",
                        hit["start_date"],
                        "-",
                        hit["confirmation_date"],
                        f"{hit['score']:.2f}",
                    )


if __name__ == "__main__":
    with httpx.Client(
        base_url="http://127.0.0.1:8100/api/v1/", timeout=65, trust_env=False
    ) as client:
        try:
            if client.get("auth/session").raise_for_status().json()["required"]:
                client.post(
                    "auth/judge", json={"code": getpass("Local judge code: ")}
                ).raise_for_status()
            demo(client)
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            message = exc.response.json()["error"]["message"]
            raise SystemExit(f"HTTP {status} - {message}") from None
