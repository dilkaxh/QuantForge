# QuantForge

Quantitative market research for US and Pakistani equities.

**Created by Dilkash Kumar** · BSBA, FAST · v0.1.1

I started QuantForge as a way to connect financial modelling with Python, statistics and quantitative finance. The first release focuses on a question that comes before any portfolio model: how do we turn closing prices into reliable, comparable return series?

The longer-term research interest is the difference between US and Pakistani equity markets, particularly their volatility, drawdowns and diversification characteristics. This repository is the starting point for that work, not a completed empirical study.

![Indexed performance of five simulated US asset series](examples/us/normalized_performance.png)

*Illustration from a seeded simulation. These are not historical security prices or investment results.*

## What is in this release?

- A daily price loader for US equities through Yahoo Finance and a CSV importer for PSX data.
- Price validation, missing-observation reports, simple and log returns, and rebased performance.
- Descriptive risk statistics: annualized volatility, cumulative return, CAGR and maximum drawdown.
- An independent Excel return reconciliation and a function for converting PKR prices into USD.
- A standalone research notebook, reproducible demo data, and offline tests.

## Getting started

Use Python 3.11 or 3.12. From the repository root:

```bash
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on macOS/Linux or `.venv\Scripts\Activate.ps1` in Windows PowerShell. Then run:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m quantforge.pipeline --market us --source demo
python -m quantforge.pipeline --market psx --source demo
```

The demos do not require market-data access. Both use seeded, simulated weekday prices and write CSV tables, a chart, an Excel research dashboard and source metadata to `outputs/<market>/<source>/`. The generated weekdays are not official exchange calendars.

Prefer a notebook? Open [Market data and returns](notebooks/01_market_data_and_returns.ipynb) in Jupyter or upload it to [Google Colab](https://colab.research.google.com/). The notebook runs on its own with NumPy, pandas and Matplotlib; its saved outputs are from the synthetic US example.

## Working with historical prices

### US equities

```bash
python -m quantforge.pipeline --market us --source yahoo --start 2020-01-01 --end 2026-01-01
```

The default universe contains AAPL, MSFT, NVDA, SPY and GLD. SPY provides broad US equity exposure and GLD provides gold exposure. The dates define a fixed research window ending on 31 December 2025 (`--end` is exclusive). Yahoo Finance supplies provider-adjusted closing prices through `yfinance`. The integration has been tested against a mocked response; live retrieval and corporate-action adjustments still need verification. This is a hand-picked sample, not a survivorship-bias-free universe.

### Pakistan Stock Exchange

Obtain authorized historical data from the [PSX data portal](https://dps.psx.com.pk/historical) or another documented source. Prepare a CSV with dates in ISO format and one column per security:

```csv
Date,MEBL,UBL,OGDC,HUBC,LUCK
2025-01-02,100,100,100,100,100
2025-01-03,101,99,102,98,103
```

The numbers above are invented solely to show the file format. To analyze actual raw closing prices:

```bash
python -m quantforge.pipeline --market psx --source csv --csv data/raw/psx_prices.csv --price-basis raw-close --provenance "PSX historical data portal; unadjusted closing prices"
```

The importer also accepts `split-adjusted` and `total-return-adjusted` price bases. State the adjustment methodology in `--provenance`. Raw prices do not account for dividends and may jump because of splits, bonus shares or rights issues. The KSE-100 benchmark needs to be sourced separately; match its price-return or total-return convention to the asset series. The FX helper requires independently sourced, dated PKR-per-USD rates.

## Excel dashboard

Every pipeline run also writes `research_dashboard.xlsx` in the output directory. Open it in Excel for editable charts of annual growth versus volatility, cumulative returns, drawdowns and indexed performance, plus a correlation heatmap, price and return tables, data quality and source notes. Values are Python-computed snapshots; rerun the pipeline to refresh them.

## Calculation notes

| Metric | Definition |
| --- | --- |
| Simple return | Current price / previous price − 1 |
| Log return | Natural logarithm of current price / previous price |
| Rebased performance | Price / initial price × 100 |
| Annualized volatility | Sample standard deviation of daily returns × √252 (configurable) |
| CAGR | (Last price / first price)^(365.25 / elapsed calendar days) − 1 |
| Maximum drawdown | Lowest value of price / running peak − 1 |

No missing price is forward-filled. Returns use adjacent observed rows and are missing if either price is unavailable. The first common valid date sets the base for indexed charts. Summary statistics use each asset's available history, so review date coverage before comparing them. A missing session across every asset is invisible without an exchange calendar; this matters for annualization and drawdown.

## Repository guide

| Path | Purpose |
| --- | --- |
| [`quantforge/`](quantforge/) | Data handling, return calculations and command-line research pipeline |
| [`notebooks/`](notebooks/) | Standalone market research notebook |
| [`examples/`](examples/) | Simulated US and PSX outputs |
| [`tests/`](tests/) | Numerical and pipeline regression tests |
| [`docs/return_validation.xlsx`](docs/return_validation.xlsx) | Excel cross-check of Python returns |
| [`docs/research_protocol.md`](docs/research_protocol.md) | Proposed cross-market study |
| [`docs/validation.md`](docs/validation.md) | Release checks and known limits |

## Research direction

The next milestone is verified historical data, including corporate actions, exchange calendars, a consistent benchmark and PKR/USD exchange rates. After that, I plan to study covariance and correlation, constrained portfolio optimization, tail risk, simulation and out-of-sample backtesting. No strategy or market-performance conclusion is claimed in this release.

## Sources and license

- [Yahoo Finance downloader documentation](https://ranaroussi.github.io/yfinance/reference/api/yfinance.download.html)
- [PSX historical data](https://dps.psx.com.pk/historical)
- [KSE-100 index information](https://www.psx.com.pk/psx/product-and-services/indices/kse-100-index)

The project code is released under the [MIT license](LICENSE). This does not grant redistribution rights to third-party market data. See [development notes](docs/validation.md) for the implementation and testing record. Educational research only.
