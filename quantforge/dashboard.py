"""Write a portable Excel research snapshot with editable native charts."""

from pathlib import Path
import math

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.axis import DateAxis
from openpyxl.comments import Comment
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

NAVY = "18344A"
TEAL = "087E83"
INK = "203447"
MUTED = "627385"
PALE = "EDF4F7"
GREEN = "008000"
ORANGE = "A95118"
PALETTE = ["087E83", "315D9A", "B96C32", "755AA6", "597D48", "B94D68"]
PERCENT = '0.0%;[Red](0.0%);"-"'
DECIMAL = '0.00;[Red](0.00);"-"'
METRICS = [
    ("Asset", None),
    ("Return observations", "0"),
    ("Mean daily return", '0.000%;[Red](0.000%);"-"'),
    ("Annualized volatility", PERCENT),
    ("Total return", PERCENT),
    ("Annual growth (CAGR)", PERCENT),
    ("Max drawdown", PERCENT),
]


def _value(value):
    if pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def _cell(sheet, row, column, value):
    cell = sheet.cell(row, column, _value(value))
    if isinstance(cell.value, str):
        cell.data_type = "s"
    return cell


def _banner(sheet, title, subtitle, end_col):
    sheet.sheet_view.showGridLines = False
    for row, text, color, size in [(1, title, NAVY, 19), (2, subtitle, PALE, 11)]:
        sheet.merge_cells(start_row=row, start_column=1, end_row=row, end_column=end_col)
        cell = _cell(sheet, row, 1, text)
        cell.fill = PatternFill("solid", fgColor=color)
        cell.font = Font(name="Calibri", size=size, bold=row == 1,
                         color="FFFFFF" if row == 1 else INK)
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        sheet.row_dimensions[row].height = 34 if row == 1 else 32


def _table(sheet, frame, row, index_label, formats=None, source=None, widths=True):
    headers = [index_label] + list(frame.columns)
    for col, name in enumerate(headers, 1):
        cell = _cell(sheet, row, col, str(name))
        cell.fill = PatternFill("solid", fgColor=TEAL)
        cell.font = Font(color="FFFFFF", bold=True)
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        if widths:
            sheet.column_dimensions[get_column_letter(col)].width = max(16, min(25, len(str(name)) + 3))
        if source and col > 1:
            cell.comment = Comment(source, "QuantForge")
    sheet.row_dimensions[row].height = 32
    for pos, (idx, values) in enumerate(frame.iterrows(), row + 1):
        for col, value in enumerate([idx, *values], 1):
            cell = _cell(sheet, pos, col, value)
            cell.font = Font(color=GREEN if source and col > 1 else INK, size=11)
            if pos % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=PALE)
            if col == 1 and isinstance(idx, pd.Timestamp):
                cell.number_format = "yyyy-mm-dd"
            elif col > 1 and formats:
                cell.number_format = formats[col - 2] if isinstance(formats, list) else formats
    return row + len(frame)


def _series_colors(chart, colors):
    for i, series in enumerate(chart.series):
        color = colors[i % len(colors)]
        if isinstance(chart, LineChart):
            series.graphicalProperties.line.solidFill = color
            series.graphicalProperties.line.width = 24000
        else:
            series.graphicalProperties.solidFill = color
            series.graphicalProperties.line.noFill = True


def _bars(sheet, row, end, cols, title, axis_title, anchor, colors):
    chart = BarChart()
    chart.type = "col"
    chart.grouping = "clustered"
    chart.overlap = 0
    chart.title = title
    chart.y_axis.title = axis_title
    chart.y_axis.numFmt = "0%"
    chart.x_axis.title = "Asset"
    chart.width = 19
    chart.height = 10
    chart.legend.position = "b"
    for col in cols:
        chart.add_data(Reference(sheet, min_col=col, min_row=row, max_row=end),
                       titles_from_data=True)
    chart.set_categories(Reference(sheet, min_col=1, min_row=row + 1, max_row=end))
    _series_colors(chart, colors)
    sheet.add_chart(chart, anchor)


def write_dashboard(path: Path, datasets: dict[str, pd.DataFrame], metadata: dict) -> None:
    """Export a snapshot of pipeline values; missing observations stay blank."""
    book = Workbook()
    book.properties.creator = "Dilkash Kumar"
    book.properties.title = "QuantForge | Market research dashboard"
    dashboard = book.active
    dashboard.title = "Dashboard"
    prices = datasets["market_prices"]
    daily = datasets["daily_returns"]
    indexed = datasets["normalized_performance"]
    stats = datasets["summary_statistics"].copy()
    stats.columns = [name for name, _ in METRICS[1:]]
    source = str(metadata["provenance"])
    if metadata["source"] == "yahoo":
        source += " | https://finance.yahoo.com/ | https://ranaroussi.github.io/yfinance/"
    warning = "SIMULATED DATA - not historical prices" if metadata["synthetic"] else "Historical data snapshot - not a forecast"
    span = f'{metadata["start_observed"]} to {metadata["end_observed"]}'
    _banner(dashboard, f'QuantForge | {metadata["market"].upper()} research dashboard',
            f'{warning} | {span} | Created by Dilkash Kumar', 18)
    for col in range(1, 19):
        dashboard.column_dimensions[get_column_letter(col)].width = 13
    dashboard.merge_cells("A4:R4")
    _cell(dashboard, 4, 1, "RISK & RETURN  /  all figures are historical or simulated snapshot values")
    dashboard["A4"].font = Font(bold=True, color=TEAL, size=12)
    dashboard.row_dimensions[4].height = 22
    for col in range(1, 8):
        dashboard.column_dimensions[get_column_letter(col)].width = 19
    end = _table(dashboard, stats, 5, "Asset",
                 [fmt for _, fmt in METRICS[1:]], widths=False)
    dashboard.freeze_panes = "B6"

    note_row = end + 2
    for offset, note in enumerate([
        f'Volatility: sample daily standard deviation x sqrt({metadata["annual_periods_assumed"]}). CAGR uses elapsed calendar days.',
        "Maximum drawdown is the largest observed peak-to-trough decline. Missing observations remain blank.",
        "Compare date coverage before comparing assets. Open Notes for source and methodology."
    ]):
        row = note_row + offset
        dashboard.merge_cells(start_row=row, start_column=1, end_row=row, end_column=18)
        _cell(dashboard, row, 1, note).font = Font(color=MUTED, italic=True, size=10)
        dashboard.row_dimensions[row].height = 19
    chart_row = note_row + 4
    _bars(dashboard, 5, end, [6, 4], "Annual growth vs volatility", "Annualized (%)",
          f"A{chart_row}", [TEAL, "B96C32"])
    _bars(dashboard, 5, end, [5], "Cumulative return", "Return (%)",
          f"J{chart_row}", ["315D9A"])
    _bars(dashboard, 5, end, [7], "Maximum drawdown", "Peak-to-trough (%)",
          f"J{chart_row + 23}", ["B94D68"])

    for key, title, fmt, raw in [
        ("normalized_performance", "Performance", DECIMAL, False),
        ("market_prices", "Prices", DECIMAL, True),
        ("daily_returns", "Daily returns", PERCENT, False),
        ("log_returns", "Log returns", PERCENT, False),
        ("quality_report", "Data quality", None, False),
    ]:
        frame = datasets[key]
        sheet = book.create_sheet(title)
        _banner(sheet, title, f"{warning} | {span}", max(5, len(frame.columns) + 1))
        if key == "quality_report":
            fmt = ["0", "0", '0.00"%"', "yyyy-mm-dd", "yyyy-mm-dd"]
        last = _table(sheet, frame, 4, "Asset" if key == "quality_report" else "Date",
                      fmt, source if raw else None)
        sheet.freeze_panes = "B5"
        sheet.auto_filter.ref = f"A4:{get_column_letter(len(frame.columns) + 1)}{last}"

    perf = book["Performance"]
    chart = LineChart()
    chart.title = "Indexed performance (base = 100)"
    chart.y_axis.title = "Indexed value"
    chart.x_axis = DateAxis(crossAx=100)
    chart.y_axis.crossAx = 500
    chart.x_axis.number_format = "mmm yy"
    chart.x_axis.title = "Date"
    chart.display_blanks = "gap"
    chart.width = 19
    chart.height = 10
    chart.legend.position = "b"
    chart.add_data(Reference(perf, min_col=2, max_col=len(indexed.columns) + 1,
                             min_row=4, max_row=4 + len(indexed)), titles_from_data=True)
    chart.set_categories(Reference(perf, min_col=1, min_row=5, max_row=4 + len(indexed)))
    _series_colors(chart, PALETTE)
    dashboard.add_chart(chart, f"A{chart_row + 23}")

    corr = daily.corr(min_periods=2)
    sheet = book.create_sheet("Correlation")
    _banner(sheet, "Daily-return correlation", "Pearson correlation | pairwise valid observations; blank if undefined",
            max(5, len(corr.columns) + 1))
    last = _table(sheet, corr, 4, "Asset", DECIMAL)
    sheet.conditional_formatting.add(
        f"B5:{get_column_letter(len(corr.columns) + 1)}{last}",
        ColorScaleRule(start_type="num", start_value=-1, start_color="D88B83",
                       mid_type="num", mid_value=0, mid_color="FFFFFF",
                       end_type="num", end_value=1, end_color="6EB5A9"))
    sheet.freeze_panes = "B5"
    valid = daily.notna().astype("int64")
    _table(sheet, valid.T.dot(valid), last + 3, "Paired observations", "0")

    notes = book.create_sheet("Notes")
    _banner(notes, "Research notes", "Source, scope and interpretation | Created by Dilkash Kumar", 5)
    notes.column_dimensions["A"].width = 29
    for col in "BCDE":
        notes.column_dimensions[col].width = 23
    entries = [
        ("Source", source),
        ("Price basis", metadata["price_basis"]),
        ("Currency", metadata["currency"] or "Not applicable (simulation)"),
        ("Observed dates", span),
        ("Annualization", f'{metadata["annual_periods_assumed"]} assumed trading sessions per year'),
        ("Return basis", "Simple adjacent-row changes; no forward fill. Log returns use natural logarithms."),
        ("Correlation", "Pearson correlation of daily simple returns, pairwise complete observations."),
        ("Performance", "Prices rebased on the first common valid date. Summary statistics use each asset's available history."),
        ("Data limitations", " ".join(metadata["limitations"])),
        ("Workbook design", "Python-computed snapshot with editable native Excel charts. Rerun the pipeline to refresh calculations."),
        ("Generated UTC", metadata["generated_utc"]),
        ("Version", metadata["version"]),
    ]
    for row, (label, value) in enumerate(entries, 4):
        _cell(notes, row, 1, label).font = Font(bold=True, color=TEAL)
        notes.merge_cells(start_row=row, start_column=2, end_row=row, end_column=5)
        cell = _cell(notes, row, 2, value)
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        cell.font = Font(color=ORANGE if label == "Data limitations" else INK)
        notes.row_dimensions[row].height = 56 if label in {"Source", "Data limitations"} else 36
    book.save(path)
