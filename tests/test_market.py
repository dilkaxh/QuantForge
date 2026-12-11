import sys
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest
from quantforge.data import validate_prices, quality_report, demo_prices, load_csv, download_us
from quantforge.returns import simple_returns, log_returns, normalize, summary, convert_pkr_to_usd
from quantforge.pipeline import run


def panel(values):
    return pd.DataFrame({"A": values}, index=pd.date_range("2025-01-01", periods=len(values)))


def test_simple_returns():
    result = simple_returns(panel([100, 110, 99]))
    assert np.isnan(result.iloc[0, 0])
    np.testing.assert_allclose(result.iloc[1:, 0], [.1, -.1])


def test_log_returns():
    np.testing.assert_allclose(log_returns(panel([100, 110, 99])).iloc[1:, 0], np.log([1.1, .9]))


def test_no_fill():
    result = simple_returns(panel([100, np.nan, 110, 121]))
    assert result.iloc[:3, 0].isna().all()
    assert result.iloc[3, 0] == pytest.approx(.1)


@pytest.mark.parametrize("bad", [[100, 0], [100, -1], [100, np.inf], [100, np.nan]])
def test_invalid_prices(bad):
    with pytest.raises(ValueError):
        validate_prices(panel(bad))


def test_duplicate_dates():
    frame = panel([100, 101])
    frame.index = [frame.index[0], frame.index[0]]
    with pytest.raises(ValueError, match="duplicate"):
        validate_prices(frame)


def test_normalize_common_start():
    frame = panel([100, 110, 121]); frame["B"] = [np.nan, 50, 55]
    np.testing.assert_allclose(normalize(frame), [[100,100],[110,110]])


def test_drawdown_and_cumulative_return():
    stats = summary(panel([100, 125, 100, 110])).loc["A"]
    assert stats.max_drawdown == pytest.approx(-.2)
    assert stats.cumulative_return == pytest.approx(.1)
    assert stats.observations == 3


def test_quality_report():
    assert quality_report(panel([100, np.nan, 110])).loc["A", "missing"] == 1


def test_fx_conversion():
    prices = panel([280, 300, 310]); fx = pd.Series([280, 300], index=prices.index[:2])
    result = convert_pkr_to_usd(prices, fx)
    np.testing.assert_allclose(result.iloc[:2, 0], [1, 1])
    assert np.isnan(result.iloc[2, 0])


def test_csv_bounds(tmp_path):
    path = tmp_path / "prices.csv"
    panel([100, 105, 110, 120]).rename_axis("Date").to_csv(path)
    result = load_csv(path, start="2025-01-02", end="2025-01-04")
    assert result.A.tolist() == [105, 110]


def test_csv_duplicate_header(tmp_path):
    path = tmp_path / "bad.csv"; path.write_text("Date,A,A\n2025-01-01,1,2\n")
    with pytest.raises(ValueError, match="Duplicate"):
        load_csv(path)


def test_yahoo_multiindex_mock(monkeypatch):
    raw = pd.concat({"Close": panel([100, 101])}, axis=1)
    def fake(*args, **kwargs):
        assert kwargs["auto_adjust"] is True
        assert kwargs["multi_level_index"] is True
        return raw
    monkeypatch.setitem(sys.modules, "yfinance", SimpleNamespace(download=fake))
    assert download_us(["A"]).A.tolist() == [100, 101]
    with pytest.raises(ValueError, match="missing tickers"):
        download_us(["A", "B"])


@pytest.mark.parametrize("market", ["us", "psx"])
def test_demo_pipeline(market, tmp_path):
    prices = demo_prices(market, periods=20)
    pd.testing.assert_frame_equal(prices, demo_prices(market, periods=20))
    run(prices, tmp_path, market=market, source="demo", price_basis="synthetic", provenance="test")
    assert (tmp_path / "normalized_performance.png").stat().st_size > 0
    assert (tmp_path / "daily_returns.csv").exists()
    assert '"synthetic": true' in (tmp_path / "metadata.json").read_text()


def test_pipeline_exports_sorted_prices(tmp_path):
    prices = panel([100, 110, 121]).iloc[::-1]
    result = run(
        prices, tmp_path, market="us", source="demo",
        price_basis="synthetic", provenance="simulation",
    )
    assert result["market_prices"].index.is_monotonic_increasing
    exported = pd.read_csv(tmp_path / "market_prices.csv")
    assert exported.A.tolist() == [100, 110, 121]


def test_missing_csv_date(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("Day,A\n2025-01-01,100\n2025-01-02,101\n")
    with pytest.raises(ValueError, match="Date column"):
        load_csv(path)


def test_reject_numeric_price_index():
    with pytest.raises(ValueError, match="date index"):
        validate_prices(pd.DataFrame({"A": [100, 101]}))


def test_fx_timezone_alignment():
    prices = panel([280, 300])
    rates = pd.Series([280, 300], index=prices.index.tz_localize("Asia/Karachi"))
    np.testing.assert_allclose(convert_pkr_to_usd(prices, rates).A, [1, 1])


def test_nonfinite_annualization():
    with pytest.raises(ValueError, match="positive and finite"):
        summary(panel([100, 101]), annual_periods=np.nan)


def test_demo_provenance_guard(tmp_path):
    with pytest.raises(ValueError, match="synthetic"):
        run(panel([100, 101]), tmp_path, market="us", source="demo",
            price_basis="raw-close", provenance="simulation")


def test_excel_dashboard(tmp_path):
    from openpyxl import load_workbook
    data = run(demo_prices("us", periods=20), tmp_path, market="us", source="demo", price_basis="synthetic", provenance="test")
    book = load_workbook(tmp_path / "research_dashboard.xlsx")
    assert len(book["Dashboard"]._charts) == 4
    assert book["Dashboard"]["F6"].value == pytest.approx(data["summary_statistics"].iloc[0]["cagr"])
    assert book["Correlation"]["B5"].value == pytest.approx(1)
    assert "SIMULATED" in book["Dashboard"]["A2"].value
    assert len(book.sheetnames) == 8
    book.close()
