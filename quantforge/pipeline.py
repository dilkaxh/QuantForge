"""Run the market-data workflow and export a reproducible research snapshot."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from . import __author__, __version__
from .data import UNIVERSES, demo_prices, download_us, load_csv, quality_report, validate_prices
from .dashboard import write_dashboard
from .returns import log_returns, normalize, simple_returns, summary


def run(
    prices: pd.DataFrame,
    output: str | Path,
    *,
    market: str,
    source: str,
    price_basis: str,
    provenance: str,
    annual_periods: int = 252,
) -> dict[str, pd.DataFrame]:
    """Validate, calculate and export one market's research outputs."""
    if market not in UNIVERSES or source not in {"demo", "yahoo", "csv"}:
        raise ValueError("Unsupported market or source.")
    if (source == "demo") != (price_basis == "synthetic"):
        raise ValueError("Demo data must be identified as synthetic.")
    if not provenance.strip():
        raise ValueError("Record the source of the prices.")

    prices = validate_prices(prices)
    indexed = normalize(prices)
    datasets = {
        "market_prices": prices,
        "daily_returns": simple_returns(prices),
        "log_returns": log_returns(prices),
        "normalized_performance": indexed,
        "quality_report": quality_report(prices),
        "summary_statistics": summary(prices, annual_periods),
    }
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    for name, frame in datasets.items():
        frame.to_csv(output / f"{name}.csv")

    market_name = "US assets" if market == "us" else "PSX equities"
    detail = "Simulated prices (not market data)" if source == "demo" else price_basis
    fig, ax = plt.subplots(figsize=(10.5, 5.5))
    indexed.plot(ax=ax, linewidth=1.6)
    ax.set(xlabel="Date", ylabel="Indexed value (base = 100)")
    ax.grid(axis="y", alpha=0.22)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(ncol=5, loc="upper left", bbox_to_anchor=(0, 1.02), frameon=False)
    fig.text(0.09, 0.96, f"{market_name} | Indexed performance", fontsize=16, weight="bold")
    fig.text(0.09, 0.91, detail, fontsize=10, color="#555555")
    fig.text(0.09, 0.025, f"QuantForge / {__author__}", fontsize=9, color="#555555")
    fig.subplots_adjust(left=0.10, right=0.97, top=0.80, bottom=0.16)
    fig.savefig(output / "normalized_performance.png", dpi=150)
    plt.close(fig)

    metadata = {
        "project": "QuantForge",
        "version": __version__,
        "creator": __author__,
        "market": market,
        "source": source,
        "price_basis": price_basis,
        "provenance": provenance,
        "annual_periods_assumed": annual_periods,
        "synthetic": source == "demo",
        "currency": None if source == "demo" else ("USD" if market == "us" else "PKR"),
        "start_observed": str(prices.index.min().date()),
        "end_observed": str(prices.index.max().date()),
        "assets": list(prices.columns),
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "limitations": [
            "No exchange-calendar validation of omitted dates.",
            "Illustrative asset selection; no inference of future returns.",
            "Cross-market comparisons require matching return definitions and FX.",
        ],
    }
    (output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    write_dashboard(output / "research_dashboard.xlsx", datasets, metadata)
    return datasets


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--market", choices=UNIVERSES, default="us")
    parser.add_argument("--source", choices=["demo", "yahoo", "csv"], default="demo")
    parser.add_argument("--tickers", nargs="+")
    parser.add_argument("--start", default="2020-01-01", help="Inclusive start date")
    parser.add_argument("--end", default="2026-01-01", help="Exclusive end date")
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--price-basis", choices=["raw-close", "split-adjusted", "total-return-adjusted"])
    parser.add_argument("--provenance", help="Source URL/provider and adjustment notes for CSV")
    parser.add_argument("--annual-periods", type=int, default=252)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    if pd.Timestamp(args.start) >= pd.Timestamp(args.end):
        parser.error("--start must be earlier than --end")
    if args.annual_periods <= 0:
        parser.error("--annual-periods must be positive")

    if args.source == "demo":
        if args.tickers:
            parser.error("Demo uses the built-in market universe.")
        prices = demo_prices(args.market)
        basis = "synthetic"
        provenance = "Seeded simulation; no actual securities prices."
    elif args.source == "yahoo":
        if args.market != "us":
            parser.error("Use --source csv for PSX; Yahoo PSX coverage is not assumed.")
        prices = download_us(args.tickers or UNIVERSES["us"], args.start, args.end)
        basis = "provider-adjusted-close"
        provenance = "Yahoo Finance via yfinance, auto_adjust=True"
    else:
        if not args.csv or not args.price_basis or not args.provenance:
            parser.error("CSV requires --csv, --price-basis and --provenance.")
        prices = load_csv(args.csv, args.tickers, args.start, args.end)
        basis, provenance = args.price_basis, args.provenance

    output = args.output or Path("outputs") / args.market / args.source
    run(
        prices,
        output,
        market=args.market,
        source=args.source,
        price_basis=basis,
        provenance=provenance,
        annual_periods=args.annual_periods,
    )
    print(f"Exported {len(prices)} rows for {len(prices.columns)} assets to {output}")
    if args.source == "demo":
        print("Simulated prices only; not actual market observations.")


if __name__ == "__main__":
    main()
