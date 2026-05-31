# Options Signal Scanner

![Python](https://img.shields.io/badge/Python-7B1E3A?style=flat-square&logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-7B1E3A?style=flat-square&logo=pandas&logoColor=white)
![yfinance](https://img.shields.io/badge/yfinance-7B1E3A?style=flat-square)
![License: MIT](https://img.shields.io/badge/License-MIT-D4AF37?style=flat-square)

A command-line scanner that flags **unusual options activity** — contracts where
traded volume is large relative to open interest and a meaningful amount of
premium changed hands. It's the "smart-money" screen from my own trading
practice, turned into a repeatable tool.

## Screen

| Filter | Default | Meaning |
|---|---|---|
| Volume / Open Interest | `>= 3x` | far more trading today than the existing position base |
| Dollar premium | `>= $25,000` | `volume × mid × 100` — real money, not noise |
| Days to expiry (DTE) | `7 – 90` | excludes lottery-ticket 0DTE and far-dated leaps |

Matches are ranked by an `unusual_score` = `(vol/OI) × log10(premium)`.

## Quick start

```bash
pip install -r requirements.txt

python scanner.py --demo                 # offline synthetic run (no network)
python scanner.py -t SPY QQQ NVDA TSLA   # live data via yfinance
python scanner.py --min-vol-oi 5 --min-premium 50000 --top 15 --out hits.csv
```

## Options

| Flag | Default | Description |
|---|---|---|
| `-t, --tickers` | 10-name watchlist | tickers to scan |
| `--dte-min` / `--dte-max` | `7` / `90` | days-to-expiry window |
| `--min-vol-oi` | `3.0` | minimum volume/OI ratio |
| `--min-premium` | `25000` | minimum dollar premium |
| `--top` | `25` | rows to print |
| `--out` | – | save full results to CSV |
| `--demo` | – | use synthetic data, no network needed |

## Files

```
scanner.py   # filtering, scoring, ranking, CLI
data.py      # yfinance chains (live) + synthetic chains (--demo)
```

## Notes

- Live data comes from Yahoo Finance and is delayed; treat it as a research
  screen, not an execution feed.
- For research and educational use only — **not financial advice**.

## License

MIT © 2026 Shaktiprasad Shimpi
