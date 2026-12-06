from pathlib import Path
import csv
import re
import math
import duckdb

from openpyxl import Workbook, load_workbook
from openpyxl.styles import (
    Font, PatternFill, Border, Side,
    Alignment
)
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.chart import LineChart, BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.utils import get_column_letter

BASE = Path.cwd()
DB = BASE / "database/expedia_analytics.duckdb"
REPORTS = BASE / "reports"
OUT = REPORTS / "excel"
OUT.mkdir(parents=True, exist_ok=True)

OUTPUT = OUT / "Expedia_Business_Analytics_Report.xlsx"

NAVY = "17365D"
BLUE = "4472C4"
TEAL = "168477"
LIGHT_BLUE = "D9EAF7"
LIGHT_GREY = "F2F4F7"
WHITE = "FFFFFF"
DARK = "243447"

con = duckdb.connect(str(DB), read_only=True)

available = {
    r[0] for r in con.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'analytics'
    """).fetchall()
}

def db_data(name, limit=500):
    if name not in available:
        return None, None

    result = con.execute(
        f'SELECT * FROM analytics."{name}" LIMIT {int(limit)}'
    )

    headers = [x[0] for x in result.description]
    rows = result.fetchall()

    return headers, rows

def parse_value(value):
    if value is None:
        return None

    if isinstance(value, (int, float, bool)):
        if isinstance(value, float) and not math.isfinite(value):
            return None
        return value

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, str):
        value = value.strip()

        if not value:
            return None

        try:
            if re.fullmatch(r"-?\d+", value):
                return int(value)

            return float(value)
        except ValueError:
            return value

    return value

def read_csv(path):
    if not path.exists():
        return None, None

    with path.open(
        "r", newline="", encoding="utf-8-sig"
    ) as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames
        rows = [
            [parse_value(v) for v in row.values()]
            for row in reader
        ]

    return headers, rows

def first_record(name):
    headers, rows = db_data(name, 1)

    if not headers or not rows:
        return {}

    return dict(zip(headers, rows[0]))

def csv_records(path):
    headers, rows = read_csv(path)

    if not headers:
        return []

    return [
        dict(zip(headers, row))
        for row in rows
    ]

wb = Workbook()
wb.remove(wb.active)

# --------------------------------------------------
# Workbook styling and sheet creation
# --------------------------------------------------

def unique_headers(headers):
    result = []
    seen = {}

    for header in headers:
        name = str(header or "Column")
        count = seen.get(name, 0) + 1
        seen[name] = count

        result.append(
            name if count == 1 else f"{name}_{count}"
        )

    return result

def add_data_sheet(title, headers, rows, source):
    ws = wb.create_sheet(title)
    ws.sheet_view.showGridLines = False

    if not headers:
        headers = ["Status"]
        rows = [["Source data not available in this run."]]

    headers = unique_headers(headers)
    total_cols = len(headers)

    ws.merge_cells(
        start_row=1, start_column=1,
        end_row=1, end_column=total_cols
    )

    cell = ws.cell(1, 1, title)
    cell.font = Font(
        name="Aptos Display", size=18,
        bold=True, color=WHITE
    )
    cell.fill = PatternFill("solid", fgColor=NAVY)
    cell.alignment = Alignment(vertical="center")

    ws.row_dimensions[1].height = 34

    ws.merge_cells(
        start_row=2, start_column=1,
        end_row=2, end_column=total_cols
    )

    ws.cell(2, 1, f"Source: {source}").font = Font(
        name="Aptos", size=9, italic=True,
        color="666666"
    )

    header_row = 4

    for col, header in enumerate(headers, 1):
        c = ws.cell(header_row, col, header)
        c.font = Font(bold=True, color=WHITE, size=10)
        c.fill = PatternFill("solid", fgColor=BLUE)
        c.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True
        )

    for row_num, row in enumerate(rows or [], 5):

        for col_num, value in enumerate(row, 1):

            if isinstance(value, float) and not math.isfinite(value):
                value = None

            c = ws.cell(row_num, col_num, value)
            c.font = Font(name="Aptos", size=10, color=DARK)
            c.alignment = Alignment(vertical="center")

            if row_num % 2 == 0:
                c.fill = PatternFill(
                    "solid", fgColor=LIGHT_GREY
                )

    last_row = max(4, 4 + len(rows or []))
    last_col = max(1, total_cols)

    ws.freeze_panes = "A5"
    ws.sheet_view.zoomScale = 90

    if rows:
        ref = (
            f"A4:{get_column_letter(last_col)}{last_row}"
        )

        safe_name = re.sub(
            r"[^A-Za-z0-9_]", "_", title
        )

        table = Table(
            displayName=f"tbl_{safe_name}",
            ref=ref
        )

        table.tableStyleInfo = TableStyleInfo(
            name="TableStyleMedium2",
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=True,
            showColumnStripes=False
        )

        ws.add_table(table)
        ws.auto_filter.ref = ref

        # Highlight numeric analytical metrics.
        for col_num, header in enumerate(headers, 1):

            if any(x in header.lower() for x in [
                "pct", "rate", "auc", "mrr", "ndcg",
                "brier", "cramers", "p_value"
            ]):

                letter = get_column_letter(col_num)

                ws.conditional_formatting.add(
                    f"{letter}5:{letter}{last_row}",
                    ColorScaleRule(
                        start_type="min",
                        start_color="F4CCCC",
                        mid_type="percentile",
                        mid_value=50,
                        mid_color="FFF2CC",
                        end_type="max",
                        end_color="D9EAD3"
                    )
                )

    for col_num, header in enumerate(headers, 1):

        samples = [
            str(header)
        ]

        for row in (rows or [])[:100]:
            if col_num <= len(row) and row[col_num - 1] is not None:
                samples.append(str(row[col_num - 1])[:45])

        width = min(
            max(max(map(len, samples)) + 3, 13),
            34
        )

        ws.column_dimensions[
            get_column_letter(col_num)
        ].width = width

    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.sheet_properties.pageSetUpPr.autoPageBreaks = False

    return ws

def add_db_sheet(title, table_name, limit=500):
    headers, rows = db_data(table_name, limit)

    ws = add_data_sheet(
        title,
        headers,
        rows,
        f"DuckDB analytics.{table_name}"
    )

    if not headers:
        print(f"OPTIONAL SOURCE MISSING: {table_name}")

    return ws

def add_csv_sheet(title, path):
    headers, rows = read_csv(path)

    ws = add_data_sheet(
        title,
        headers,
        rows,
        str(path.relative_to(BASE))
    )

    if not headers:
        print(f"OPTIONAL FILE MISSING: {path}")

    return ws

def add_markdown_sheet(title, path):
    lines = (
        path.read_text(encoding="utf-8").splitlines()
        if path.exists()
        else ["Business insights report not available."]
    )

    rows = [[i + 1, line] for i, line in enumerate(lines)]

    return add_data_sheet(
        title,
        ["Line", "Report Content"],
        rows,
        str(path.relative_to(BASE))
    )

# --------------------------------------------------
# Executive Dashboard
# --------------------------------------------------

dashboard = wb.create_sheet("Executive Dashboard")
dashboard.sheet_view.showGridLines = False
dashboard.sheet_view.zoomScale = 85

dashboard.merge_cells("A1:L1")
dashboard["A1"] = "EXPEDIA | BUSINESS ANALYTICS"
dashboard["A1"].font = Font(
    name="Aptos Display",
    size=23,
    bold=True,
    color=WHITE
)
dashboard["A1"].fill = PatternFill(
    "solid", fgColor=NAVY
)
dashboard["A1"].alignment = Alignment(
    vertical="center"
)
dashboard.row_dimensions[1].height = 42

dashboard.merge_cells("A2:L2")
dashboard["A2"] = (
    "Search Performance · Customer Behavior · "
    "Hotel Recommendations · Machine Learning"
)
dashboard["A2"].font = Font(
    name="Aptos", size=10, color="666666"
)

for col in range(1, 13):
    dashboard.column_dimensions[
        get_column_letter(col)
    ].width = 13

search = first_record("search_kpis")
recommendations = first_record("recommendation_kpis")

ml = csv_records(
    REPORTS / "python_eda/ml_model_metrics.csv"
)

rec_metrics = csv_records(
    REPORTS / "recommendations/recommendation_baseline_metrics.csv"
)

rec_metric_map = {
    str(row["metric"]): row.get("value")
    for row in rec_metrics
}

ml_map = {
    row["target"]: row
    for row in ml
}

def format_card(value, kind):
    if value is None:
        return "N/A"

    if kind == "count":
        return f"{int(value):,}"

    if kind == "pct":
        return f"{float(value):.2f}%"

    return f"{float(value):.4f}"

cards = [
    ("SEARCH SESSIONS",
     search.get("total_searches"), "count"),

    ("SEARCH IMPRESSIONS",
     search.get("total_impressions"), "count"),

    ("CLICKED IMPRESSIONS",
     search.get("clicked_impressions"), "count"),

    ("BOOKED IMPRESSIONS",
     search.get("booked_impressions"), "count"),

    ("SEARCH BOOKING RATE",
     search.get("search_booking_rate_pct"), "pct"),

    ("IMPRESSION CTR",
     search.get("impression_ctr_pct"), "pct"),

    ("RECOMMENDATION EVENTS",
     recommendations.get("event_records"), "count"),

    ("BOOKING EVENTS",
     recommendations.get("booking_events"), "count"),

    ("BOOKING EVENT SHARE",
     recommendations.get("booking_event_share_pct"), "pct"),

    ("CLICK MODEL ROC-AUC",
     ml_map.get("click_bool", {}).get("roc_auc"), "decimal"),

    ("BOOKING MODEL ROC-AUC",
     ml_map.get("booking_bool", {}).get("roc_auc"), "decimal"),

    ("RECOMMENDATION HIT RATE@5",
     rec_metric_map.get("Hit Rate@5"), "decimal"),
]

for index, (label, value, kind) in enumerate(cards):

    col = (index % 4) * 3 + 1
    row = 4 + (index // 4) * 4

    dashboard.merge_cells(
        start_row=row,
        start_column=col,
        end_row=row,
        end_column=col + 2
    )

    dashboard.merge_cells(
        start_row=row + 1,
        start_column=col,
        end_row=row + 2,
        end_column=col + 2
    )

    label_cell = dashboard.cell(row, col, label)
    label_cell.font = Font(
        name="Aptos", size=9, bold=True,
        color=WHITE
    )
    label_cell.fill = PatternFill(
        "solid", fgColor=BLUE
    )
    label_cell.alignment = Alignment(
        horizontal="center",
        vertical="center",
        wrap_text=True
    )

    value_cell = dashboard.cell(
        row + 1, col,
        format_card(value, kind)
    )

    value_cell.font = Font(
        name="Aptos Display",
        size=19,
        bold=True,
        color=NAVY
    )
    value_cell.fill = PatternFill(
        "solid", fgColor=LIGHT_BLUE
    )
    value_cell.alignment = Alignment(
        horizontal="center",
        vertical="center"
    )

    for r in range(row, row + 3):
        for c in range(col, col + 3):
            dashboard.cell(r, c).border = Border(
                left=Side(style="thin", color="FFFFFF"),
                right=Side(style="thin", color="FFFFFF"),
                top=Side(style="thin", color="FFFFFF"),
                bottom=Side(style="thin", color="FFFFFF")
            )

    dashboard.row_dimensions[row].height = 25
    dashboard.row_dimensions[row + 1].height = 24
    dashboard.row_dimensions[row + 2].height = 24

dashboard.merge_cells("A16:L16")
dashboard["A16"] = (
    "PERFORMANCE ANALYSIS"
)
dashboard["A16"].font = Font(
    size=13, bold=True, color=NAVY
)

# --------------------------------------------------
# SQL Analysis Sheets
# --------------------------------------------------

print("\n========== BUILD SQL REPORT SHEETS ==========")

db_sheets = [
    ("Search KPIs", "search_kpis", 20),
    ("Search Position", "search_position_performance", 100),
    ("Search Pricing", "search_price_deciles", 20),
    ("Hotel Ratings", "search_hotel_rating_performance", 30),
    ("Promotions", "search_promotion_performance", 30),
    ("Booking Window", "search_booking_window_analysis", 30),
    ("Stay Duration", "search_stay_duration_analysis", 30),
    ("Top Destinations", "search_top_destinations", 100),
    ("Property Countries", "search_property_country_analysis", 100),

    ("Recommendation KPIs", "recommendation_kpis", 20),
    ("Recommendation Trends", "recommendation_monthly_performance", 100),
    ("Hotel Clusters", "recommendation_cluster_performance", 100),
    ("Rec Destinations", "recommendation_destination_performance", 100),

    ("Rec Device", "recommendation_is_mobile_segmentation", 30),
    ("Rec Package", "recommendation_is_package_segmentation", 30),
    ("Rec Channel", "recommendation_channel_segmentation", 30),
    ("Rec Dest Types", "recommendation_destination_type_analysis", 30),
    ("Rec Lead Time", "recommendation_checkin_lead_time", 30),
    ("Rec Stay Duration", "recommendation_stay_duration_analysis", 30),
]

for title, table, limit in db_sheets:
    add_db_sheet(title, table, limit)

# --------------------------------------------------
# ML and statistical reports
# --------------------------------------------------

print("\n========== BUILD ML REPORT SHEETS ==========")

csv_sheets = [
    (
        "ML Evaluation",
        REPORTS / "python_eda/ml_model_metrics.csv"
    ),
    (
        "ML Comparison",
        REPORTS / "python_eda/final_model_comparison.csv"
    ),
    (
        "Rec Model Metrics",
        REPORTS / "recommendations/recommendation_baseline_metrics.csv"
    ),
    (
        "Statistical Tests",
        REPORTS / "python_eda/statistical_tests.csv"
    ),
    (
        "Segment Metrics",
        REPORTS / "python_eda/segment_metrics.csv"
    ),
]

for title, path in csv_sheets:
    add_csv_sheet(title, path)

add_markdown_sheet(
    "Business Insights",
    REPORTS / "sql_analysis/business_insights.md"
)

# --------------------------------------------------
# Methodology and definitions
# --------------------------------------------------

methodology_rows = [
    ["Project", "Expedia Business Analytics"],
    ["Dataset A", "Expedia Personalized Hotel Search"],
    ["Dataset B", "Expedia Hotel Recommendations"],
    ["Data Source", "Official Kaggle competition datasets"],
    ["Warehouse", "DuckDB with external Parquet views"],
    ["SQL Analysis", "Aggregations, CTEs, Window Functions and segmentation"],
    ["Python", "Pandas, NumPy, Matplotlib and SciPy"],
    ["Machine Learning", "HistGradientBoostingClassifier"],
    ["Recommendation", "Destination-aware popularity baseline"],
    ["Classification Validation", "Group-based split by srch_id"],
    ["Recommendation Validation", "Temporal holdout"],
    ["Search CTR", "Clicked impressions / total impressions"],
    ["Search Booking per Impression", "Booked impressions / total impressions"],
    ["Search Booking Rate", "Distinct searches with booking / distinct searches"],
    ["Recommendation Booking Event Share", "Booking events / total recommendation events"],
    ["Hotel Cluster", "Anonymized categorical hotel identifier"],
    ["Dataset Separation", "Dataset A and B are analyzed independently"],
    ["Causality", "Observed associations do not establish causation"],
    ["Recommendation Limitation", "Popularity baseline, not a fully personalized recommender"],
    ["Data Redistribution", "Check Kaggle competition rules before redistributing source data"],
    ["Reporting Rule", "Only measured outputs are included; missing values are not fabricated"],
]

add_data_sheet(
    "Methodology",
    ["Category", "Description"],
    methodology_rows,
    "Project methodology and metric definitions"
)

# --------------------------------------------------
# Dashboard charts
# --------------------------------------------------

def add_chart(
    source_name,
    category_name,
    metric_names,
    anchor,
    title,
    chart_kind="line"
):
    if source_name not in wb.sheetnames:
        return False

    source = wb[source_name]

    headers = {
        source.cell(4, col).value: col
        for col in range(1, source.max_column + 1)
    }

    if category_name not in headers:
        return False

    metrics_present = [
        m for m in metric_names if m in headers
    ]

    if not metrics_present or source.max_row < 6:
        return False

    chart = (
        BarChart()
        if chart_kind == "bar"
        else LineChart()
    )

    for metric in metrics_present:
        col = headers[metric]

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
            min_col=headers[category_name],
            min_row=5,
            max_row=source.max_row
        )
    )

    chart.title = title
    chart.style = 13
    chart.height = 7.5
    chart.width = 14
    chart.y_axis.title = "Observed Value"
    chart.x_axis.title = category_name.replace("_", " ").title()
    chart.legend.position = "b"

    dashboard.add_chart(chart, anchor)

    return True

charts = []

charts.append(add_chart(
    "Search Position",
    "search_position",
    ["ctr_pct", "booking_rate_pct"],
    "A17",
    "Search Position Performance"
))

charts.append(add_chart(
    "Search Pricing",
    "price_decile",
    ["booking_rate_pct"],
    "G17",
    "Booking Performance by Price Decile"
))

charts.append(add_chart(
    "Recommendation Trends",
    "activity_month",
    ["booking_event_share_pct"],
    "A33",
    "Monthly Recommendation Booking Event Share"
))

charts.append(add_chart(
    "ML Evaluation",
    "target",
    ["roc_auc", "average_precision"],
    "G33",
    "Classification Model Performance"
))

dashboard.merge_cells("A50:L50")
dashboard["A50"] = (
    "Note: Search conversion metrics and recommendation booking-event "
    "share have different denominators and must not be interpreted "
    "as the same conversion metric."
)
dashboard["A50"].font = Font(
    size=9, italic=True, color="666666"
)
dashboard["A50"].alignment = Alignment(
    wrap_text=True, vertical="center"
)
dashboard.row_dimensions[50].height = 32

dashboard.freeze_panes = "A4"

# Move Dashboard to the first position.
wb._sheets.remove(dashboard)
wb._sheets.insert(0, dashboard)
wb.active = 0

# Workbook metadata.
wb.properties.title = "Expedia Business Analytics Report"
wb.properties.subject = (
    "Search Performance, Hotel Recommendations and Machine Learning"
)
wb.properties.creator = "Data Analytics Portfolio"

print("\n========== SAVE EXCEL WORKBOOK ==========")

wb.save(OUTPUT)
con.close()

# --------------------------------------------------
# Final workbook integrity validation
# --------------------------------------------------

if not OUTPUT.exists() or OUTPUT.stat().st_size == 0:
    raise SystemExit("ERROR: Excel workbook was not created.")

check = load_workbook(OUTPUT, read_only=True)

sheet_names = check.sheetnames

if "Executive Dashboard" not in sheet_names:
    raise SystemExit("ERROR: Executive Dashboard missing.")

if "Methodology" not in sheet_names:
    raise SystemExit("ERROR: Methodology sheet missing.")

check.close()

print("\n========== EXCEL REPORT COMPLETE ==========")
print("Workbook:", OUTPUT.resolve())
print("Workbook size:", round(OUTPUT.stat().st_size / 1024, 2), "KB")
print("Worksheet count:", len(sheet_names))
print("Charts created:", sum(charts))
print("Dashboard: PASS")
print("Workbook integrity: PASS")
print("\nSUCCESS: STEP 8-2 COMPLETE")
