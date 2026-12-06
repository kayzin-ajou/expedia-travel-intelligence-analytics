from pathlib import Path
import csv
import duckdb

BASE = Path.cwd()
DB = BASE / "database/expedia_analytics.duckdb"
OUT = BASE / "reports/tableau_data"

OUT.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(DB), read_only=True)
con.execute("SET threads=4")

available = {
    r[0] for r in con.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'analytics'
    """).fetchall()
}

required = {"search_kpis", "recommendation_kpis"}

if not required.issubset(available):
    raise SystemExit(
        f"ERROR: Missing required tables: {required - available}"
    )

catalog = []

def export_table(table, filename, required=False):

    if table not in available:
        if required:
            raise SystemExit(f"ERROR: Missing table {table}")

        print(f"SKIP: {table}")
        return False

    destination = (OUT / filename).resolve()

    path = str(destination).replace("\\", "\\\\").replace("'", "''")

    con.execute(f"""
        COPY (
            SELECT * FROM analytics."{table}"
        )
        TO '{path}'
        (FORMAT CSV, HEADER, DELIMITER ',')
    """)

    count = con.execute(
        f'SELECT COUNT(*) FROM analytics."{table}"'
    ).fetchone()[0]

    columns = con.execute(
        f'DESCRIBE SELECT * FROM analytics."{table}"'
    ).fetchall()

    if count == 0:
        raise SystemExit(f"ERROR: Empty export: {table}")

    catalog.append({
        "file": filename,
        "source": f"analytics.{table}",
        "rows": count,
        "columns": len(columns),
        "size_kb": round(destination.stat().st_size / 1024, 2)
    })

    print(
        f"PASS: {filename} | "
        f"{count:,} rows | {len(columns)} columns",
        flush=True
    )

    return True

print("\n========== EXPORT SEARCH ANALYTICS ==========")

search_exports = [
    ("search_kpis", "search_kpis.csv", True),
    ("search_position_performance", "search_position.csv", False),
    ("search_price_deciles", "search_pricing.csv", False),
    ("search_hotel_rating_performance", "search_ratings.csv", False),
    ("search_promotion_performance", "search_promotions.csv", False),
    ("search_is_mobile_segmentation", "search_mobile.csv", False),
    ("search_is_package_segmentation", "search_package.csv", False),
    ("search_booking_window_analysis", "search_booking_window.csv", False),
    ("search_stay_duration_analysis", "search_stay_duration.csv", False),
    ("search_top_destinations", "search_destinations.csv", False),
    ("search_property_country_analysis", "search_property_countries.csv", False),
]

for table, filename, required in search_exports:
    export_table(table, filename, required)

print("\n========== EXPORT RECOMMENDATION ANALYTICS ==========")

recommendation_exports = [
    ("recommendation_kpis", "recommendation_kpis.csv", True),
    ("recommendation_cluster_performance", "recommendation_clusters.csv", False),
    ("recommendation_destination_performance", "recommendation_destinations.csv", False),
    ("recommendation_monthly_performance", "recommendation_trends.csv", False),
    ("recommendation_is_mobile_segmentation", "recommendation_mobile.csv", False),
    ("recommendation_is_package_segmentation", "recommendation_package.csv", False),
    ("recommendation_channel_segmentation", "recommendation_channel.csv", False),
    ("recommendation_destination_type_analysis", "recommendation_destination_types.csv", False),
    ("recommendation_checkin_lead_time", "recommendation_lead_time.csv", False),
    ("recommendation_stay_duration_analysis", "recommendation_stay_duration.csv", False),
]

for table, filename, required in recommendation_exports:
    export_table(table, filename, required)

con.close()

print("\n========== EXPORT ML RESULTS ==========")

external_files = [
    (
        BASE / "reports/python_eda/ml_model_metrics.csv",
        "ml_model_metrics.csv"
    ),
    (
        BASE / "reports/python_eda/final_model_comparison.csv",
        "ml_model_comparison.csv"
    ),
    (
        BASE / "reports/recommendations/recommendation_baseline_metrics.csv",
        "recommendation_metrics.csv"
    ),
    (
        BASE / "reports/python_eda/statistical_tests.csv",
        "statistical_tests.csv"
    ),
]

for source, filename in external_files:

    if not source.exists():
        print(f"SKIP: {source}")
        continue

    destination = OUT / filename

    with source.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        rows = list(reader)

    if len(rows) < 2:
        print(f"SKIP EMPTY: {filename}")
        continue

    with destination.open(
        "w", encoding="utf-8-sig", newline=""
    ) as f:
        writer = csv.writer(f)
        writer.writerows(rows)

    catalog.append({
        "file": filename,
        "source": str(source.relative_to(BASE)),
        "rows": len(rows) - 1,
        "columns": len(rows[0]),
        "size_kb": round(destination.stat().st_size / 1024, 2)
    })

    print(f"PASS: {filename}")

print("\n========== CREATE EXECUTIVE KPI DATASET ==========")

kpi_rows = []

def add_kpis(dataset, values, definitions):

    for metric, definition, unit in definitions:

        value = values.get(metric)

        if value is None:
            continue

        kpi_rows.append({
            "dataset": dataset,
            "metric": metric,
            "value": value,
            "unit": unit,
            "definition": definition
        })

for dataset, table, definitions in [

    ("Personalized Search", "search_kpis", [
        ("total_searches", "Distinct search sessions", "count"),
        ("total_impressions", "Hotel search-result impressions", "count"),
        ("clicked_impressions", "Clicked hotel impressions", "count"),
        ("booked_impressions", "Booked hotel impressions", "count"),
        ("impression_ctr_pct", "Clicked impressions / total impressions", "percent"),
        ("booking_per_impression_pct", "Booked impressions / total impressions", "percent"),
        ("search_booking_rate_pct", "Searches with booking / distinct searches", "percent"),
    ]),

    ("Hotel Recommendations", "recommendation_kpis", [
        ("event_records", "Total recommendation events", "count"),
        ("distinct_searches", "Distinct search IDs", "count"),
        ("distinct_users", "Distinct user IDs", "count"),
        ("booking_events", "Events marked as bookings", "count"),
        ("booking_event_share_pct", "Booking events / total events", "percent"),
    ])
]:

    if table not in available:
        continue

    result = con = duckdb.connect(str(DB), read_only=True)

    values_rows = con.execute(
        f'SELECT * FROM analytics."{table}" LIMIT 1'
    )

    headers = [x[0] for x in values_rows.description]
    data = values_rows.fetchone()

    con.close()

    add_kpis(
        dataset,
        dict(zip(headers, data)),
        definitions
    )

kpi_file = OUT / "executive_kpis.csv"

with kpi_file.open(
    "w", encoding="utf-8-sig", newline=""
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=[
            "dataset", "metric", "value", "unit", "definition"
        ]
    )

    writer.writeheader()
    writer.writerows(kpi_rows)

catalog.append({
    "file": "executive_kpis.csv",
    "source": "DuckDB search_kpis + recommendation_kpis",
    "rows": len(kpi_rows),
    "columns": 5,
    "size_kb": round(kpi_file.stat().st_size / 1024, 2)
})

print("Executive KPI records:", len(kpi_rows))

print("\n========== DATA CATALOG ==========")

catalog_file = OUT / "tableau_data_catalog.csv"

with catalog_file.open(
    "w", encoding="utf-8-sig", newline=""
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=[
            "file", "source", "rows", "columns", "size_kb"
        ]
    )

    writer.writeheader()
    writer.writerows(catalog)

print("Exported datasets:", len(catalog))
print("Total exported rows:", sum(x["rows"] for x in catalog))

print("\n========== TABLEAU DATA PREPARATION COMPLETE ==========")

for item in catalog:
    print(
        f"{item['file']}: "
        f"{item['rows']:,} rows"
    )

print("\nSUCCESS: STEP 9-1 COMPLETE")
