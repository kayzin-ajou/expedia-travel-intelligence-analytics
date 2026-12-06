from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import LineChart, BarChart, Reference
from openpyxl.utils import get_column_letter
import math
import re

BASE = Path.cwd()

SOURCE = (
    BASE / "reports/excel/"
    "Expedia_Business_Analytics_Report.xlsx"
)

OUTPUT = (
    BASE / "reports/excel/"
    "Expedia_Business_Analytics_Report_FIXED.xlsx"
)

if not SOURCE.exists():
    raise SystemExit("ERROR: Original Excel file not found.")

print("========== CHECK ORIGINAL WORKBOOK ==========")

with ZipFile(SOURCE) as z:
    bad = z.testzip()

    if bad:
        raise SystemExit(f"Corrupt ZIP entry: {bad}")

    for name in z.namelist():
        if name.endswith((".xml", ".rels")):
            ElementTree.fromstring(z.read(name))

print("Original ZIP and XML: PASS")

print("========== REBUILD WORKBOOK ==========")

old = load_workbook(
    SOURCE,
    read_only=True,
    data_only=True
)

wb = Workbook()
wb.remove(wb.active)

navy = "17365D"
blue = "4472C4"
light = "D9EAF7"
grey = "F2F4F7"
white = "FFFFFF"

for old_ws in old.worksheets:

    ws = wb.create_sheet(old_ws.title)

    for row_num, row in enumerate(
        old_ws.iter_rows(values_only=True), 1
    ):

        for col_num, value in enumerate(row, 1):

            if isinstance(value, float):
                if not math.isfinite(value):
                    value = None

            if isinstance(value, str):
                value = re.sub(
                    r"[\x00-\x08\x0B\x0C\x0E-\x1F]",
                    "",
                    value
                )

            if isinstance(value, (list, dict, tuple)):
                value = str(value)

            cell = ws.cell(row_num, col_num, value)

            if row_num == 1:
                cell.font = Font(
                    bold=True, size=17, color=white
                )
                cell.fill = PatternFill(
                    "solid", fgColor=navy
                )

            elif row_num == 4:
                cell.font = Font(
                    bold=True, color=white
                )
                cell.fill = PatternFill(
                    "solid", fgColor=blue
                )

            elif row_num > 4 and row_num % 2 == 0:
                cell.fill = PatternFill(
                    "solid", fgColor=grey
                )

            cell.alignment = Alignment(
                vertical="center",
                wrap_text=False
            )

    ws.freeze_panes = "A5"
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 90

    if ws.max_row >= 4 and ws.max_column >= 1:
        ws.auto_filter.ref = (
            f"A4:{get_column_letter(ws.max_column)}"
            f"{ws.max_row}"
        )

    for col in range(1, ws.max_column + 1):
        ws.column_dimensions[
            get_column_letter(col)
        ].width = 17

    print(f"PASS: {ws.title}")

old.close()

# Recreate dashboard charts using safe standard charts.

def add_chart(sheet_name, category, metrics, anchor, title, kind):

    if sheet_name not in wb.sheetnames:
        return

    source = wb[sheet_name]
    dashboard = wb["Executive Dashboard"]

    headers = {
        source.cell(4, c).value: c
        for c in range(1, source.max_column + 1)
    }

    if category not in headers:
        return

    valid = [
        headers[m] for m in metrics
        if m in headers
    ]

    if not valid or source.max_row < 5:
        return

    chart = BarChart() if kind == "bar" else LineChart()

    for col in valid:
        chart.add_data(
            Reference(
                source,
                min_col=col,
                min_row=4,
                max_row=source.max_row
            ),
            titles_from_data=True
        )

    chart.set_categories(
        Reference(
            source,
            min_col=headers[category],
            min_row=5,
            max_row=source.max_row
        )
    )

    chart.title = title
    chart.height = 7.5
    chart.width = 14
    chart.legend.position = "b"

    dashboard.add_chart(chart, anchor)

if "Executive Dashboard" in wb.sheetnames:

    add_chart(
        "Search Position",
        "search_position",
        ["ctr_pct", "booking_rate_pct"],
        "A17",
        "Search Position Performance",
        "line"
    )

    add_chart(
        "Search Pricing",
        "price_decile",
        ["booking_rate_pct"],
        "G17",
        "Booking by Price Decile",
        "bar"
    )

    add_chart(
        "Recommendation Trends",
        "activity_month",
        ["booking_event_share_pct"],
        "A33",
        "Recommendation Trends",
        "line"
    )

    add_chart(
        "ML Evaluation",
        "target",
        ["roc_auc", "average_precision"],
        "G33",
        "Model Performance",
        "bar"
    )

wb.properties.title = "Expedia Business Analytics Report"
wb.properties.creator = "Data Analytics Portfolio"

wb.save(OUTPUT)

print("\n========== VALIDATE NEW WORKBOOK ==========")

with ZipFile(OUTPUT) as z:
    if z.testzip():
        raise SystemExit("ERROR: New workbook ZIP validation failed.")

    for name in z.namelist():
        if name.endswith((".xml", ".rels")):
            ElementTree.fromstring(z.read(name))

check = load_workbook(OUTPUT, read_only=True)

print("Worksheets:", len(check.sheetnames))
print("Dashboard:", "Executive Dashboard" in check.sheetnames)
print("Methodology:", "Methodology" in check.sheetnames)

if len(check.sheetnames) < 10:
    raise SystemExit("ERROR: Missing worksheets.")

check.close()

print("\nSUCCESS: EXCEL WORKBOOK REBUILT")
print("File:", OUTPUT)
print("Size:", round(OUTPUT.stat().st_size / 1024, 2), "KB")
