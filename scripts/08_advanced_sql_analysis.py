from pathlib import Path
import duckdb

DB = Path("database/expedia_analytics.duckdb")
OUT = Path("reports/sql_analysis")
SQL_DIR = Path("sql/duckdb")

OUT.mkdir(parents=True, exist_ok=True)
SQL_DIR.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(DB))
con.execute("SET memory_limit='2GB'")
con.execute("SET threads=4")
con.execute("SET preserve_insertion_order=false")

def cols(view):
    return {
        r[0] for r in
        con.execute(f"DESCRIBE SELECT * FROM {view}").fetchall()
    }

def build(name, query):
    sql = f"CREATE OR REPLACE TABLE analytics.\"{name}\" AS\n{query}"
    con.execute(sql)

    output = (OUT / f"{name}.csv").resolve()
    output_sql = str(output).replace("\\", "\\\\").replace("'", "''")

    con.execute(
        f"COPY analytics.\"{name}\" TO '{output_sql}' "
        "(FORMAT CSV, HEADER)"
    )

    count = con.execute(
        f'SELECT COUNT(*) FROM analytics."{name}"'
    ).fetchone()[0]

    print(f"PASS: {name} | {count:,} rows", flush=True)
    return sql

sql_statements = []

A = "search.train"
a = cols(A)

B = "recommendations.train"
b = cols(B)

click = "COALESCE(TRY_CAST(click_bool AS BIGINT), 0)"
booking_a = "COALESCE(TRY_CAST(booking_bool AS BIGINT), 0)"
booking_b = "COALESCE(TRY_CAST(is_booking AS BIGINT), 0)"

print("\n========== DATASET A: SEARCH SEGMENTATION ==========")

# Device, package and channel segmentation.
for column in ["is_mobile", "is_package", "channel"]:
    if column not in a:
        continue

    query = f"""
        SELECT
            COALESCE(CAST({column} AS VARCHAR), 'Unknown')
                AS segment_value,
            COUNT(*) AS impressions,
            COUNT(DISTINCT srch_id) AS distinct_searches,
            SUM({click}) AS clicks,
            SUM({booking_a}) AS bookings,
            ROUND(100.0 * AVG({click}), 4) AS ctr_pct,
            ROUND(100.0 * AVG({booking_a}), 4)
                AS booking_per_impression_pct,
            ROUND(
                100.0 * COUNT(DISTINCT
                    CASE WHEN {booking_a} = 1 THEN srch_id END)
                / NULLIF(COUNT(DISTINCT srch_id), 0), 4
            ) AS search_booking_rate_pct
        FROM {A}
        GROUP BY 1
        ORDER BY impressions DESC
    """

    sql_statements.append(build(f"search_{column}_segmentation", query))

# Booking window segmentation.
if "srch_booking_window" in a:
    query = f"""
        WITH base AS (
            SELECT
                TRY_CAST(srch_booking_window AS BIGINT) AS days,
                {click} AS click_flag,
                {booking_a} AS booking_flag
            FROM {A}
        )
        SELECT
            CASE
                WHEN days < 0 THEN 'Invalid'
                WHEN days <= 1 THEN '0-1 days'
                WHEN days <= 7 THEN '2-7 days'
                WHEN days <= 30 THEN '8-30 days'
                WHEN days <= 90 THEN '31-90 days'
                ELSE '91+ days'
            END AS booking_window_group,
            COUNT(*) AS impressions,
            ROUND(AVG(days), 2) AS avg_booking_window_days,
            SUM(click_flag) AS clicks,
            SUM(booking_flag) AS bookings,
            ROUND(100.0 * AVG(click_flag), 4) AS ctr_pct,
            ROUND(100.0 * AVG(booking_flag), 4)
                AS booking_per_impression_pct
        FROM base
        GROUP BY 1
        ORDER BY MIN(days)
    """
    sql_statements.append(build("search_booking_window_analysis", query))

# Length of stay segmentation.
if "srch_length_of_stay" in a:
    query = f"""
        WITH base AS (
            SELECT
                TRY_CAST(srch_length_of_stay AS BIGINT) AS nights,
                {click} AS click_flag,
                {booking_a} AS booking_flag
            FROM {A}
        )
        SELECT
            CASE
                WHEN nights <= 0 THEN 'Invalid'
                WHEN nights = 1 THEN '1 night'
                WHEN nights BETWEEN 2 AND 3 THEN '2-3 nights'
                WHEN nights BETWEEN 4 AND 7 THEN '4-7 nights'
                WHEN nights BETWEEN 8 AND 14 THEN '8-14 nights'
                ELSE '15+ nights'
            END AS stay_duration_group,
            COUNT(*) AS impressions,
            SUM(click_flag) AS clicks,
            SUM(booking_flag) AS bookings,
            ROUND(100.0 * AVG(booking_flag), 4)
                AS booking_per_impression_pct
        FROM base
        GROUP BY 1
        ORDER BY MIN(nights)
    """
    sql_statements.append(build("search_stay_duration_analysis", query))

# Destination performance.
if "srch_destination_id" in a:
    query = f"""
        SELECT
            srch_destination_id,
            COUNT(*) AS impressions,
            COUNT(DISTINCT srch_id) AS distinct_searches,
            SUM({click}) AS clicks,
            SUM({booking_a}) AS bookings,
            ROUND(100.0 * AVG({click}), 4) AS ctr_pct,
            ROUND(100.0 * AVG({booking_a}), 4)
                AS booking_per_impression_pct
        FROM {A}
        WHERE srch_destination_id IS NOT NULL
        GROUP BY srch_destination_id
        ORDER BY bookings DESC, impressions DESC
        LIMIT 100
    """
    sql_statements.append(build("search_top_destinations", query))

# Property country performance.
if "prop_country_id" in a:
    query = f"""
        SELECT
            prop_country_id,
            COUNT(*) AS impressions,
            SUM({click}) AS clicks,
            SUM({booking_a}) AS bookings,
            ROUND(100.0 * AVG({click}), 4) AS ctr_pct,
            ROUND(100.0 * AVG({booking_a}), 4)
                AS booking_per_impression_pct
        FROM {A}
        WHERE prop_country_id IS NOT NULL
        GROUP BY prop_country_id
        ORDER BY bookings DESC
        LIMIT 100
    """
    sql_statements.append(build("search_property_country_analysis", query))

print("\n========== DATASET B: CUSTOMER SEGMENTATION ==========")

# Customer device, package and channel.
for column in ["is_mobile", "is_package", "channel"]:
    if column not in b:
        continue

    query = f"""
        SELECT
            COALESCE(CAST({column} AS VARCHAR), 'Unknown')
                AS segment_value,
            COUNT(*) AS event_records,
            COUNT(DISTINCT user_id) AS distinct_users,
            SUM({booking_b}) AS booking_events,
            ROUND(100.0 * AVG({booking_b}), 4)
                AS booking_event_share_pct
        FROM {B}
        GROUP BY 1
        ORDER BY event_records DESC
    """

    sql_statements.append(build(
        f"recommendation_{column}_segmentation", query
    ))

# Destination type analysis.
if "srch_destination_type_id" in b:
    query = f"""
        SELECT
            srch_destination_type_id,
            COUNT(*) AS event_records,
            COUNT(DISTINCT user_id) AS distinct_users,
            SUM({booking_b}) AS booking_events,
            ROUND(100.0 * AVG({booking_b}), 4)
                AS booking_event_share_pct
        FROM {B}
        WHERE srch_destination_type_id IS NOT NULL
        GROUP BY 1
        ORDER BY event_records DESC
    """
    sql_statements.append(build(
        "recommendation_destination_type_analysis", query
    ))

# Check-in lead time.
if {"date_time", "srch_ci"}.issubset(b):
    query = f"""
        WITH base AS (
            SELECT
                DATE_DIFF(
                    'day',
                    CAST(date_time AS DATE),
                    srch_ci
                ) AS lead_days,
                {booking_b} AS booking_flag
            FROM {B}
            WHERE date_time IS NOT NULL
              AND srch_ci IS NOT NULL
        )
        SELECT
            CASE
                WHEN lead_days < 0 THEN 'Invalid'
                WHEN lead_days <= 1 THEN '0-1 days'
                WHEN lead_days <= 7 THEN '2-7 days'
                WHEN lead_days <= 30 THEN '8-30 days'
                WHEN lead_days <= 90 THEN '31-90 days'
                ELSE '91+ days'
            END AS lead_time_group,
            COUNT(*) AS event_records,
            SUM(booking_flag) AS booking_events,
            ROUND(100.0 * AVG(booking_flag), 4)
                AS booking_event_share_pct,
            ROUND(AVG(lead_days), 2) AS avg_lead_days
        FROM base
        GROUP BY 1
        ORDER BY MIN(lead_days)
    """
    sql_statements.append(build(
        "recommendation_checkin_lead_time", query
    ))

# Length of stay from check-in and check-out.
if {"srch_ci", "srch_co"}.issubset(b):
    query = f"""
        WITH base AS (
            SELECT
                DATE_DIFF('day', srch_ci, srch_co) AS stay_nights,
                {booking_b} AS booking_flag
            FROM {B}
            WHERE srch_ci IS NOT NULL
              AND srch_co IS NOT NULL
        )
        SELECT
            CASE
                WHEN stay_nights <= 0 THEN 'Invalid'
                WHEN stay_nights = 1 THEN '1 night'
                WHEN stay_nights BETWEEN 2 AND 3 THEN '2-3 nights'
                WHEN stay_nights BETWEEN 4 AND 7 THEN '4-7 nights'
                WHEN stay_nights BETWEEN 8 AND 14 THEN '8-14 nights'
                ELSE '15+ nights'
            END AS stay_duration_group,
            COUNT(*) AS event_records,
            SUM(booking_flag) AS booking_events,
            ROUND(100.0 * AVG(booking_flag), 4)
                AS booking_event_share_pct,
            ROUND(AVG(stay_nights), 2) AS avg_stay_nights
        FROM base
        GROUP BY 1
        ORDER BY MIN(stay_nights)
    """
    sql_statements.append(build(
        "recommendation_stay_duration_analysis", query
    ))

sql_file = SQL_DIR / "07_advanced_segmentation.sql"
sql_file.write_text(
    "\n\n".join(sql_statements) + "\n",
    encoding="utf-8"
)

print("\n========== ADVANCED SQL SUMMARY ==========")
print("Analysis tables created:", len(sql_statements))
print("SQL source:", sql_file)
print("CSV outputs:", OUT)

con.close()

print("\nSUCCESS: ADVANCED SQL ANALYSIS COMPLETE")
