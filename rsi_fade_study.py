"""Does fading RSI 70/30 work on BTC? Measure forward returns after each RSI cross.

Reads data/<symbol>_4h.csv (run fetch_data.py first).

Usage:
    python rsi_fade_study.py            # BTCUSDT
    python rsi_fade_study.py ETHUSDT
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent / "data"


def load(symbol):
    df = pd.read_csv(DATA / f"{symbol.lower()}_4h.csv", parse_dates=["time"])
    df["close"] = df["close"].astype(float)
    return df


def rsi(close, n=14):
    # Wilder's RSI, the same smoothing TradingView uses.
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def forward(df, h):
    return df["close"].shift(-h) / df["close"] - 1


RULES = [
    ("Short when RSI crosses above 70", "ob", -1),
    ("Short when RSI falls back below 70", "ob_exit", -1),
    ("Buy when RSI crosses below 30", "os", 1),
    ("Buy when RSI climbs back above 30", "os_exit", 1),
]


def study(df):
    df = df.copy()
    df["rsi"] = rsi(df["close"])
    df["ob"] = (df["rsi"] > 70) & (df["rsi"].shift() <= 70)
    df["os"] = (df["rsi"] < 30) & (df["rsi"].shift() >= 30)
    df["ob_exit"] = (df["rsi"] < 70) & (df["rsi"].shift() >= 70)
    df["os_exit"] = (df["rsi"] > 30) & (df["rsi"].shift() <= 30)
    rows = []
    for name, mask, side in RULES:
        row = {"rule": name}
        for h, label in ((6, "1d"), (12, "2d"), (24, "4d")):
            r = (forward(df, h)[df[mask]] * side).dropna()
            row["n"] = len(r)
            row[f"avg_{label}_%"] = round(r.mean() * 100, 2) if len(r) else np.nan
            if label == "4d":
                row["win_4d_%"] = round((r > 0).mean() * 100, 1) if len(r) else np.nan
        rows.append(row)
    baseline = forward(df, 24).dropna().mean() * 100
    runs, cur = [], 0
    for v in df["rsi"] > 70:
        if v:
            cur += 1
        elif cur:
            runs.append(cur)
            cur = 0
    return df, pd.DataFrame(rows), baseline, runs


if __name__ == "__main__":
    symbol = (sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT").upper()
    df, res, baseline, runs = study(load(symbol))
    print(f"{symbol} 4h: {len(df)} candles, {df['time'].iloc[0]} -> {df['time'].iloc[-1]}")
    print(f"close {df['close'].iloc[0]:,.1f} -> {df['close'].iloc[-1]:,.1f}")
    print(res.to_string(index=False))
    print(f"baseline: average 4-day return of a random long = {baseline:.2f}%")
    print("overbought runs (consecutive candles above 70):", runs)
