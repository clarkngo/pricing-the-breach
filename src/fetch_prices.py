"""Download daily adjusted closes for every event ticker plus SPY (market proxy) from Yahoo Finance.

Output: data/processed/prices.csv (wide: date x ticker), data/processed/price_coverage.csv
"""
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
START = int(datetime(2022, 9, 1, tzinfo=timezone.utc).timestamp())
END = int(datetime.now(timezone.utc).timestamp())
MARKET = "SPY"


def fetch(ticker):
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
        f"?period1={START}&period2={END}&interval=1d&events=div,splits"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)["chart"]["result"][0]
    ts = pd.to_datetime(res["timestamp"], unit="s").normalize()
    adj = res["indicators"]["adjclose"][0]["adjclose"]
    return pd.Series(adj, index=ts, name=ticker).dropna()


def main():
    ev = pd.read_csv(OUT / "events.csv")
    tickers = sorted({t for t in ev.ticker.dropna() if t and not t.startswith("CIK")}) + [MARKET]
    series, cov = [], []
    for t in tickers:
        try:
            s = fetch(t.replace(".", "-"))
            s = s[~s.index.duplicated()]
            series.append(s.rename(t))
            cov.append({"ticker": t, "first": s.index.min().date(), "last": s.index.max().date(), "n": len(s)})
        except Exception as e:  # delisted / unknown ticker
            cov.append({"ticker": t, "first": None, "last": None, "n": 0, "error": str(e)[:80]})
        time.sleep(0.2)
    px = pd.concat(series, axis=1, sort=True)
    px.index.name = "date"
    px.to_csv(OUT / "prices.csv")
    pd.DataFrame(cov).to_csv(OUT / "price_coverage.csv", index=False)
    ok = sum(c["n"] > 0 for c in cov)
    print(f"prices for {ok}/{len(tickers)} tickers, {px.index.min().date()} to {px.index.max().date()}")


if __name__ == "__main__":
    main()
