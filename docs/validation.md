# Release validation

QuantForge 0.1.1 | 11 December 2026

## Checks completed

| Check | Result |
| --- | --- |
| Python unit and pipeline tests | 23 passed locally |
| US and PSX simulation runs | 260 observations, five series per market |
| Standalone notebook | All 18 cells executed; saved chart inspected |
| Excel return reconciliation | 14 of 14 checks within the 1e-10 tolerance |

The Excel formulas were independently checked against the revised Python example. The workbook retained its original formulas and cached results; its recalculated rendering was also inspected. The tests cover invalid prices, missing observations, date ordering, normalization, returns, drawdown, FX alignment, CSV validation, the mocked Yahoo download and the export pipeline.

## Limits

The repository uses generated price paths for its committed examples. Live Yahoo retrieval has not been verified: `yfinance` and the live data connection were unavailable in the build environment. The PSX importer was tested on local CSVs; adjusted PSX prices, exchange calendars and FX observations have not been obtained. GitHub Actions is configured but has not run remotely. The remaining research modules are not part of this release.

## Development record

Project creator: Dilkash Kumar. The initial implementation and release refinement were developed with AI assistance. This is a personal learning and research project; the code and methodology should be understood and independently reviewed before using the results in empirical work.
