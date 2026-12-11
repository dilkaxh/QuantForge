"""Load daily market prices and check their coverage."""

from __future__ import annotations

import csv
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd

UNIVERSES = {
    "us": ["AAPL", "MSFT", "NVDA", "SPY", "GLD"],
    "psx": ["MEBL", "UBL", "OGDC", "HUBC", "LUCK"],
}


def validate_prices(prices: pd.DataFrame) -> pd.DataFrame:
    """Return a sorted daily price panel without filling missing prices."""
    if prices.empty:
        raise ValueError("No price observations were returned.")
    if prices.columns.duplicated().any():
        raise ValueError("Duplicate asset names are not allowed.")
    if isinstance(prices.index, pd.RangeIndex) or pd.api.types.is_numeric_dtype(prices.index):
        raise ValueError("Price observations require a date index.")

    clean = prices.copy()
    dates = pd.DatetimeIndex(pd.to_datetime(clean.index, errors="raise"))
    if dates.tz is not None:
        dates = dates.tz_localize(None)
    clean.index = dates.normalize()
    if clean.index.hasnans or clean.index.duplicated().any():
        raise ValueError("Missing or duplicate trading dates.")

    clean = clean.sort_index().apply(pd.to_numeric, errors="raise")
    clean.index.name = "Date"
    if np.isinf(clean.to_numpy(dtype=float)).any() or (clean <= 0).any().any():
        raise ValueError("Prices must be positive and finite when observed.")
    if (clean.count() < 2).any():
        raise ValueError("Each asset must have at least two valid prices.")
    return clean


def load_csv(
    path: str | Path,
    tickers: Sequence[str] | None = None,
    start: str | None = None,
    end: str | None = None,
) -> pd.DataFrame:
    """Read a wide CSV with a Date column; the end date is exclusive."""
    with open(path, encoding="utf-8-sig", newline="") as file:
        headers = next(csv.reader(file), [])
    if "Date" not in headers:
        raise ValueError("CSV requires a Date column.")
    if len(headers) != len(set(headers)):
        raise ValueError("Duplicate CSV column names.")
    if start and end and pd.Timestamp(start) >= pd.Timestamp(end):
        raise ValueError("start must be earlier than end.")

    frame = pd.read_csv(path, parse_dates=["Date"]).set_index("Date")
    frame = validate_prices(frame)
    if tickers is not None:
        missing = set(tickers) - set(frame.columns)
        if missing:
            raise ValueError(f"CSV missing tickers: {sorted(missing)}")
        frame = frame[list(tickers)]
    if start:
        frame = frame.loc[frame.index >= pd.Timestamp(start)]
    if end:
        frame = frame.loc[frame.index < pd.Timestamp(end)]
    return validate_prices(frame)


def download_us(
    tickers: Sequence[str], start: str = "2020-01-01", end: str = "2026-01-01"
) -> pd.DataFrame:
    """Fetch provider-adjusted daily closing prices from Yahoo Finance."""
    import yfinance as yf

    if not tickers or len(set(tickers)) != len(tickers):
        raise ValueError("Provide unique ticker symbols.")
    if pd.Timestamp(start) >= pd.Timestamp(end):
        raise ValueError("start must be earlier than end.")

    raw = yf.download(
        list(tickers),
        start=start,
        end=end,
        interval="1d",
        auto_adjust=True,
        group_by="column",
        multi_level_index=True,
        progress=False,
        threads=False,
        timeout=15,
    )
    if raw is None or raw.empty or "Close" not in raw.columns.get_level_values(0):
        raise ValueError("Yahoo Finance returned no closing prices.")
    close = raw["Close"]
    if isinstance(close, pd.Series):
        close = close.to_frame(tickers[0])
    missing = set(tickers) - set(close.columns)
    if missing:
        raise ValueError(f"Yahoo download missing tickers: {sorted(missing)}")
    return validate_prices(close[list(tickers)])


def quality_report(prices: pd.DataFrame) -> pd.DataFrame:
    """Summarize the observed and missing dates for each asset."""
    prices = validate_prices(prices)
    return pd.DataFrame(
        {
            "observed": prices.count(),
            "missing": prices.isna().sum(),
            "missing_pct": prices.isna().mean() * 100,
            "first_date": [prices[c].first_valid_index().date() for c in prices],
            "last_date": [prices[c].last_valid_index().date() for c in prices],
        }
    ).rename_axis("asset")


def demo_prices(market: str = "us", seed: int = 42, periods: int = 260) -> pd.DataFrame:
    """Generate correlated artificial price paths for offline testing."""
    if market not in UNIVERSES or periods < 3:
        raise ValueError("Unknown market or fewer than three periods.")
    assets = UNIVERSES[market]
    rng = np.random.default_rng(seed + (100 if market == "psx" else 0))
    common_shock = rng.normal(0, 0.008, size=(periods - 1, 1))
    asset_shocks = rng.normal(0, 0.012, size=(periods - 1, len(assets)))
    log_changes = 0.00025 + common_shock + asset_shocks
    levels = np.vstack([np.ones(len(assets)), np.exp(np.cumsum(log_changes, axis=0))])

    # Weekdays are sufficient for the simulation, not for exchange-calendar research.
    dates = pd.bdate_range("2025-01-02", periods=periods, name="Date")
    return pd.DataFrame(levels * 100, index=dates, columns=assets)
