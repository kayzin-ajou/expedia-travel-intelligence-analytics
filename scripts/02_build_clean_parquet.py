from pathlib import Path
import csv
import shutil
import duckdb

STAGING = Path("data/staging")
OUTPUT = Path("data/processed")
REPORTS = Path("reports")

OUTPUT.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

files = sorted(STAGING.rglob("*.csv"))

if not files:
    raise SystemExit("ERROR: No staged CSV files found.")

free_gb = shutil.disk_usage(Path.home()).free / (1024**3)

if free_gb < 4:
    raise SystemExit(
        f"STOP: Only {free_gb:.2f} GB free. "
        "At least 4 GB is required."
    )

con = duckdb.connect()
con.execute("SET memory_limit='2GB'")
con.execute("SET threads=4")
con.execute("SET preserve_insertion_order=false")

date_columns = {"date_time", "srch_ci", "srch_co"}

summary = []
date_issues = []

print(f"CSV files found: {len(files)}", flush=True)

for index, source_path in enumerate(files, 1):

    print(f"\n[{index}/{len(files)}] {source_path}", flush=True)

    source_sql = str(source_path.resolve()).replace("\\", "\\\\").replace("'", "''")

    source = (
        f"read_csv_auto('{source_sql}', "
        "header=true, all_varchar=true, "
        "sample_size=10000, null_padding=true, "
        "ignore_errors=false)"
    )

    schema = con.execute(
        f"DESCRIBE SELECT * FROM {source}"
    ).fetchall()

    columns = [row[0] for row in schema]

    expressions = []
    active_dates = []

    for column in columns:

        name = '"' + column.replace('"', '""') + '"'

        clean = (
            f"CASE WHEN LOWER(TRIM(CAST({name} AS VARCHAR))) "
            "IN ('', 'null', 'none', 'nan', 'n/a', 'na') "
            f"THEN NULL ELSE TRIM(CAST({name} AS VARCHAR)) END"
        )

        if column in date_columns:

            expressions.append(f"{clean} AS {name}")
            expressions.append(f"{clean} AS \"{column}_raw\"")

            if column == "date_time":
                expressions[-2] = (
                    f"TRY_CAST({clean} AS TIMESTAMP) AS {name}"
                )
            else:
                expressions[-2] = (
                    f"TRY_CAST({clean} AS DATE) AS {name}"
                )

            active_dates.append(column)

        else:
            expressions.append(f"{clean} AS {name}")

    relative = source_path.relative_to(STAGING)
    output_dir = OUTPUT / relative.parent
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / f"{source_path.stem}.parquet"
    temp_path = output_dir / f"{source_path.stem}.tmp.parquet"

    temp_path.unlink(missing_ok=True)

    output_sql = str(temp_path.resolve()).replace("\\", "\\\\").replace("'", "''")

    query = (
        f"COPY (SELECT {', '.join(expressions)} FROM {source}) "
        f"TO '{output_sql}' "
        "(FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 100000)"
    )

    con.execute(query)

    temp_path.replace(output_path)

    output_sql = str(output_path.resolve()).replace("\\", "\\\\").replace("'", "''")

    row_count = con.execute(
        f"SELECT COUNT(*) FROM read_parquet('{output_sql}')"
    ).fetchone()[0]

    for column in active_dates:

        raw_name = f'"{column}_raw"'
        typed_name = f'"{column}"'

        invalid_count = con.execute(
            f"""
            SELECT COUNT(*)
            FROM read_parquet('{output_sql}')
            WHERE {raw_name} IS NOT NULL
              AND {typed_name} IS NULL
            """
        ).fetchone()[0]

        date_issues.append({
            "file": str(output_path),
            "column": column,
            "invalid_date_count": invalid_count
        })

    size_mb = output_path.stat().st_size / (1024**2)

    summary.append({
        "source_file": str(source_path),
        "processed_file": str(output_path),
        "rows": row_count,
        "columns": len(columns) + len(active_dates),
        "size_mb": round(size_mb, 2)
    })

    print(f"Rows: {row_count:,}", flush=True)
    print(f"Output: {size_mb:.2f} MB", flush=True)

    if shutil.disk_usage(Path.home()).free < 1 * 1024**3:
        raise SystemExit("STOP: Less than 1 GB storage remaining.")

def save_report(name, rows):
    if not rows:
        return

    with (REPORTS / name).open(
        "w", newline="", encoding="utf-8-sig"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

save_report("cleaning_summary.csv", summary)
save_report("date_conversion_issues.csv", date_issues)

con.close()

print("\n========== CLEANING COMPLETE ==========")
print(f"Processed files: {len(summary)}")
print("Output directory: data/processed/")
print("Reports: reports/cleaning_summary.csv")
print("Reports: reports/date_conversion_issues.csv")
