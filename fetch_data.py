"""Download public BTCUSDT perpetual data from WEEX (no API key) and save CSV snapshots.

Usage:
    python fetch_data.py                # BTCUSDT
    python fetch_data.py ETHUSDT        # any WEEX USDT-M perpetual
"""
import sys
from pathlib import Path

import pandas as pd
import requests

BASE = "https://api-contract.weex.com/capi/v3/market"
DATA = Path(__file__).resolve().parent / "data"

KLINE_COLUMNS = ["open_time", "open", "high", "low", "close", "volume",
                 "close_time", "quote_volume", "trades", "taker_buy", "taker_buy_quote"]


def get(path, **params):
    r = requests.get(BASE + path, params=params, timeout=20)
    r.raise_for_status()
    return r.json()


def klines(symbol, interval="4h", limit=1000):
    df = pd.DataFrame(get("/klines", symbol=symbol, interval=interval, limit=limit), columns=KLINE_COLUMNS)
    df["time"] = pd.to_datetime(df["open_time"], unit="ms")
    # Drop the candle that is still open, so results do not change while it forms.
    now_ms = pd.Timestamp.now(tz="UTC").value // 1_000_000
    df = df[df["close_time"].astype("int64") < now_ms]
    return df.sort_values("time").drop_duplicates("time").reset_index(drop=True)


def funding(symbol, limit=100):
    df = pd.DataFrame(get("/fundingRate", symbol=symbol, limit=limit))
    df["time"] = pd.to_datetime(df["fundingTime"], unit="ms")
    df["funding"] = df["fundingRate"].astype(float)
    return df[["time", "funding"]].sort_values("time").reset_index(drop=True)


if __name__ == "__main__":
    symbol = (sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT").upper()
    DATA.mkdir(exist_ok=True)
    k = klines(symbol)
    f = funding(symbol)
    k.to_csv(DATA / f"{symbol.lower()}_4h.csv", index=False)
    f.to_csv(DATA / f"{symbol.lower()}_funding.csv", index=False)
    print(f"{symbol}: {len(k)} candles {k['time'].iloc[0]} -> {k['time'].iloc[-1]}, {len(f)} funding prints")
