# Crypto Indicator Research

Small, reproducible Python studies of technical indicators and perpetual futures data on Bitcoin. Each study is one script, uses free public exchange data (no API key), and ships with the data snapshot it was run on, so you get the same numbers we did.

| Study | Question | Script |
|---|---|---|
| [RSI 70/30 fade test](#study-1-does-fading-rsi-7030-work-on-btc) | Does shorting overbought and buying oversold RSI make money on BTC? | `rsi_fade_study.py` |
| [Funding and taker flow crowding](#study-2-is-the-perpetual-futures-trade-crowded) | Is one side of the BTC perpetual futures market crowded right now? | `funding_taker_crowding.py` |

Data: 999 four-hour BTCUSDT perpetual candles from WEEX, 15 June to 28 November 2026, plus the last 100 funding rate prints. Snapshot in [`data/`](data/).

## Quick start

```bash
pip install -r requirements.txt
python rsi_fade_study.py           # uses the snapshot in data/
python funding_taker_crowding.py

python fetch_data.py               # refresh the snapshot with the latest data
python fetch_data.py ETHUSDT       # or pull any other USDT-M perpetual
python rsi_fade_study.py ETHUSDT
```

`fetch_data.py` drops the candle that is still forming, so a result never changes halfway through a bar.

## Study 1: Does fading RSI 70/30 work on BTC?

The textbook rule: RSI above 70 is overbought, so sell; below 30 is oversold, so buy. We tested two versions:

1. **Fade on entry**: trade the first candle that closes beyond 70 or 30.
2. **Fade on exit**: wait for RSI to come back inside the band, then trade. This is the version usually recommended once version 1 has burned you.

RSI is the standard 14-period Wilder version (the same smoothing TradingView uses). Returns are measured 6, 12 and 24 candles later (1, 2 and 4 days), signed in the direction of the trade.

### Results (BTCUSDT 4h, 15 Jun – 28 Nov 2026)

| Rule | Signals | Avg 1 day | Avg 2 days | Avg 4 days | Win rate (4 days) |
|---|---|---|---|---|---|
| Short when RSI crosses above 70 | 11 | −1.24% | −3.07% | **−5.14%** | 36.4% |
| Short when RSI falls back below 70 | 11 | −0.72% | −2.74% | −4.01% | 45.5% |
| Buy when RSI crosses below 30 | 14 | −0.66% | −1.22% | −1.60% | 42.9% |
| Buy when RSI climbs back above 30 | 15 | −0.65% | −0.53% | −1.70% | 33.3% |

Baseline: a long held for any random 4-day window in this sample returned −0.10% on average. The market was roughly flat, and every version of "fade the extreme" still lost money.

### Where the losses came from

One run explains most of it. On 19 August 2026, RSI crossed 70 with BTC at $68,526. It stayed above 70 for **22 consecutive 4-hour candles** (almost four days) and peaked at 94.4. When it finally closed back under 70, BTC was at $76,020, up 10.9%. Shorting at that "confirmed" exit still lost another 4.0% over the next four days.

Overbought runs in the sample lasted 1, 1, 2, 1, 22, 4, 5, 3, 9, 13 and 1 candles. You cannot tell in advance which one you are in, and the long ones do all the damage.

### Reading

On a trending asset, RSI above 70 behaves more like a momentum reading than an exhaustion reading: it only gets to 90 when almost every recent candle closes up. In this sample it worked better as a filter ("don't short this") than as a trigger. For how the same August run looks on the daily chart, with divergence and range examples, see this walkthrough of [RSI on real BTC charts](https://coinpred.com/news/how-to-use-rsi-crypto/).

## Study 2: Is the perpetual futures trade crowded?

Perpetual futures publish two positioning signals a price chart does not show:

- **Funding rate**: what longs pay shorts (or the reverse) every 8 hours.
- **Taker buy ratio**: the share of volume where the buyer crossed the spread.

The script turns both into z-scores against their own last 7 days (42 four-hour candles). Fixed thresholds do not travel well: on this venue the 24-hour taker buy ratio sat near 47% for weeks, so a fixed "above 52% = aggressive buyers" line never fired.

| State | Funding z | Taker z | Reading |
|---|---|---|---|
| Crowded long | > 1.5 | > 1 | Late longs are chasing and paying for it |
| Crowded short | < −1.5 | < −1 | The mirror image |
| Longs paying, buyers fading | > 1.5 | < −1 | Longs hold an expensive position, nobody new is adding |
| Neutral | anything else | | |

### Results (last 180 candles, to 28 Nov 2026)

| State | Candles |
|---|---|
| Neutral | 173 |
| Crowded short | 6 |
| Longs paying, buyers fading | 1 |

The filter stays quiet most of the time, which is the point. On 28 November taker buying was more than 2 standard deviations above its weekly average while funding was only mildly elevated (z ≈ 1.2): buyers were stepping in on the dip, but not yet paying up to hold.

Order flow describes the candle you are in much better than the next one. A separate test on BTC 5-minute data found taker imbalance correlated 0.44 with the same candle and only −0.10 with the next ([perpetual basis and order flow test](https://coinpred.com/news/perpetual-basis-order-flow-btc/)). Use this output as context, not as an entry rule.

## Caveats

- Small samples: 11 to 15 signals per RSI rule, one asset, one timeframe, one market regime. Enough to question a rule, not to prove a law.
- No fees, slippage or stops. These scripts test signals, not complete strategies.
- One venue. Funding and taker flow differ between exchanges; rerun on your own venue before relying on thresholds.

## Ideas to extend

- Run both studies on ETHUSDT and SOLUSDT, or on 1h and 1d candles.
- Add open interest to the crowding model (most exchanges only give the current value, so store snapshots).
- Combine them: does an RSI-70 short work better when the crowding model says "crowded long"?

If you get different results on another market, open an issue. We would like to know.

## About

Maintained by [Coinpred](https://coinpred.com/), which publishes BTC and ETH direction analysis built from technical indicators, order flow and funding data. These scripts are research examples, not trading advice.

## License

MIT. See [LICENSE](LICENSE).
