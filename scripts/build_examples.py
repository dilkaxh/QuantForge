"""Rebuild the simulated research examples and Excel reconciliation."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import xml.etree.ElementTree as ET

from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from quantforge.data import demo_prices
from quantforge.pipeline import run
from quantforge.returns import simple_returns


def build_workbook(path: Path) -> None:
    prices = demo_prices().iloc[:15].AAPL
    returns = simple_returns(prices.to_frame()).AAPL
    book = Workbook()
    book.properties.creator = "Dilkash Kumar"
    sheet = book.active
    sheet.title = "Return reconciliation"
    sheet.sheet_view.showGridLines = False
    sheet.merge_cells("A1:F1")
    sheet["A1"] = "QuantForge | Return reconciliation"
    sheet["A1"].font = Font(size=17, bold=True, color="FFFFFF")
    sheet["A1"].fill = PatternFill("solid", fgColor="18344A")
    sheet.row_dimensions[1].height = 32
    sheet.merge_cells("A2:F2")
    sheet["A2"] = "Dilkash Kumar | 15 simulated AAPL-labelled prices"
    sheet["A2"].font = Font(italic=True, color="B75B19")
    sheet.row_dimensions[2].height = 22
    sheet["A4"] = "Tolerance"
    sheet["B4"] = 1e-10
    sheet["B4"].number_format = "0.0E+00"
    sheet["B4"].font = Font(color="0000FF")
    sheet["B4"].comment = Comment("User-configurable numerical tolerance.", "QuantForge")
    sheet["D4"] = "Check"
    sheet["E4"] = '=IF(COUNTIF(F8:F21,"PASS")=14,"PASS","REVIEW")'
    sheet["E4"].font = Font(bold=True)
    headers = ["Date", "Synthetic price", "Excel return", "Python return", "Difference", "Status"]
    for col, label in enumerate(headers, 1):
        cell = sheet.cell(6, col, label)
        cell.fill = PatternFill("solid", fgColor="DCEAF1")
        cell.font = Font(bold=True, color="18344A")
        cell.alignment = Alignment(horizontal="center")
    cache = {"E4": "PASS"}
    for row, (date, price) in enumerate(prices.items(), 7):
        sheet.cell(row, 1, date.to_pydatetime()).number_format = "yyyy-mm-dd"
        cell = sheet.cell(row, 2, float(price))
        cell.font = Font(color="008000")
        cell.number_format = "0.000000"
        cell.comment = Comment('Seeded simulation: quantforge.data.demo_prices(market="us", seed=42). No external market source.', "QuantForge")
        if row > 7:
            sheet.cell(row, 3, f"=B{row}/B{row-1}-1")
            expected = float(returns.loc[date])
            cell = sheet.cell(row, 4, expected)
            cell.font = Font(color="008000")
            cell.comment = Comment("Python: quantforge.returns.simple_returns.", "QuantForge")
            sheet.cell(row, 5, f"=C{row}-D{row}")
            sheet.cell(row, 6, f'=IF(ABS(E{row})<=$B$4,"PASS","FAIL")')
            for col in (3, 4):
                sheet.cell(row, col).number_format = "0.000000%;[Red](0.000000%);-"
            sheet.cell(row, 5).number_format = "0.0E+00;[Red](0.0E+00);-"
            direct = float(price) / float(prices.iloc[row-8]) - 1
            difference = direct - expected
            assert abs(difference) <= 1e-10
            cache.update({f"C{row}": direct, f"E{row}": difference, f"F{row}": "PASS"})
        if row % 2 == 0:
            for col in range(1, 7):
                sheet.cell(row, col).fill = PatternFill("solid", fgColor="F3F7FA")
    for row, note in [(23, "First return is undefined. Green numbers are imported; black formulas recalculate."), (24, "Formula: current price / previous price - 1. PASS if absolute difference <= tolerance.")]:
        sheet.merge_cells(start_row=row, start_column=1, end_row=row, end_column=6)
        sheet.cell(row, 1, note).font = Font(italic=True, color="626E79")
    for col, width in enumerate([16, 19, 20, 20, 18, 14], 1):
        sheet.column_dimensions[get_column_letter(col)].width = width
    sheet.freeze_panes = "C7"
    sheet.print_options.horizontalCentered = True
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)

    # Store independently evaluated formula values while retaining Excel formulas.
    namespace = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    tag = lambda name: f"{{{namespace}}}{name}"
    with TemporaryDirectory(dir=path.parent) as directory:
        cached = Path(directory) / path.name
        with ZipFile(path) as source, ZipFile(cached, "w", ZIP_DEFLATED) as target:
            for item in source.infolist():
                data = source.read(item.filename)
                if item.filename == "xl/worksheets/sheet1.xml":
                    root = ET.fromstring(data)
                    for cell in root.iter(tag("c")):
                        coordinate = cell.attrib["r"]
                        if coordinate in cache:
                            value = cache[coordinate]
                            node = cell.find(tag("v"))
                            if node is None:
                                node = ET.SubElement(cell, tag("v"))
                            cell.set("t", "str" if isinstance(value, str) else "n")
                            node.text = str(value)
                    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                target.writestr(item, data)
        cached.replace(path)
    checked = load_workbook(path, data_only=True).active
    assert checked["E4"].value == "PASS"
    assert all(checked[f"F{row}"].value == "PASS" for row in range(8, 22))
    print("Excel: 14/14 return checks passed")


def main() -> None:
    for market in ("us", "psx"):
        run(demo_prices(market), Path("examples") / market, market=market,
            source="demo", price_basis="synthetic",
            provenance="Seeded simulation; no actual securities prices.")
    build_workbook(Path("docs/return_validation.xlsx"))


if __name__ == "__main__":
    main()
