# btc-eth-trend-strategy

Daily trend-following strategies for BTC/USDT and ETH/USDT, made for the Inter IIT Bootcamp Quant '26 problem statement at IIT Guwahati.

The backtester is my own: a small event-driven engine in the notebook, with no backtrader or vectorbt. Orders fill at the next day's open, every trade pays 0.15%, and there's no leverage. Data runs from Jan 2021 to Dec 2025.

![BTC equity curve](figures/BTC_equity_drawdown_exposure.png)

## Results

| | BTC | BTC buy & hold | ETH | ETH buy & hold |
|---|---:|---:|---:|---:|
| Return | 886% | 199% | 901% | 308% |
| Sharpe | 1.33 | 0.67 | 1.28 | 0.75 |
| Max drawdown | 31% | 77% | 35% | 79% |
| Quarters beating B&H | 11/20 | | 12/20 | |
| Trades | 106 | | 71 | |

With shorting turned off, BTC makes 651% (Sharpe 1.21) and ETH 898% (Sharpe 1.29), both with drawdowns around 30%. The longs do most of the work, especially on ETH.

Year by year, it trails buy & hold in strong bull years (2023 and 2024 for both coins, and 2021 for ETH). It makes the difference in down years:
- In 2022 both coins lost more than 60%, while BTC was down 1.6% and ETH up 48%.
- In 2025 both coins fell, while both strategies made 19–39%.

A caveat: I built and tuned these rules on the same 2021–2025 data they're tested on. So these are in-sample numbers, and the real edge is smaller than this table shows.

## How it works

Both coins share the same base:
- Position size is volatility-targeted (target vol / EWMA vol, clipped to 10–100% of equity).
- A "band score" averages sign(close − SMA) over four windows. When volatility is high (top third of the last year) it switches from 50/100/150/200-day SMAs to 10/20/30/40, and it stays there until vol drops back below the median, so it doesn't flicker between the two.

**BTC**
- Goes long when 2 of 3 agree: price above the 100-day EMA, 56-day return positive, MACD histogram positive.
- Trades a bit smaller when taker-buy flow is weak.
- Has a separate small position that buys sharp sell-offs below the lower Keltner band, held for at most a week.
- Shorts at half size when the band score is negative and nothing else is on.
- Stops are 3 ATR (4 ATR on shorts).

**ETH**
- Simpler. It goes long or short when all four SMAs agree (score ±0.75) and goes flat when the score hits 0.
- Shorts are only 0.2× size. Over 37 trades they roughly broke even (about −$5.9k on $100k).
- 2 ATR stop, plus an exit after a crash day (worse than −2.5σ on high volume).

## Checking it

Backtests lie easily, so the notebook checks itself:
- **Accounting:** the trade P&Ls add up to the final equity, fees are exactly 0.15%, and no trades overlap.
- **No look-ahead:** I cut off the last 25% of the data, rebuild everything, and make sure nothing earlier changes.
- **Monte Carlo on trades:** reshuffling and resampling the trades 5,000 times stays profitable in about 98% of runs.
- **Parameter perturbation:** moving every parameter by up to ±25% over 200 runs, all runs are profitable. The BTC "beat buy & hold in more than half the quarters" result is fragile, though: only 45% of runs keep it.
- **Fake markets:** on simulated data (10 market types), it makes money in trending and fat-tailed markets and loses in choppy, mean-reverting ones. That's what you'd expect from a trend follower.

![Parameter perturbation](figures/monte_carlo_2_parameter_perturbation.png)
![Synthetic markets](figures/synthetic_market_stress_test.png)

I also tried ML in two ways:
- A gradient-boosting model trained to predict 5-day direction from the same features had no skill (AUC ≈ 0.50). That's part of why the strategy stayed rule-based.
- A model trained to copy the strategy's long/flat decisions does it well (AUC 0.94). SHAP confirms it relies on the trend features the rules actually use (56-day return, distance from the EMA, the band score).

All the charts are in [`figures/`](figures/), and the tables are in [`results/`](results/).

## Things that didn't make it

I tried a lot of things that didn't survive:
- an HMM for regimes (the volatility percentile did the same job more simply);
- a Hurst-exponent filter;
- minimum holding periods (they hurt in sharp reversals);
- trailing and CUSUM stops;
- a Kalman-filter trend;
- a random forest.

## Running it

```bash
pip install -r requirements.txt
python get_data.py          # pulls daily candles from Binance into data/
jupyter notebook strategy.ipynb
```

Set `ALLOW_SHORT=0` in the environment for the long-only version; its results go to `results/long_only/`. A full run takes about a minute.

## Limitations

- Only five years and 20 quarters of data, and a lot of variants were tried along the way.
- Short borrow and funding costs aren't modelled, so the long-only numbers are the honest ones.
- Fills at the daily open with a flat 0.15% cost; no slippage model beyond that.
