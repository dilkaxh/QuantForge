"""Return transformations and descriptive risk statistics."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .data import validate_prices


def simple_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Calculate adjacent-row percentage changes without filling gaps."""
    return validate_prices(prices).pct_change(fill_method=None)


def log_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Calculate differences in natural log prices."""
    return np.log(validate_prices(prices)).diff()


def normalize(prices: pd.DataFrame, base: float = 100.0) -> pd.DataFrame:
    """Rebase assets on their first common valid date; preserve later gaps."""
    clean = validate_prices(prices)
    if not np.isfinite(base) or base <= 0:
        raise ValueError("base must be finite and positive.")
    complete = clean.dropna(how="any")
    if complete.empty:
        raise ValueError("No common starting date across assets.")
    first = complete.index[0]
    return clean.loc[first:].div(clean.loc[first]).mul(base)


def summary(prices: pd.DataFrame, annual_periods: int = 252) -> pd.DataFrame:
    """Summarize each asset over its own observed date range.

    Annualization assumes adjacent rows are trading sessions. Drawdown is based
    on observed prices and may miss troughs during unobserved sessions.
    """
    if not np.isfinite(annual_periods) or annual_periods <= 0:
        raise ValueError("annual_periods must be positive and finite.")
    prices = validate_prices(prices)
    returns = simple_returns(prices)
    rows = {}
    for ticker in prices:
        observed = prices[ticker].dropna()
        daily = returns[ticker].dropna()
        elapsed_years = (observed.index[-1] - observed.index[0]).days / 365.25
        growth = observed.iloc[-1] / observed.iloc[0]
        drawdown = observed / observed.cummax() - 1
        # Fewer than two valid return intervals cannot support sample volatility.
        rows[ticker] = {
            "observations": len(daily),
            "mean_daily_return": daily.mean(),
            "annualized_volatility": daily.std(ddof=1) * np.sqrt(annual_periods),
            "cumulative_return": growth - 1,
            "cagr": growth ** (1 / elapsed_years) - 1,
            "max_drawdown": drawdown.min(),
        }
    return pd.DataFrame.from_dict(rows, orient="index").rename_axis("asset")


def convert_pkr_to_usd(prices: pd.DataFrame, pkr_per_usd: pd.Series) -> pd.DataFrame:
    """Divide PKR prices by same-date PKR/USD rates; do not impute FX."""
    prices = validate_prices(prices)
    fx = pkr_per_usd.copy()
    if pd.api.types.is_numeric_dtype(fx.index):
        raise ValueError("FX observations require a date index.")
    dates = pd.DatetimeIndex(pd.to_datetime(fx.index, errors="raise"))
    if dates.tz is not None:
        dates = dates.tz_localize(None)
    fx.index = dates.normalize()
    if fx.index.duplicated().any() or fx.index.hasnans:
        raise ValueError("Invalid FX date index.")
    fx = pd.to_numeric(fx, errors="raise")
    if (fx <= 0).any() or np.isinf(fx.to_numpy(dtype=float)).any():
        raise ValueError("FX must be positive and finite where available.")
    return prices.div(fx.reindex(prices.index), axis=0)
