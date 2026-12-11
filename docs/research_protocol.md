# Comparing US and Pakistani equities

**Research proposal | Dilkash Kumar**

## Research question

How do volatility, drawdowns and diversification characteristics differ between the two markets after aligning currency, sample period and return definitions? The proposed study begins with descriptive statistics. It makes no claim about market differences until historical data has been acquired and checked.

## Study design

The initial window is January 2020 through December 2025. Before inspecting the results, fix the security-selection rule, inclusion criteria, benchmarks and currency convention. The demo universe is illustrative; a study of the entire market would need a universe defined at the time of observation, including delisted securities where appropriate.

| Input | Requirement |
| --- | --- |
| US prices | Documented corporate-action adjustments and source dates |
| PSX prices | Dividends, splits, bonus issues and rights accounted for consistently |
| Benchmarks | Comparable price-return or total-return series |
| Calendars | Actual trading sessions for each exchange, including holidays |
| FX | Dated PKR-per-USD rates with documented observation times |

The [PSX portal](https://dps.psx.com.pk/historical), [KSE-100 index information](https://www.psx.com.pk/psx/product-and-services/indices/kse-100-index) and [Yahoo Finance interface](https://ranaroussi.github.io/yfinance/reference/api/yfinance.download.html) are starting points, not evidence that the required data has already been obtained.

## Method

1. Record retrieval dates, source links, currency, corporate-action methodology and ticker history. Reconcile missing sessions against each exchange calendar and investigate stale or unusual prices.
2. Calculate simple returns as `P[t] / P[t-1] - 1` and log returns as `ln(P[t] / P[t-1])`. Leave the first return and intervals with missing prices undefined. Do not fill price gaps before computing returns.
3. Measure cumulative return, CAGR, annualized volatility and observed maximum drawdown. Report coverage dates and the annualization convention. Local-currency and USD results should be distinguished.
4. Align daily observations carefully. Different market closing times may create artificial lead-lag relationships; same-date FX conversion alone does not solve that problem. Evaluate cross-market dependence only after this alignment is validated.
5. Compare alternative periods and universes. Report sampling uncertainty before drawing statistical conclusions. For any predictive work, reserve an out-of-sample period and incorporate costs, survivorship and look-ahead controls.

## Validation

The Excel workbook reconciles 14 simple returns from a generated 15-date sample against Python. The US and PSX examples demonstrate the mechanics only. Calendar validation, corporate-action checks and actual exchange rates remain prerequisites for empirical analysis.
