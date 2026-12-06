from pathlib import Path
import csv
import duckdb

PROCESSED = Path("data/processed")
STAGING = Path("data/staging")
REPORTS = Path("reports")
REPORTS.mkdir(exist_ok=True)

files = sorted(PROCESSED.rglob("*.parquet"))

if not files:
    raise SystemExit("ERROR: No processed Parquet files.")

con = duckdb.connect()
con.execute("SET memory_limit='2GB'")
con.execute("SET threads=4")
con.execute("SET preserve_insertion_order=false")

numeric_measures = {
    "orig_destination_distance": "DOUBLE",
    "srch_adults_cnt": "BIGINT",
    "srch_children_cnt": "BIGINT",
    "srch_rm_cnt": "BIGINT",
    "cnt": "BIGINT"
}

numeric_ids = {
    "site_name", "posa_continent",
    "user_location_country", "user_location_region",
    "user_location_city", "user_id", "channel",
    "srch_destination_id", "srch_destination_type_id",
    "hotel_continent", "hotel_country",
    "hotel_market", "hotel_cluster"
}

flags = {"is_mobile", "is_package", "is_booking"}

row_results = []
numeric_results = []
date_results = []
flag_results = []

def save_report(name, rows):
    if not rows:
        return

    with (REPORTS / name).open(
        "w", newline="", encoding="utf-8-sig"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

for i, parquet in enumerate(files, 1):

    relative = parquet.relative_to(PROCESSED)
    source_csv = STAGING / relative.parent / f"{parquet.stem}.csv"

    if not source_csv.exists():
        raise SystemExit(f"ERROR: Source CSV missing: {source_csv}")

    p = str(parquet.resolve()).replace("\\", "\\\\").replace("'", "''")
    s = str(source_csv.resolve()).replace("\\", "\\\\").replace("'", "''")

    pq = f"read_parquet('{p}')"
    raw = (
        f"read_csv_auto('{s}', header=true, all_varchar=true, "
        "sample_size=10000, null_padding=true)"
    )

    print(f"\n[{i}/{len(files)}] {relative}", flush=True)

    original_rows = con.execute(
        f"SELECT COUNT(*) FROM {raw}"
    ).fetchone()[0]

    cleaned_rows = con.execute(
        f"SELECT COUNT(*) FROM {pq}"
    ).fetchone()[0]

    row_results.append({
        "file": str(relative),
        "source_rows": original_rows,
        "processed_rows": cleaned_rows,
        "row_count_match": original_rows == cleaned_rows
    })

    print(f"Source rows: {original_rows:,}", flush=True)
    print(f"Processed rows: {cleaned_rows:,}", flush=True)

    if original_rows != cleaned_rows:
        raise SystemExit(f"ERROR: Row count mismatch: {relative}")

    schema = con.execute(
        f"DESCRIBE SELECT * FROM {pq}"
    ).fetchall()

    columns = {r[0] for r in schema}

    for column in numeric_measures:

        if column not in columns:
            continue

        dtype = numeric_measures[column]
        col = '"' + column + '"'

        stats = con.execute(
            f"""
            SELECT
                COUNT(*) FILTER (
                    WHERE {col} IS NOT NULL
                    AND TRY_CAST({col} AS {dtype}) IS NULL
                ),
                MIN(TRY_CAST({col} AS {dtype})),
                MAX(TRY_CAST({col} AS {dtype})),
                COUNT(*) FILTER (
                    WHERE TRY_CAST({col} AS DOUBLE) < 0
                )
            FROM {pq}
            """
        ).fetchone()

        numeric_results.append({
            "file": str(relative),
            "column": column,
            "invalid_values": stats[0],
            "minimum": stats[1],
            "maximum": stats[2],
            "negative_values": stats[3]
        })

    for column in numeric_ids:

        if column not in columns:
            continue

        col = '"' + column + '"'

        invalid = con.execute(
            f"""
            SELECT COUNT(*)
            FROM {pq}
            WHERE {col} IS NOT NULL
              AND TRY_CAST({col} AS BIGINT) IS NULL
            """
        ).fetchone()[0]

        numeric_results.append({
            "file": str(relative),
            "column": column,
            "invalid_values": invalid,
            "minimum": "ID",
            "maximum": "ID",
            "negative_values": "Not evaluated"
        })

    for column in flags:

        if column not in columns:
            continue

        col = '"' + column + '"'

        result = con.execute(
            f"""
            SELECT
                COUNT(*) FILTER (
                    WHERE {col} IS NOT NULL
                    AND {col} NOT IN ('0', '1')
                ),
                COUNT(*) FILTER (WHERE {col} IS NULL),
                STRING_AGG(DISTINCT {col}, ',')
            FROM {pq}
            """
        ).fetchone()

        flag_results.append({
            "file": str(relative),
            "column": column,
            "invalid_values": result[0],
            "null_values": result[1],
            "observed_values": result[2]
        })

    for column in ["date_time", "srch_ci", "srch_co"]:

        if column not in columns:
            continue

        raw_col = '"' + column + '_raw"'
        typed_col = '"' + column + '"'

        stats = con.execute(
            f"""
            SELECT
                MIN({typed_col}),
                MAX({typed_col}),
                COUNT(*) FILTER (
                    WHERE {raw_col} IS NOT NULL
                    AND {typed_col} IS NULL
                )
            FROM {pq}
            """
        ).fetchone()

        date_results.append({
            "file": str(relative),
            "column": column,
            "minimum_date": stats[0],
            "maximum_date": stats[1],
            "invalid_dates": stats[2]
        })

    if "srch_ci" in columns and "srch_co" in columns:

        reversed_dates = con.execute(
            f"""
            SELECT COUNT(*)
            FROM {pq}
            WHERE srch_ci IS NOT NULL
              AND srch_co IS NOT NULL
              AND srch_co < srch_ci
            """
        ).fetchone()[0]

        date_results.append({
            "file": str(relative),
            "column": "stay_date_order",
            "minimum_date": None,
            "maximum_date": None,
            "invalid_dates": reversed_dates
        })

save_report("row_count_validation.csv", row_results)
save_report("numeric_validation.csv", numeric_results)
save_report("final_date_validation.csv", date_results)
save_report("flag_validation.csv", flag_results)

con.close()

print("\n========== FINAL VALIDATION SUMMARY ==========")

print("Files validated:", len(files))
print("Row count matches:", sum(r["row_count_match"] for r in row_results))
print("Numeric checks:", len(numeric_results))
print("Date checks:", len(date_results))
print("Flag checks:", len(flag_results))

print("\nReports generated:")
for name in [
    "row_count_validation.csv",
    "numeric_validation.csv",
    "final_date_validation.csv",
    "flag_validation.csv"
]:
    print(f"reports/{name}")

print("\nFINAL VALIDATION COMPLETE")
