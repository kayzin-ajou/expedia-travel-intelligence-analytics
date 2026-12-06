from pathlib import Path
import csv
import duckdb
import time

ROOT = Path("data/staging")
REPORTS = Path("reports")
REPORTS.mkdir(exist_ok=True)

files = sorted(ROOT.rglob("*.csv"))

if not files:
    raise SystemExit("ERROR: No staged CSV files found.")

con = duckdb.connect()
con.execute("SET memory_limit='2GB'")
con.execute("SET threads=4")
con.execute("SET preserve_insertion_order=false")

quality_rows = []
schema_rows = []

print(f"Found {len(files)} CSV files.", flush=True)

for index, path in enumerate(files, 1):
    started = time.time()

    print(f"\n[{index}/{len(files)}] Inspecting: {path}", flush=True)

    escaped = str(path.resolve()).replace("\\", "\\\\").replace("'", "''")

    source = (
        f"read_csv_auto('{escaped}', "
        "sample_size=10000, "
        "all_varchar=true, "
        "ignore_errors=false, "
        "null_padding=true)"
    )

    schema = con.execute(
        f"DESCRIBE SELECT * FROM {source}"
    ).fetchall()

    columns = [(row[0], row[1]) for row in schema]

    for name, dtype in columns:
        schema_rows.append({
            "file": str(path),
            "column": name,
            "data_type": dtype
        })

    expressions = ["COUNT(*) AS row_count"]

    for i, (name, _) in enumerate(columns):
        identifier = '"' + name.replace('"', '""') + '"'
        expressions.append(
            f'COUNT(*) FILTER (WHERE {identifier} IS NULL) AS null_{i}'
        )

    query = (
        f"SELECT {', '.join(expressions)} FROM {source}"
    )

    result = con.execute(query).fetchone()

    row_count = int(result[0])
    null_counts = [int(x) for x in result[1:]]

    total_nulls = sum(null_counts)
    total_cells = row_count * len(columns)

    quality_rows.append({
        "file": str(path),
        "size_mb": round(path.stat().st_size / (1024**2), 2),
        "row_count": row_count,
        "column_count": len(columns),
        "null_cells": total_nulls,
        "null_percentage": round(
            total_nulls / total_cells * 100, 4
        ) if total_cells else 0
    })

    print(f"Rows: {row_count:,}", flush=True)
    print(f"Columns: {len(columns)}", flush=True)
    print(f"Null cells: {total_nulls:,}", flush=True)

    nonzero = [
        (columns[i][0], count)
        for i, count in enumerate(null_counts)
        if count > 0
    ]

    for name, count in sorted(
        nonzero, key=lambda x: x[1], reverse=True
    )[:10]:
        print(f"  Missing: {name} = {count:,}", flush=True)

    print(
        f"Completed in {time.time() - started:.1f} seconds",
        flush=True
    )

def save_csv(filename, rows):
    if not rows:
        return

    with (REPORTS / filename).open(
        "w", newline="", encoding="utf-8-sig"
    ) as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0].keys())
        )
        writer.writeheader()
        writer.writerows(rows)

save_csv("data_quality_profile.csv", quality_rows)
save_csv("data_schema.csv", schema_rows)

con.close()

print("\n========== QUALITY PROFILE COMPLETE ==========")
print("reports/data_quality_profile.csv")
print("reports/data_schema.csv")
