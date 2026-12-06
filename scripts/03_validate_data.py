from pathlib import Path
import csv
import duckdb

ROOT = Path("data/processed")
REPORTS = Path("reports")
REPORTS.mkdir(exist_ok=True)

files = sorted(ROOT.rglob("*.parquet"))

if not files:
    raise SystemExit("ERROR: No processed Parquet files found.")

con = duckdb.connect()
con.execute("SET memory_limit='2GB'")
con.execute("SET threads=4")
con.execute("SET preserve_insertion_order=false")

duplicate_results = []
date_results = []
row_results = []

for i, path in enumerate(files, 1):

    print(f"\n[{i}/{len(files)}] Validating {path}", flush=True)

    p = str(path.resolve()).replace("\\", "\\\\").replace("'", "''")
    source = f"read_parquet('{p}')"

    schema = con.execute(
        f"DESCRIBE SELECT * FROM {source}"
    ).fetchall()

    columns = [r[0] for r in schema]
    escaped_columns = [
        '"' + c.replace('"', '""') + '"'
        for c in columns
    ]

    row_count = con.execute(
        f"SELECT COUNT(*) FROM {source}"
    ).fetchone()[0]

    # Hash-based duplicate candidate detection.
    fields = ", ".join(
        f"c{i} := {column}"
        for i, column in enumerate(escaped_columns)
    )

    hash_count = con.execute(
        f"""
        SELECT COUNT(DISTINCT hash(struct_pack({fields})))
        FROM {source}
        """
    ).fetchone()[0]

    candidates = row_count - hash_count
    exact_duplicates = None

    # Confirm candidates with full-row comparison.
    if candidates > 0:

        print("Confirming duplicate candidates...", flush=True)

        group_columns = ", ".join(escaped_columns)

        exact_duplicates = con.execute(
            f"""
            SELECT COALESCE(SUM(n - 1), 0)
            FROM (
                SELECT COUNT(*) AS n, {group_columns}
                FROM {source}
                GROUP BY {group_columns}
                HAVING COUNT(*) > 1
            )
            """
        ).fetchone()[0]

    duplicate_results.append({
        "file": str(path),
        "rows": row_count,
        "duplicate_candidates": candidates,
        "confirmed_duplicate_rows": exact_duplicates
    })

    row_results.append({
        "file": str(path),
        "rows": row_count,
        "columns": len(columns),
        "size_mb": round(path.stat().st_size / (1024**2), 2)
    })

    print(f"Rows: {row_count:,}", flush=True)
    print(f"Duplicate candidates: {candidates:,}", flush=True)
    print(f"Confirmed duplicates: {exact_duplicates}", flush=True)

    # Validate original and converted date columns.
    for column in ["date_time", "srch_ci", "srch_co"]:

        if column not in columns or f"{column}_raw" not in columns:
            continue

        raw = '"' + f"{column}_raw" + '"'
        typed = '"' + column + '"'

        invalid = con.execute(
            f"""
            SELECT COUNT(*)
            FROM {source}
            WHERE {raw} IS NOT NULL
              AND {typed} IS NULL
            """
        ).fetchone()[0]

        samples = con.execute(
            f"""
            SELECT DISTINCT {raw}
            FROM {source}
            WHERE {raw} IS NOT NULL
              AND {typed} IS NULL
            LIMIT 5
            """
        ).fetchall()

        date_results.append({
            "file": str(path),
            "column": column,
            "invalid_count": invalid,
            "invalid_samples": " | ".join(str(x[0]) for x in samples)
        })

        print(f"{column} invalid dates: {invalid:,}", flush=True)

def save_csv(name, rows):
    if not rows:
        return

    with (REPORTS / name).open(
        "w", newline="", encoding="utf-8-sig"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

save_csv("duplicate_validation.csv", duplicate_results)
save_csv("date_validation.csv", date_results)
save_csv("processed_data_inventory.csv", row_results)

con.close()

print("\n========== VALIDATION COMPLETE ==========")
print("reports/duplicate_validation.csv")
print("reports/date_validation.csv")
print("reports/processed_data_inventory.csv")
