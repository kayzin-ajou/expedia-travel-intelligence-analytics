from pathlib import Path
import duckdb

DB = Path("database/expedia_analytics.duckdb")
OUT = Path("reports/sql_analysis")
SQL_DIR = Path("sql/duckdb")

OUT.mkdir(parents=True, exist_ok=True)
SQL_DIR.mkdir(parents=True, exist_ok=True)

if not DB.exists():
    raise SystemExit("ERROR: Warehouse database not found.")

con = duckdb.connect(str(DB))
con.execute("SET memory_limit='2GB'")
con.execute("SET threads=4")
con.execute("SET preserve_insertion_order=false")
con.execute("CREATE SCHEMA IF NOT EXISTS analytics")

sql_log = []
created = []

def qi(name):
    return '"' + name.replace('"', '""') + '"'

def columns(view):
    return {
        row[0] for row in
        con.execute(f"DESCRIBE SELECT * FROM {view}").fetchall()
    }

def create_table(name, query):
    statement = (
        f"CREATE OR REPLACE TABLE analytics.{qi(name)} AS\n{query}"
    )

    con.execute(statement)
    sql_log.append(statement + ";")

    output = OUT / f"{name}.csv"
    output.unlink(missing_ok=True)

    output_sql = str(output.resolve()).replace("\\", "\\\\").replace("'", "''")

    con.execute(
        f"COPY analytics.{qi(name)} TO '{output_sql}' "
        "(FORMAT CSV, HEADER, DELIMITER ',')"
    )

    count = con.execute(
        f"SELECT COUNT(*) FROM analytics.{qi(name)}"
    ).fetchone()[0]

    created.append((name, count, output))
    print(f"PASS: {name} | {count:,} rows", flush=True)

def check_view(view):
    try:
        return columns(view)
    except Exception as e:
        raise SystemExit(f"ERROR: Cannot access {view}: {e}")

print("\n========== DATASET A: PERSONALIZED SEARCH ==========")

A = "search.train"
a = check_view(A)

if {"srch_id", "click_bool", "booking_bool"}.issubset(a):

    click = "COALESCE(TRY_CAST(click_bool AS BIGINT), 0)"
    booking = "COALESCE(TRY_CAST(booking_bool AS BIGINT), 0)"

    gross = (
        "SUM(CASE WHEN booking_flag = 1 "
        "THEN COALESCE(TRY_CAST(gross_bookings_usd AS DOUBLE), 0) "
        "ELSE 0 END) AS gross_booking_value"
        if "gross_bookings_usd" in a
        else "CAST(NULL AS DOUBLE) AS gross_booking_value"
    )

    create_table("search_kpis", f"""
        WITH base AS (
            SELECT
                srch_id,
                {click} AS click_flag,
                {booking} AS booking_flag
                {", TRY_CAST(gross_bookings_usd AS DOUBLE) AS gross_bookings_usd" if "gross_bookings_usd" in a else ""}
            FROM {A}
        )
        SELECT
            COUNT(DISTINCT srch_id) AS total_searches,
            COUNT(*) AS total_impressions,
            SUM(click_flag) AS clicked_impressions,
            SUM(booking_flag) AS booked_impressions,
            COUNT(DISTINCT CASE WHEN click_flag = 1 THEN srch_id END)
                AS searches_with_click,
            COUNT(DISTINCT CASE WHEN booking_flag = 1 THEN srch_id END)
                AS searches_with_booking,
            ROUND(100.0 * SUM(click_flag) / NULLIF(COUNT(*), 0), 4)
                AS impression_ctr_pct,
            ROUND(100.0 * SUM(booking_flag) / NULLIF(COUNT(*), 0), 4)
                AS booking_per_impression_pct,
            ROUND(
                100.0 * COUNT(DISTINCT CASE WHEN booking_flag = 1 THEN srch_id END)
                / NULLIF(COUNT(DISTINCT srch_id), 0), 4
            ) AS search_booking_rate_pct,
            {gross}
        FROM base
    """)

    session_gross = (
        ", SUM(CASE WHEN booking_flag = 1 "
        "THEN COALESCE(gross_bookings_usd, 0) ELSE 0 END) "
        "AS gross_booking_value"
        if "gross_bookings_usd" in a else ""
    )

    create_table("search_session_summary", f"""
        WITH base AS (
            SELECT
                srch_id,
                {click} AS click_flag,
                {booking} AS booking_flag
                {", TRY_CAST(gross_bookings_usd AS DOUBLE) AS gross_bookings_usd" if "gross_bookings_usd" in a else ""}
            FROM {A}
        )
        SELECT
            srch_id,
            COUNT(*) AS impressions,
            SUM(click_flag) AS clicks,
            SUM(booking_flag) AS bookings,
            MAX(click_flag) AS has_click,
            MAX(booking_flag) AS has_booking
            {session_gross}
        FROM base
        GROUP BY srch_id
    """)

    if "position" in a:
        create_table("search_position_performance", f"""
            SELECT
                TRY_CAST(position AS BIGINT) AS search_position,
                COUNT(*) AS impressions,
                SUM({click}) AS clicks,
                SUM({booking}) AS bookings,
                ROUND(100.0 * AVG({click}), 4) AS ctr_pct,
                ROUND(100.0 * AVG({booking}), 4) AS booking_rate_pct
            FROM {A}
            WHERE TRY_CAST(position AS BIGINT) IS NOT NULL
            GROUP BY 1
            ORDER BY 1
        """)

    if "price_usd" in a:
        create_table("search_price_deciles", f"""
            WITH priced AS (
                SELECT
                    TRY_CAST(price_usd AS DOUBLE) AS price,
                    {click} AS click_flag,
                    {booking} AS booking_flag,
                    NTILE(10) OVER (
                        ORDER BY TRY_CAST(price_usd AS DOUBLE)
                    ) AS price_decile
                FROM {A}
                WHERE TRY_CAST(price_usd AS DOUBLE) IS NOT NULL
            )
            SELECT
                price_decile,
                COUNT(*) AS impressions,
                ROUND(MIN(price), 2) AS min_price,
                ROUND(MAX(price), 2) AS max_price,
                ROUND(AVG(price), 2) AS avg_price,
                ROUND(100.0 * AVG(click_flag), 4) AS ctr_pct,
                ROUND(100.0 * AVG(booking_flag), 4) AS booking_rate_pct
            FROM priced
            GROUP BY price_decile
            ORDER BY price_decile
        """)

    if "prop_starrating" in a:
        create_table("search_hotel_rating_performance", f"""
            SELECT
                prop_starrating,
                COUNT(*) AS impressions,
                ROUND(100.0 * AVG({click}), 4) AS ctr_pct,
                ROUND(100.0 * AVG({booking}), 4) AS booking_rate_pct
            FROM {A}
            WHERE prop_starrating IS NOT NULL
            GROUP BY prop_starrating
            ORDER BY prop_starrating
        """)

    if "promotion_flag" in a:
        create_table("search_promotion_performance", f"""
            SELECT
                promotion_flag,
                COUNT(*) AS impressions,
                SUM({click}) AS clicks,
                SUM({booking}) AS bookings,
                ROUND(100.0 * AVG({click}), 4) AS ctr_pct,
                ROUND(100.0 * AVG({booking}), 4) AS booking_rate_pct
            FROM {A}
            GROUP BY promotion_flag
            ORDER BY promotion_flag
        """)

else:
    raise SystemExit("ERROR: Required Dataset A columns are missing.")

print("\n========== DATASET B: HOTEL RECOMMENDATIONS ==========")

B = "recommendations.train"
b = check_view(B)

if "is_booking" not in b:
    raise SystemExit("ERROR: Dataset B is missing is_booking.")

booking_b = "COALESCE(TRY_CAST(is_booking AS BIGINT), 0)"

search_count = (
    "COUNT(DISTINCT srch_id) AS distinct_searches"
    if "srch_id" in b else "NULL AS distinct_searches"
)

user_count = (
    "COUNT(DISTINCT user_id) AS distinct_users"
    if "user_id" in b else "NULL AS distinct_users"
)

create_table("recommendation_kpis", f"""
    SELECT
        COUNT(*) AS event_records,
        {search_count},
        {user_count},
        SUM({booking_b}) AS booking_events,
        COUNT(*) - SUM({booking_b}) AS non_booking_events,
        ROUND(100.0 * AVG({booking_b}), 4)
            AS booking_event_share_pct
    FROM {B}
""")

if "hotel_cluster" in b:
    create_table("recommendation_cluster_performance", f"""
        SELECT
            hotel_cluster,
            COUNT(*) AS event_records,
            SUM({booking_b}) AS booking_events,
            ROUND(100.0 * AVG({booking_b}), 4)
                AS booking_event_share_pct
            {", COUNT(DISTINCT user_id) AS distinct_users" if "user_id" in b else ""}
        FROM {B}
        GROUP BY hotel_cluster
        ORDER BY booking_events DESC, event_records DESC
    """)

if "srch_destination_id" in b:
    create_table("recommendation_destination_performance", f"""
        SELECT
            srch_destination_id,
            COUNT(*) AS event_records,
            SUM({booking_b}) AS booking_events,
            ROUND(100.0 * AVG({booking_b}), 4)
                AS booking_event_share_pct
            {", COUNT(DISTINCT user_id) AS distinct_users" if "user_id" in b else ""}
        FROM {B}
        WHERE srch_destination_id IS NOT NULL
        GROUP BY srch_destination_id
        ORDER BY event_records DESC
    """)

if "date_time" in b:
    create_table("recommendation_monthly_performance", f"""
        SELECT
            DATE_TRUNC(
                'month', TRY_CAST(date_time AS TIMESTAMP)
            ) AS activity_month,
            COUNT(*) AS event_records,
            SUM({booking_b}) AS booking_events,
            ROUND(100.0 * AVG({booking_b}), 4)
                AS booking_event_share_pct
        FROM {B}
        WHERE TRY_CAST(date_time AS TIMESTAMP) IS NOT NULL
        GROUP BY 1
        ORDER BY 1
    """)

for segment in ["is_mobile", "is_package", "channel"]:
    if segment in b:
        create_table(f"recommendation_{segment}_performance", f"""
            SELECT
                {qi(segment)} AS segment_value,
                COUNT(*) AS event_records,
                SUM({booking_b}) AS booking_events,
                ROUND(100.0 * AVG({booking_b}), 4)
                    AS booking_event_share_pct
            FROM {B}
            GROUP BY {qi(segment)}
            ORDER BY event_records DESC
        """)

# Save the executed SQL for reproducibility.
sql_file = SQL_DIR / "06_business_analysis.sql"
sql_file.write_text(
    "\n\n".join(sql_log) + "\n",
    encoding="utf-8"
)

print("\n========== ANALYSIS SUMMARY ==========")

for name, count, path in created:
    print(f"{name}: {count:,} rows | {path}")

print(f"\nSQL source: {sql_file}")
print(f"Result directory: {OUT}")

con.close()

print("\nSUCCESS: SQL BUSINESS ANALYSIS COMPLETE")
