# Risk-aware rule-based trend strategies for BTC/USDT and ETH/USDT

Two daily trading strategies, one for BTC/USDT and one for ETH/USDT. Both run on an **event-driven backtest engine written from scratch**: no backtesting or trading library is used. The backtest covers **1 Jan 2021 – 31 Dec 2025**, charges **0.15% on every executed leg** and uses **no leverage**.

Built for the Inter IIT Bootcamp Quant '26 problem statement (IIT Guwahati). Everything is in one notebook, [`strategy.ipynb`](strategy.ipynb), which runs from data to features, engine, metrics, self-checks, robustness tests and an ML explainability audit.

## Results

Net of fees, on 1,826 daily bars.

| | BTC strategy | BTC buy & hold | ETH strategy | ETH buy & hold |
|---|---:|---:|---:|---:|
| **Total return** | **886.3%** | 198.8% | **901.0%** | 307.7% |
| **Sharpe** | **1.33** | 0.67 | **1.28** | 0.75 |
| Sortino | 2.06 | – | 2.16 | – |
| **Max drawdown** | **31.2%** | 76.6% | **35.1%** | 79.3% |
| Quarters beaten | 11 / 20 | – | 12 / 20 | – |
| Closed trades | 106 | – | 71 | – |
| Win rate | 48.1% | – | 42.3% | – |

**Long-only** (`ALLOW_SHORT=0`):

| | Return | Sharpe | Max drawdown |
|---|---:|---:|---:|
| BTC | 651.2% | 1.21 | 30.2% |
| ETH | 898.1% | 1.29 | 29.6% |

**By period** (with shorts):

| | 2021 | 2022–23 | 2024–25 |
|---|---:|---:|---:|
| BTC strategy (Sharpe) | +80.5% (1.49) | +125.2% (1.30) | +142.6% (1.27) |
| BTC buy & hold | +57.6% | −8.5% | +107.3% |
| ETH strategy (Sharpe) | +192.5% (2.07) | +81.3% (1.02) | +88.8% (0.99) |
| ETH buy & hold | +404.4% | −37.9% | +30.2% |

> **These are in-sample numbers.** The rules were developed on the same 2021–2025 sample they are tested on, so the period table shows whether the edge is spread over time, not how the strategy would do on unseen data. See [Limitations](#limitations).

![BTC equity, drawdown and position](figures/BTC_equity_drawdown_exposure.png)
![ETH equity, drawdown and position](figures/ETH_equity_drawdown_exposure.png)

## Strategy

### Shared engine and risk rules
- **Causal timing.** Signals use data up to the close of day *t* and fill at the **next open**. Stops are checked intrabar against the high/low; a bar that gaps through a stop fills at the open.
- **Volatility-target sizing.** Weight = clip(target vol / EWMA vol (λ = 0.94), 10%, 100%). Gross exposure is capped at 100%.
- **Volatility regime with hysteresis.** EWMA vol is ranked against the trailing 365 days:
  - above the 67th percentile, the strategy switches to fast SMAs (10/20/30/40);
  - below the 50th percentile, it switches back to slow SMAs (50/100/150/200).
- **Composite band score.** The score is the mean sign of (close − SMA) across the four windows. A hysteresis state machine sets the direction from this score.

### BTC/USDT: vote-gated trend core, washout satellite, short sleeve
- **Core long:** at least 2 of 3 must hold: close > 100-day EMA, 56-day return > 0, MACD(12,26,9) histogram > 0.
- **Order-flow sizing:** size is cut by up to 25% when the taker-buy z-score is adverse.
- **Washout satellite:** buys capitulation below the Keltner lower band (EMA20 − 1.5 ATR) when the order-flow and CVD z-scores are negative. Held for at most 7 days.
- **Short sleeve:** half size, 4 ATR stop, only when no long sleeve is active.
- **Stops:** 3 ATR on core and satellite, with re-entry lockouts after a stop.

### ETH/USDT: regime-switched composite band
- Long or short when the band score reaches ±0.75; exit toward flat at 0. Shorts are scaled to 0.20.
- **2 ATR** hard stop.
- **Shock exit:** closes a long after a daily return below −2.5σ on at least 1.5× the trailing volume.

## Robustness checks

**Engine self-checks.** All 9 pass in both markets:
- equity is finite and positive
- final equity = capital + sum of trade P&L
- gross profit − gross loss = net profit
- per-trade compounding reproduces final equity
- entries fill at the open
- fees equal exactly 0.15% of traded notional
- no overlapping trades
- exposure stays within caps
- **no look-ahead:** the data is cut short, features and equity are rebuilt, and the overlap must match exactly

**Monte Carlo 1: trade resampling** (5,000 paths). P(profit) is 97.8% for BTC and 98.6% for ETH.
![Trade resampling](figures/monte_carlo_1_trade_resampling.png)

**Monte Carlo 2: parameter perturbation** (200 draws, every parameter moved by up to ±25%).
- 100% of draws are profitable in both markets.
- Sharpe beats buy & hold in 99.5% of draws for BTC and 100% for ETH.
- The BTC quarter-beat rate is fragile: only 45% of draws beat more than half the quarters.

![Parameter perturbation](figures/monte_carlo_2_parameter_perturbation.png)

**Synthetic markets** (10 market types × 24 seeds × 1,826 days). The median return is positive in 7 of 10 market types. The strategies lose in low-vol chop, mean reversion and whipsaw, the expected failure modes for trend followers.
![Synthetic market examples](figures/synthetic_market_examples.png)
![Synthetic market stress test](figures/synthetic_market_stress_test.png)

**ML explainability.**
- A gradient-boosted surrogate reproduces each strategy's long / not-long decision with a time-series-CV **AUC of 0.94**.
- SHAP puts 88% (BTC) and 82% (ETH) of the surrogate's feature importance on the strategy's own inputs.
- A separate 5-day direction model has no skill (AUC ≈ 0.50). This is why the strategies are rule-based rather than ML-driven.

![BTC SHAP](figures/BTC_shap_surrogate.png)

<details><summary>More figures</summary>

![BTC trade history](figures/BTC_trade_history.png)
![ETH trade history](figures/ETH_trade_history.png)
![BTC quarters and trade stats](figures/BTC_quarters_and_trade_stats.png)
![ETH quarters and trade stats](figures/ETH_quarters_and_trade_stats.png)
![ETH SHAP](figures/ETH_shap_surrogate.png)
![BTC partial dependence](figures/BTC_partial_dependence.png)
![ETH partial dependence](figures/ETH_partial_dependence.png)

</details>

## What I tried and dropped

| Idea | Why it was dropped |
|---|---|
| Gaussian HMM regimes | Replaced by the simpler, transparent EWMA-vol percentile regime |
| Minimum holding period | Delayed exits in sharp reversals |
| Hurst-exponent gate | Not needed once order-flow sizing was added |
| CUSUM, trailing and other stops | Unstable; fixed ATR stops were kept |
| Kalman-filter trend, random forest / RL, Bayesian SMA-ATR | Explored in earlier research notebooks; not carried into the final rules |
| ML 5-day direction model | No out-of-sample skill (AUC ≈ 0.50) |

## Run it

```bash
pip install -r requirements.txt
python get_data.py                                   # Binance public klines -> data/BTCUSDT.csv, data/ETHUSDT.csv
jupyter nbconvert --to notebook --execute --inplace strategy.ipynb
ALLOW_SHORT=0 jupyter nbconvert --to notebook --execute --output long_only.ipynb strategy.ipynb
```

- Tables, trade logs and equity curves are written to [`results/`](results/), and figures to [`figures/`](figures/).
- The long-only run writes to `results/long_only/`.
- A full run takes about a minute.

## Repository layout

```
strategy.ipynb   the whole pipeline (14 sections)
get_data.py      downloads the daily candles
figures/         charts from the main run
results/         metrics, trade logs, equity curves, Monte Carlo and synthetic-market tables (+ long_only/)
```

## Limitations
- There are 5 years of data and 20 quarters, with only a few independent market cycles. Every number above is in-sample, and many variants were tried along the way, so the true edge is smaller than the backtest shows.
- Borrow costs and perpetual funding on shorts are not modelled, so the with-shorts figures are optimistic. The long-only run is the conservative reference.
- Fills assume the daily open with a flat 0.15% cost. There is no market-impact model.

## License
MIT
