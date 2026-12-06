from pathlib import Path
import duckdb
import csv

DB = Path("database/expedia_analytics.duckdb")
OUT = Path("reports/sql_analysis")
OUT.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(str(DB), read_only=True)

available = {
    row[0] for row in con.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'analytics'
    """).fetchall()
}

required = {"search_kpis", "recommendation_kpis"}

missing = required - available
if missing:
    raise SystemExit(f"ERROR: Missing analysis tables: {missing}")

report = [
    "# Expedia Business Analytics — SQL Findings",
    "",
    "## 1. Executive Overview",
    "",
    "This report summarizes measured results from the Expedia SQL analysis.",
    "All findings are descriptive and do not establish causal relationships.",
    "",
    "## 2. Personalized Hotel Search",
    ""
]

def read_table(name, limit=10):
    if name not in available:
        return None, []

    query = f'SELECT * FROM analytics."{name}" LIMIT {limit}'
    result = con.execute(query)
    columns = [x[0] for x in result.description]
    rows = result.fetchall()
    return columns, rows

def fmt(value):
    if value is None:
        return "N/A"
    if isinstance(value, float):
        return f"{value:,.4f}"
    if isinstance(value, int):
        return f"{value:,}"
    return str(value)

def add_table(name, title, limit=10, sort_description=None):
    columns, rows = read_table(name, limit)

    if columns is None:
        report.append(f"### {title}")
        report.append("")
        report.append("Analysis table not available.")
        report.append("")
        return []

    report.append(f"### {title}")
    report.append("")

    if not rows:
        report.append("No records available.")
        report.append("")
        return []

    report.append("| " + " | ".join(columns) + " |")
    report.append("| " + " | ".join(["---"] * len(columns)) + " |")

    for row in rows:
        report.append(
            "| " + " | ".join(fmt(x) for x in row) + " |"
        )

    report.append("")
    return rows

def add_kpi_findings(name, title):
    columns, rows = read_table(name, 1)

    report.append(f"### {title}")
    report.append("")

    if not rows:
        report.append("No KPI records available.")
        report.append("")
        return

    for column, value in zip(columns, rows[0]):
        report.append(f"- **{column}:** {fmt(value)}")

    report.append("")

    return dict(zip(columns, rows[0]))

def add_best_observation(table, title, metric, description):
    if table not in available:
        return

    columns, rows = read_table(table, 1000)
    if not rows or metric not in columns:
        return

    index = columns.index(metric)
    valid = [
        row for row in rows
        if isinstance(row[index], (int, float))
    ]

    if not valid:
        return

    best = max(valid, key=lambda x: x[index])

    report.append(
        f"- **{title}:** {description}: "
        f"{fmt(best[index])} "
        f"({', '.join(f'{columns[i]}={fmt(v)}' for i,v in enumerate(best) if i != index)})"
    )

    report.append("")

search_kpis = add_kpi_findings(
    "search_kpis", "Search & Booking KPIs"
)

add_table(
    "search_position_performance",
    "Search Ranking Performance",
    10
)

add_table(
    "search_price_deciles",
    "Price Decile Analysis",
    10
)

add_table(
    "search_hotel_rating_performance",
    "Hotel Rating Performance",
    20
)

add_table(
    "search_promotion_performance",
    "Promotion Performance",
    20
)

add_table(
    "search_is_mobile_segmentation",
    "Search Device Segmentation",
    20
)

add_table(
    "search_is_package_segmentation",
    "Search Package Segmentation",
    20
)

add_table(
    "search_booking_window_analysis",
    "Booking Window Analysis",
    20
)

add_table(
    "search_stay_duration_analysis",
    "Length of Stay Analysis",
    20
)

add_table(
    "search_top_destinations",
    "Top Search Destinations",
    10
)

report.extend([
    "## 3. Hotel Recommendation Analytics",
    ""
])

recommendation_kpis = add_kpi_findings(
    "recommendation_kpis",
    "Recommendation Dataset KPIs"
)

add_table(
    "recommendation_cluster_performance",
    "Hotel Cluster Performance — Top 10",
    10
)

add_table(
    "recommendation_destination_performance",
    "Destination Performance — Top 10",
    10
)

add_table(
    "recommendation_monthly_performance",
    "Monthly Recommendation Events",
    24
)

add_table(
    "recommendation_is_mobile_segmentation",
    "Mobile Segmentation",
    20
)

add_table(
    "recommendation_is_package_segmentation",
    "Package Segmentation",
    20
)

add_table(
    "recommendation_channel_segmentation",
    "Channel Segmentation",
    20
)

report.extend([
    "## 4. Evidence-Based Business Findings",
    "",
    "The following observations are generated from the measured aggregates.",
    ""
])

add_best_observation(
    "search_position_performance",
    "Search ranking",
    "booking_rate_pct",
    "Highest observed booking rate"
)

add_best_observation(
    "search_price_deciles",
    "Price segmentation",
    "booking_rate_pct",
    "Highest observed booking rate"
)

add_best_observation(
    "search_hotel_rating_performance",
    "Hotel ratings",
    "booking_rate_pct",
    "Highest observed booking rate"
)

add_best_observation(
    "recommendation_cluster_performance",
    "Hotel recommendation",
    "booking_event_share_pct",
    "Highest observed booking-event share"
)

report.extend([
    "## 5. Business Recommendations",
    "",
    "Recommendations should be developed after reviewing the measured segment differences.",
    "",
    "1. **Search relevance:** Investigate positions with stronger booking performance and validate ranking quality.",
    "2. **Pricing:** Review price segments with different booking rates while controlling for hotel and market mix.",
    "3. **Customer experience:** Compare mobile, package and channel segments before prioritizing UX changes.",
    "4. **Recommendation strategy:** Evaluate popular hotel clusters and recommendation coverage using a separate ranking model.",
    "5. **Destination strategy:** Investigate high-volume destinations and differences in booking-event share.",
    "",
    "These are investigation priorities, not proven causal interventions.",
    "",
    "## 6. Analytical Limitations",
    "",
    "- Dataset A and Dataset B originate from separate competitions and are not directly joined.",
    "- Dataset A search-result observations are not equivalent to all Expedia website visits.",
    "- Impression-level booking rate and search-level booking conversion rate use different denominators.",
    "- Dataset B booking-event share is not a customer conversion rate.",
    "- Hotel cluster IDs are categorical identifiers, not hotel names.",
    "- Observational differences do not prove that price, rank or promotion caused a booking.",
    "- Historical data may not represent current travel-market behavior.",
    "",
    "## 7. Reproducibility",
    "",
    "- DuckDB: `database/expedia_analytics.duckdb`",
    "- SQL source: `sql/duckdb/06_business_analysis.sql`",
    "- Advanced SQL: `sql/duckdb/07_advanced_segmentation.sql`",
    "- Results: `reports/sql_analysis/`",
    ""
])

report_path = OUT / "business_insights.md"
report_path.write_text("\n".join(report), encoding="utf-8")

# Export KPI summary separately.
summary = []

for dataset, values in [
    ("Personalized Search", search_kpis),
    ("Hotel Recommendations", recommendation_kpis)
]:
    if values:
        for metric, value in values.items():
            summary.append({
                "dataset": dataset,
                "metric": metric,
                "value": value
            })

with (OUT / "business_kpi_summary.csv").open(
    "w", newline="", encoding="utf-8-sig"
) as f:
    writer = csv.DictWriter(
        f, fieldnames=["dataset", "metric", "value"]
    )
    writer.writeheader()
    writer.writerows(summary)

con.close()

print("\n========== BUSINESS INSIGHTS COMPLETE ==========")
print("Report:", report_path)
print("KPI summary:", OUT / "business_kpi_summary.csv")
print("Available analysis tables:", len(available))
print("KPI records exported:", len(summary))
