"""Unusual options-activity scanner.

Flags option contracts where traded volume is large relative to open interest
and the dollar premium that changed hands is significant — a classic
"smart-money" / unusual-activity screen.

Default filters (the screen described in my trading practice):
  * volume / open interest   >= 3x
  * dollar premium traded     >= $25,000      (volume * mid * 100)
  * days to expiry (DTE)       in [7, 90]

Usage
-----
    python scanner.py --demo                       # offline synthetic run
    python scanner.py -t SPY QQQ NVDA --out hits.csv
    python scanner.py --min-vol-oi 5 --min-premium 50000 --top 15
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
import pandas as pd

from data import CONTRACT_MULTIPLIER, get_chains

DEFAULT_WATCHLIST = [
    "SPY", "QQQ", "AAPL", "MSFT", "NVDA",
    "TSLA", "AMD", "AMZN", "META", "GOOGL",
]


def score_chain(df: pd.DataFrame) -> pd.DataFrame:
    """Add mid price, volume/OI ratio, and dollar premium columns."""
    if df.empty:
        return df
    out = df.copy()
    out["mid"] = (out["bid"].fillna(0) + out["ask"].fillna(0)) / 2
    out.loc[out["mid"] <= 0, "mid"] = out["lastPrice"]
    out["volume"] = out["volume"].fillna(0)
    out["openInterest"] = out["openInterest"].replace(0, np.nan)
    out["vol_oi"] = out["volume"] / out["openInterest"]
    out["premium"] = out["volume"] * out["mid"] * CONTRACT_MULTIPLIER
    return out


def scan(tickers, dte_min, dte_max, min_vol_oi, min_premium, demo=False) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for ticker in tickers:
        try:
            raw = get_chains(ticker, dte_min, dte_max, demo=demo)
        except Exception as exc:  # keep scanning the rest of the watchlist
            print(f"  ! {ticker}: {exc}", file=sys.stderr)
            continue
        if raw is None or raw.empty:
            continue
        scored = score_chain(raw)
        scored.insert(0, "ticker", ticker)
        frames.append(scored)

    if not frames:
        return pd.DataFrame()

    df = pd.concat(frames, ignore_index=True)
    hits = df[
        (df["vol_oi"] >= min_vol_oi)
        & (df["premium"] >= min_premium)
        & (df["dte"].between(dte_min, dte_max))
    ].copy()

    # rank by conviction: how unusual (vol/OI) scaled by how much money moved
    hits["unusual_score"] = hits["vol_oi"] * np.log10(hits["premium"].clip(lower=1))

    cols = [
        "ticker", "type", "strike", "expiry", "dte", "volume", "openInterest",
        "vol_oi", "mid", "premium", "impliedVolatility", "unusual_score",
    ]
    cols = [c for c in cols if c in hits.columns]
    return hits.sort_values("unusual_score", ascending=False)[cols].reset_index(drop=True)


def _pretty(df: pd.DataFrame) -> pd.DataFrame:
    view = df.copy()
    view["premium"] = view["premium"].map(lambda x: f"${x:,.0f}")
    view["vol_oi"] = view["vol_oi"].map(lambda x: f"{x:.1f}x")
    view["mid"] = view["mid"].map(lambda x: f"{x:.2f}")
    if "impliedVolatility" in view:
        view["impliedVolatility"] = view["impliedVolatility"].map(lambda x: f"{x * 100:.0f}%")
    view["unusual_score"] = view["unusual_score"].map(lambda x: f"{x:.1f}")
    return view


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Scan for unusual options activity.")
    p.add_argument("-t", "--tickers", nargs="+", default=DEFAULT_WATCHLIST)
    p.add_argument("--dte-min", type=int, default=7)
    p.add_argument("--dte-max", type=int, default=90)
    p.add_argument("--min-vol-oi", type=float, default=3.0)
    p.add_argument("--min-premium", type=float, default=25_000.0)
    p.add_argument("--top", type=int, default=25)
    p.add_argument("--out", default=None, help="optional CSV output path")
    p.add_argument("--demo", action="store_true", help="use synthetic data (no network)")
    args = p.parse_args(argv)

    tag = " [DEMO]" if args.demo else ""
    print(f"Scanning {len(args.tickers)} tickers{tag} "
          f"(vol/OI>={args.min_vol_oi:g}x, premium>=${args.min_premium:,.0f}, "
          f"DTE {args.dte_min}-{args.dte_max}) ...\n")

    res = scan(args.tickers, args.dte_min, args.dte_max,
               args.min_vol_oi, args.min_premium, demo=args.demo)

    if res.empty:
        print("No contracts matched the filters.")
        return 0

    pd.set_option("display.width", 160)
    pd.set_option("display.max_columns", 20)
    print(_pretty(res.head(args.top)).to_string(index=False))
    print(f"\n{len(res)} total matches.")

    if args.out:
        res.to_csv(args.out, index=False)
        print(f"Saved full results -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
