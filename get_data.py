"""Download daily BTC/USDT and ETH/USDT candles (1 Jan 2021 to 31 Dec 2025) from Binance's public klines API.

No API key is needed. The files are written to data/BTCUSDT.csv and data/ETHUSDT.csv, the paths strategy.ipynb reads.
Taker-buy volume is kept because the BTC strategy uses order flow to size positions.

    python get_data.py
"""
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

START = datetime(2021, 1, 1, tzinfo=timezone.utc)
END = datetime(2025, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
SYMBOLS = ("BTCUSDT", "ETHUSDT")
OUT_DIR = Path(__file__).resolve().parent / "data"
# api.binance.com is blocked in some regions; the data-api mirror serves the same public market data.
BASES = ("https://api.binance.com", "https://data-api.binance.vision")
DAY_MS = 86_400_000
COLUMNS = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume", "trades",
           "taker_buy_base_asset_volume", "taker_buy_quote_asset_volume", "ignore"]


def fetch(symbol: str, base: str) -> pd.DataFrame:
    cursor, end_ms, rows = int(START.timestamp() * 1000), int(END.timestamp() * 1000), []
    while cursor <= end_ms:
        resp = requests.get(f"{base}/api/v3/klines", timeout=30,
                            params={"symbol": symbol, "interval": "1d", "startTime": cursor,
                                    "endTime": end_ms, "limit": 1000})
        resp.raise_for_status()
        batch = resp.json()
        if not batch:
            break
        rows.extend(batch)
        cursor = int(batch[-1][0]) + DAY_MS
        time.sleep(0.2)
    df = pd.DataFrame(rows, columns=COLUMNS).drop(columns=["close_time", "ignore"])
    df = df.drop_duplicates("open_time").sort_values("open_time")
    df.insert(1, "date", pd.to_datetime(df["open_time"], unit="ms", utc=True).dt.strftime("%Y-%m-%d"))
    return df.drop(columns="open_time")


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    for symbol in SYMBOLS:
        for base in BASES:
            try:
                df = fetch(symbol, base)
                break
            except requests.RequestException as err:
                print(f"{symbol}: {base} failed ({err}), trying the next source")
        else:
            raise SystemExit(f"{symbol}: every source failed")
        path = OUT_DIR / f"{symbol}.csv"
        df.to_csv(path, index=False)
        print(f"{symbol}: {len(df)} days, {df['date'].iloc[0]} to {df['date'].iloc[-1]} -> {path}")


if __name__ == "__main__":
    main()
