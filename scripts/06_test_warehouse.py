import duckdb
from pathlib import Path

db = Path("database/expedia_analytics.duckdb")

if not db.exists():
    raise SystemExit("ERROR: Warehouse database not found.")

con = duckdb.connect(str(db), read_only=True)

print("\n========== EXPEDIA WAREHOUSE ==========")
print("Database:", db.resolve())

print("\n========== WAREHOUSE CATALOG ==========")

tables = con.execute("""
    SELECT dataset, table_name, row_count, column_count
    FROM metadata.warehouse_catalog
    ORDER BY dataset, table_name
""").fetchall()

for row in tables:
    print(
        f"{row[0]}.{row[1]} | "
        f"Rows: {row[2]:,} | "
        f"Columns: {row[3]}"
    )

print("\n========== VIEW CONNECTION TEST ==========")

for dataset, table, expected_rows, columns in tables:

    name = f'"{dataset}"."{table}"'

    schema = con.execute(
        f"DESCRIBE SELECT * FROM {name}"
    ).fetchall()

    sample = con.execute(
        f"SELECT * FROM {name} LIMIT 3"
    ).fetchall()

    print(f"\n{dataset}.{table}")
    print("Columns:", len(schema))
    print("Sample records:", len(sample))

    print("First 8 columns:")
    for column in schema[:8]:
        print(f"  {column[0]}: {column[1]}")

    print("First 3 records (first 5 values):")
    for record in sample:
        print(tuple(str(v)[:35] for v in record[:5]))

print("\n========== METADATA TEST ==========")

print("Catalog records:", len(tables))

print("\nSUCCESS: ALL WAREHOUSE VIEWS CONNECTED")

con.close()
