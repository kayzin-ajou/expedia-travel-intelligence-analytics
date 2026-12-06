from pathlib import Path
import duckdb
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import chi2_contingency

DB = Path("database/expedia_analytics.duckdb")
OUT = Path("reports/python_eda")
FIG = Path("reports/figures")

OUT.mkdir(parents=True, exist_ok=True)
FIG.mkdir(parents=True, exist_ok=True)

if not DB.exists():
    raise SystemExit("ERROR: Warehouse database not found.")

con = duckdb.connect(str(DB), read_only=True)
con.execute("SET memory_limit='2GB'")
con.execute("SET threads=4")

available = {
    r[0] for r in con.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'analytics'
    """).fetchall()
}

print("\n========== PYTHON EDA ==========")
print("Available analytics tables:", len(available))

def get_table(name):
    if name not in available:
        return None
    return con.execute(
        f'SELECT * FROM analytics."{name}"'
    ).df()

# --------------------------------------------------
# 1. Export KPI summaries
# --------------------------------------------------

for name in ["search_kpis", "recommendation_kpis"]:

    df = get_table(name)

    if df is not None:
        df.to_csv(
            OUT / f"{name}_summary.csv",
            index=False
        )
        print(f"PASS: {name} summary")

# --------------------------------------------------
# 2. Visualization specifications
# --------------------------------------------------

chart_specs = [
    ("search_position_performance",
     "search_position",
     ["ctr_pct", "booking_rate_pct"],
     "Search Position vs Performance",
     "line", 40),

    ("search_price_deciles",
     "price_decile",
     ["ctr_pct", "booking_rate_pct"],
     "Price Decile vs Booking Performance",
     "line", 10),

    ("search_hotel_rating_performance",
     "prop_starrating",
     ["ctr_pct", "booking_rate_pct"],
     "Hotel Rating vs Booking Performance",
     "bar", 20),

    ("search_promotion_performance",
     "promotion_flag",
     ["ctr_pct", "booking_rate_pct"],
     "Promotion Performance",
     "bar", 20),

    ("search_is_mobile_segmentation",
     "segment_value",
     ["booking_per_impression_pct",
      "search_booking_rate_pct"],
     "Search Device Segmentation",
     "bar", 20),

    ("search_is_package_segmentation",
     "segment_value",
     ["booking_per_impression_pct",
      "search_booking_rate_pct"],
     "Search Package Segmentation",
     "bar", 20),

    ("search_booking_window_analysis",
     "booking_window_group",
     ["booking_per_impression_pct"],
     "Booking Window Analysis",
     "bar", 20),

    ("search_stay_duration_analysis",
     "stay_duration_group",
     ["booking_per_impression_pct"],
     "Length of Stay Analysis",
     "bar", 20),

    ("search_top_destinations",
     "srch_destination_id",
     ["bookings"],
     "Top Search Destinations",
     "bar", 15),

    ("recommendation_monthly_performance",
     "activity_month",
     ["booking_event_share_pct"],
     "Monthly Recommendation Trends",
     "line", 36),

    ("recommendation_cluster_performance",
     "hotel_cluster",
     ["event_records", "booking_events"],
     "Hotel Cluster Performance",
     "bar", 15),

    ("recommendation_destination_performance",
     "srch_destination_id",
     ["event_records", "booking_events"],
     "Destination Performance",
     "bar", 15),

    ("recommendation_is_mobile_segmentation",
     "segment_value",
     ["booking_event_share_pct"],
     "Recommendation Device Segmentation",
     "bar", 20),

    ("recommendation_is_package_segmentation",
     "segment_value",
     ["booking_event_share_pct"],
     "Recommendation Package Segmentation",
     "bar", 20),

    ("recommendation_channel_segmentation",
     "segment_value",
     ["booking_event_share_pct"],
     "Recommendation Channel Segmentation",
     "bar", 20),

    ("recommendation_checkin_lead_time",
     "lead_time_group",
     ["booking_event_share_pct"],
     "Check-in Lead Time Analysis",
     "bar", 20),

    ("recommendation_stay_duration_analysis",
     "stay_duration_group",
     ["booking_event_share_pct"],
     "Recommendation Stay Duration",
     "bar", 20),
]

charts_created = []

for table, x, metrics, title, chart_type, limit in chart_specs:

    df = get_table(table)

    if df is None:
        continue

    if x not in df.columns:
        continue

    metrics = [m for m in metrics if m in df.columns]

    if not metrics:
        continue

    df = df.copy()

    if x == "activity_month":
        df[x] = pd.to_datetime(df[x], errors="coerce")
        df = df.dropna(subset=[x]).sort_values(x)
    else:
        if table in {
            "search_position_performance",
            "search_price_deciles",
            "search_hotel_rating_performance"
        }:
            df = df.sort_values(x)

        elif table in {
            "search_top_destinations",
            "recommendation_cluster_performance",
            "recommendation_destination_performance"
        }:
            sort_col = "event_records" if "event_records" in df.columns else metrics[0]
            df = df.sort_values(sort_col, ascending=False)

    df = df.head(limit)

    for metric in metrics:
        df[metric] = pd.to_numeric(
            df[metric], errors="coerce"
        )

    df = df.dropna(subset=metrics, how="all")

    if df.empty:
        continue

    fig, ax = plt.subplots(figsize=(10, 5))

    if chart_type == "line":

        for metric in metrics:
            ax.plot(
                df[x], df[metric],
                marker="o",
                label=metric
            )

        ax.legend()

    elif len(metrics) > 1:

        df.plot(
            kind="bar",
            x=x,
            y=metrics,
            ax=ax
        )

        ax.legend()

    else:

        ax.bar(
            df[x].astype(str),
            df[metrics[0]]
        )

    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.set_xlabel(x.replace("_", " ").title())
    ax.set_ylabel("Percentage" if all(
        "pct" in m for m in metrics
    ) else "Observed Value")

    ax.tick_params(axis="x", rotation=45)

    fig.tight_layout()

    filename = f"{table}.png"
    fig.savefig(FIG / filename, dpi=160)
    plt.close(fig)

    charts_created.append(filename)

    print(f"CHART: {filename}", flush=True)

# --------------------------------------------------
# 3. Statistical tests
# --------------------------------------------------

print("\n========== STATISTICAL ANALYSIS ==========")

test_rows = []
segment_rows = []

def test_association(dataset, view, segment, outcome, outcome_name):

    view_columns = {
        row[0] for row in
        con.execute(f"DESCRIBE SELECT * FROM {view}").fetchall()
    }

    missing = [
        column for column in (segment, outcome)
        if column not in view_columns
    ]

    if missing:
        print(
            f"SKIP: {dataset} | {segment} | "
            f"Missing columns: {missing}",
            flush=True
        )
        return

    query = f"""
        SELECT
            COALESCE(CAST("{segment}" AS VARCHAR), 'Unknown')
                AS segment,
            COUNT(*) AS total,
            SUM(
                CASE
                    WHEN TRY_CAST("{outcome}" AS BIGINT) = 1
                    THEN 1 ELSE 0
                END
            ) AS successes
        FROM {view}
        GROUP BY 1
        ORDER BY 1
    """

    df = con.execute(query).df()

    if len(df) < 2:
        print(f"SKIP: {dataset} | {segment} | Insufficient categories")
        return

    observed = []

    for _, row in df.iterrows():

        total = int(row["total"])
        successes = int(row["successes"])
        failures = total - successes

        observed.append([successes, failures])

        segment_rows.append({
            "dataset": dataset,
            "segment": segment,
            "category": row["segment"],
            "outcome": outcome_name,
            "total": total,
            "successes": successes,
            "success_rate_pct": round(
                100 * successes / total, 4
            ) if total else None
        })

    observed = np.array(observed, dtype=np.int64)

    if observed.shape[0] < 2 or observed.sum() == 0:
        return

    chi2, p, dof, expected = chi2_contingency(
        observed, correction=False
    )

    n = observed.sum()
    k = min(observed.shape[0] - 1, observed.shape[1] - 1)

    cramers_v = (
        np.sqrt(chi2 / (n * k))
        if k > 0 else 0
    )

    test_rows.append({
        "dataset": dataset,
        "segment": segment,
        "outcome": outcome_name,
        "observations": int(n),
        "categories": int(observed.shape[0]),
        "chi_square": round(float(chi2), 4),
        "degrees_of_freedom": int(dof),
        "p_value": float(p),
        "cramers_v": round(float(cramers_v), 6),
        "minimum_expected_count": round(
            float(expected.min()), 2
        ),
        "interpretation": (
            "Statistically significant association"
            if p < 0.05
            else "Not statistically significant"
        )
    })

    print(
        f"{dataset} | {segment} | {outcome_name} "
        f"| p={p:.4g} | V={cramers_v:.4f}",
        flush=True
    )

# Personalized search: impression-level outcomes.
for segment in ["is_mobile", "is_package", "channel"]:

    for outcome in ["click_bool", "booking_bool"]:

        test_association(
            "Personalized Search",
            "search.train",
            segment,
            outcome,
            "click" if outcome == "click_bool" else "booking"
        )

# Recommendations: event-level booking indicator.
for segment in ["is_mobile", "is_package", "channel"]:

    test_association(
        "Hotel Recommendations",
        "recommendations.train",
        segment,
        "is_booking",
        "booking_event"
    )

pd.DataFrame(test_rows).to_csv(
    OUT / "statistical_tests.csv",
    index=False
)

pd.DataFrame(segment_rows).to_csv(
    OUT / "segment_metrics.csv",
    index=False
)

# --------------------------------------------------
# 4. EDA summary
# --------------------------------------------------

summary = [
    "# Expedia Python EDA & Statistical Analysis",
    "",
    "## Analysis Method",
    "",
    "- DuckDB: scalable aggregation",
    "- Pandas: analytical data handling",
    "- Matplotlib: visual exploration",
    "- SciPy: chi-square tests",
    "",
    "## Generated Visualizations",
    ""
]

for chart in charts_created:
    summary.append(f"- `{chart}`")

summary.extend([
    "",
    "## Statistical Testing",
    "",
    "Chi-square tests examine associations between customer",
    "segments and observed click or booking outcomes.",
    "",
    "Cramer's V reports association strength.",
    "P-values do not establish practical importance or causality.",
    "",
    "## Interpretation Limitations",
    "",
    "- Search outcomes are impression-level measures.",
    "- Recommendation outcomes are event-level measures.",
    "- The two datasets are analyzed independently.",
    "- Statistical significance can occur with very small effects",
    "  when sample sizes are large.",
    "- Observational associations do not prove causation.",
    "",
    "## Output Files",
    "",
    "- `statistical_tests.csv`",
    "- `segment_metrics.csv`",
    "- `search_kpis_summary.csv`",
    "- `recommendation_kpis_summary.csv`",
    "- `reports/figures/*.png`",
])

(OUT / "eda_summary.md").write_text(
    "\n".join(summary),
    encoding="utf-8"
)

con.close()

print("\n========== PYTHON EDA COMPLETE ==========")
print("Charts generated:", len(charts_created))
print("Statistical tests:", len(test_rows))
print("Segment records:", len(segment_rows))
print("EDA report:", OUT / "eda_summary.md")
print("Figures:", FIG)
