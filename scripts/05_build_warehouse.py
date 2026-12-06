from pathlib import Path
import csv
import re
import duckdb

BASE = Path.cwd()
DATA = BASE / "data/processed"
DB_DIR = BASE / "database"
REPORTS = BASE / "reports"

DB_DIR.mkdir(exist_ok=True)
REPORTS.mkdir(exist_ok=True)

DB_PATH = DB_DIR / "expedia_analytics.duckdb"

files = sorted(DATA.rglob("*.parquet"))

if not files:
    raise SystemExit("ERROR: No processed Parquet files found.")

INTEGER_COLUMNS = {
    "srch_id", "site_id",
    "visitor_location_country_id",
    "visitor_location_region_id",
    "visitor_location_city_id",
    "user_id", "srch_destination_id",
    "srch_length_of_stay", "srch_booking_window",
    "srch_adults_count", "srch_children_count",
    "srch_room_count", "srch_saturday_night_bool",
    "random_bool", "prop_id", "prop_country_id",
    "prop_starrating", "prop_brand_bool",
    "position", "promotion_flag",
    "click_bool", "booking_bool",
    "is_mobile", "is_package", "channel",
    "site_name", "posa_continent",
    "user_location_country", "user_location_region",
    "user_location_city",
    "srch_adults_cnt", "srch_children_cnt",
    "srch_rm_cnt", "srch_destination_type_id",
    "is_booking", "cnt",
    "hotel_continent", "hotel_country",
    "hotel_market", "hotel_cluster",
    "id"
}

DOUBLE_COLUMNS = {
    "orig_destination_distance",
    "prop_review_score",
    "prop_location_score1",
    "prop_location_score2",
    "prop_log_historical_price",
    "price_usd",
    "srch_query_affinity_score"
}

def quote_identifier(name):
    return '"' + name.replace('"', '""') + '"'

def quote_path(path):
    return "'" + str(path).replace("\\", "\\\\").replace("'", "''") + "'"

def analytical_type(column, source_type):

    if column.endswith("_raw"):
        return "VARCHAR"

    if column == "date_time":
        return "TIMESTAMP"

    if column in {"srch_ci", "srch_co"}:
        return "DATE"

    if column in DOUBLE_COLUMNS:
        return "DOUBLE"

    if re.fullmatch(r"comp\d+_rate_percent_diff", column):
        return "DOUBLE"

    if re.fullmatch(r"d\d+", column):
        return "DOUBLE"

    if column in INTEGER_COLUMNS:
        return "BIGINT"

    if re.fullmatch(r"comp\d+_(rate|inv)", column):
        return "BIGINT"

    return "VARCHAR"

con = duckdb.connect(str(DB_PATH))
con.execute("SET memory_limit='2GB'")
con.execute("SET threads=4")
con.execute("SET preserve_insertion_order=false")

con.execute("CREATE SCHEMA IF NOT EXISTS search")
con.execute("CREATE SCHEMA IF NOT EXISTS recommendations")
con.execute("CREATE SCHEMA IF NOT EXISTS metadata")

con.execute("""
CREATE TABLE IF NOT EXISTS metadata.warehouse_catalog (
    dataset VARCHAR,
    table_name VARCHAR,
    source_path VARCHAR,
    row_count BIGINT,
    column_count INTEGER,
    source_size_mb DOUBLE,
    storage_type VARCHAR
)
""")

con.execute("""
CREATE TABLE IF NOT EXISTS metadata.warehouse_columns (
    dataset VARCHAR,
    table_name VARCHAR,
    ordinal_position INTEGER,
    column_name VARCHAR,
    source_type VARCHAR,
    analytical_type VARCHAR
)
""")

con.execute("DELETE FROM metadata.warehouse_catalog")
con.execute("DELETE FROM metadata.warehouse_columns")

catalog_rows = []
column_rows = []

print("========== BUILD DUCKDB WAREHOUSE ==========")

for index, path in enumerate(files, 1):

    relative = path.relative_to(DATA)

    if len(relative.parts) < 2:
        raise SystemExit(f"ERROR: Unexpected data path: {relative}")

    dataset = relative.parts[0]
    table_name = path.stem

    if dataset not in {"search", "recommendations"}:
        raise SystemExit(f"ERROR: Unknown dataset: {dataset}")

    parquet_path = quote_path(path.resolve())

    print(f"\n[{index}/{len(files)}] {dataset}.{table_name}")

    schema = con.execute(
        f"DESCRIBE SELECT * FROM read_parquet({parquet_path})"
    ).fetchall()

    select_expressions = []

    for ordinal, row in enumerate(schema, 1):

        column = row[0]
        source_type = row[1]
        target_type = analytical_type(column, source_type)

        identifier = quote_identifier(column)

        if target_type == "VARCHAR":
            expression = f"CAST({identifier} AS VARCHAR)"
        else:
            expression = f"TRY_CAST({identifier} AS {target_type})"

        select_expressions.append(
            f"{expression} AS {identifier}"
        )

        column_rows.append((
            dataset, table_name, ordinal,
            column, source_type, target_type
        ))

    view_name = f"{dataset}.{quote_identifier(table_name)}"

    con.execute(
        f"""
        CREATE OR REPLACE VIEW {view_name} AS
        SELECT {', '.join(select_expressions)}
        FROM read_parquet({parquet_path})
        """
    )

    row_count = con.execute(
        f"SELECT COUNT(*) FROM {view_name}"
    ).fetchone()[0]

    column_count = len(schema)
    size_mb = path.stat().st_size / (1024**2)

    catalog_rows.append((
        dataset,
        table_name,
        str(path.resolve()),
        row_count,
        column_count,
        round(size_mb, 2),
        "External Parquet View"
    ))

    print(f"Rows: {row_count:,}")
    print(f"Columns: {column_count}")
    print(f"Parquet: {size_mb:,.2f} MB")
    print("Status: REGISTERED")

con.executemany(
    "INSERT INTO metadata.warehouse_catalog VALUES (?, ?, ?, ?, ?, ?, ?)",
    catalog_rows
)

con.executemany(
    "INSERT INTO metadata.warehouse_columns VALUES (?, ?, ?, ?, ?, ?)",
    column_rows
)

print("\n========== WAREHOUSE VALIDATION ==========")

for dataset, table_name, _, expected_rows, _, _, _ in catalog_rows:

    result = con.execute(
        f"SELECT COUNT(*) FROM {dataset}.{quote_identifier(table_name)}"
    ).fetchone()[0]

    if result != expected_rows:
        raise SystemExit(
            f"ERROR: Row count mismatch: {dataset}.{table_name}"
        )

    print(f"PASS: {dataset}.{table_name} ({result:,} rows)")

print("\n========== WAREHOUSE CATALOG ==========")

catalog = con.execute("""
SELECT dataset, table_name, row_count, column_count, source_size_mb
FROM metadata.warehouse_catalog
ORDER BY dataset, table_name
""").fetchall()

for row in catalog:
    print(row)

con.close()

def save_report(name, headers, rows):
    with (REPORTS / name).open(
        "w", newline="", encoding="utf-8-sig"
    ) as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)

save_report(
    "warehouse_catalog.csv",
    ["dataset", "table_name", "row_count", "column_count",
     "source_size_mb", "storage_type"],
    catalog_rows
)

save_report(
    "warehouse_columns.csv",
    ["dataset", "table_name", "ordinal_position",
     "column_name", "source_type", "analytical_type"],
    column_rows
)

print("\n========== WAREHOUSE COMPLETE ==========")
print(f"Database: {DB_PATH}")
print(f"Database size: {DB_PATH.stat().st_size / (1024**2):.2f} MB")
print("Reports: reports/warehouse_catalog.csv")
print("Reports: reports/warehouse_columns.csv")
