"""Is one side of a perpetual futures market crowded? Funding rate + taker buy ratio z-scores.

Reads data/<symbol>_4h.csv and data/<symbol>_funding.csv (run fetch_data.py first).

Usage:
    python funding_taker_crowding.py            # BTCUSDT
    python funding_taker_crowding.py ETHUSDT
"""
import sys
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent / "data"


def load(symbol, bars=180):
    px = pd.read_csv(DATA / f"{symbol.lower()}_4h.csv", parse_dates=["time"]).tail(bars)
    for c in ["close", "volume", "taker_buy"]:
        px[c] = px[c].astype(float)
    f = pd.read_csv(DATA / f"{symbol.lower()}_funding.csv", parse_dates=["time"])
    # Funding settles every 8 hours; each 4h candle takes the latest print.
    df = pd.merge_asof(px[["time", "close", "volume", "taker_buy"]].sort_values("time"),
                       f.sort_values("time"), on="time")
    return df.dropna().reset_index(drop=True)


def crowding(df, window=42):
    # 42 candles of 4h = 7 days. Compare each series with its own recent past,
    # because every venue has a different taker-buy baseline.
    out = df.copy()
    roll = out["funding"].rolling(window)
    out["funding_z"] = (out["funding"] - roll.mean()) / roll.std()
    out["taker_buy_ratio"] = out["taker_buy"].rolling(6).sum() / out["volume"].rolling(6).sum()
    troll = out["taker_buy_ratio"].rolling(window)
    out["taker_z"] = (out["taker_buy_ratio"] - troll.mean()) / troll.std()

    def label(r):
        if r.funding_z > 1.5 and r.taker_z > 1:
            return "crowded long"
        if r.funding_z < -1.5 and r.taker_z < -1:
            return "crowded short"
        if r.funding_z > 1.5 and r.taker_z < -1:
            return "longs paying, buyers fading"
        return "neutral"

    out["state"] = out.apply(label, axis=1)
    return out


if __name__ == "__main__":
    symbol = (sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT").upper()
    df = crowding(load(symbol))
    df["funding_bps"] = df["funding"] * 10_000
    cols = ["time", "close", "funding_bps", "funding_z", "taker_buy_ratio", "taker_z", "state"]
    print(df[cols].tail(8).to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print()
    print(df["state"].value_counts().to_string())
