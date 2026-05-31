"""Data access for the options scanner.

Two modes:
  * live  -> pulls real option chains from Yahoo Finance via yfinance
  * demo  -> generates plausible synthetic chains so the tool runs offline
"""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

CONTRACT_MULTIPLIER = 100  # one US equity option contract = 100 shares


def _today() -> dt.date:
    return dt.date.today()


def fetch_live_chains(ticker: str, dte_min: int, dte_max: int) -> pd.DataFrame:
    """Fetch real option chains for `ticker` within the DTE window."""
    import yfinance as yf  # imported lazily so demo mode needs no network

    tk = yf.Ticker(ticker)
    try:
        spot = float(tk.history(period="1d")["Close"].iloc[-1])
    except Exception:
        spot = float("nan")

    today = _today()
    frames: list[pd.DataFrame] = []
    for exp in tk.options:
        exp_date = dt.datetime.strptime(exp, "%Y-%m-%d").date()
        dte = (exp_date - today).days
        if dte < dte_min or dte > dte_max:
            continue
        chain = tk.option_chain(exp)
        for opt_type, df in (("call", chain.calls), ("put", chain.puts)):
            if df is None or df.empty:
                continue
            d = df.copy()
            d["type"] = opt_type
            d["expiry"] = exp
            d["dte"] = dte
            d["spot"] = spot
            frames.append(d)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def synthetic_chains(ticker: str, dte_min: int, dte_max: int) -> pd.DataFrame:
    """Deterministic synthetic chain (per ticker) for demos and tests."""
    rng = np.random.default_rng(abs(hash(ticker)) % (2**32))
    spot = float(rng.uniform(50, 400))
    today = _today()
    rows: list[dict] = []
    for dte in (d for d in (7, 14, 30, 45, 60, 90) if dte_min <= d <= dte_max):
        exp = (today + dt.timedelta(days=dte)).isoformat()
        for strike in np.round(np.linspace(spot * 0.8, spot * 1.2, 21)):
            for opt_type in ("call", "put"):
                mid = float(max(0.05, rng.uniform(0.2, 9.0)))
                rows.append(
                    dict(
                        contractSymbol=f"{ticker}{exp}{opt_type[0].upper()}{int(strike)}",
                        strike=float(strike),
                        bid=mid * 0.98,
                        ask=mid * 1.02,
                        lastPrice=mid,
                        volume=int(rng.integers(0, 9000)),
                        openInterest=int(rng.integers(1, 4000)),
                        impliedVolatility=float(rng.uniform(0.15, 0.65)),
                        type=opt_type,
                        expiry=exp,
                        dte=dte,
                        spot=spot,
                    )
                )
    return pd.DataFrame(rows)


def get_chains(ticker: str, dte_min: int, dte_max: int, demo: bool = False) -> pd.DataFrame:
    if demo:
        return synthetic_chains(ticker, dte_min, dte_max)
    return fetch_live_chains(ticker, dte_min, dte_max)
