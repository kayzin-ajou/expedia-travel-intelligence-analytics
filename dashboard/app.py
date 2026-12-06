from pathlib import Path

import pandas as pd
import streamlit as st
import plotly.express as px

# ==================================================
# CONFIGURATION
# ==================================================

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"

st.set_page_config(
    page_title="Expedia | Travel Intelligence",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .block-container {
        max-width: none;
        padding: 3rem 6rem 3rem 6rem;
    }

    [data-testid="stSidebar"] {
        background: #F3F6F9;
        min-width: 248px;
        max-width: 248px;
        border-right: 1px solid #D9E0E7;
    }

    [data-testid="stSidebar"] > div:first-child {
        padding: 1.3rem 1.15rem;
    }

    [data-testid="stSidebar"] h2 {
        font-size: 1.65rem !important;
        line-height: 1.25;
        color: #263238;
    }

    [data-testid="stSidebar"] hr {
        margin: 2.5rem 0;
        border-color: #D5DDE5;
    }

    [data-testid="stMetric"] {
        background: transparent;
        border: none;
        padding: 0;
    }

    [data-testid="stMetricLabel"] {
        font-size: 0.95rem;
        color: #344054;
    }

    [data-testid="stMetricValue"] {
        font-size: 2.25rem;
        color: #263238;
        font-weight: 450;
    }

    h1 {
        font-size: 2.8rem !important;
        font-weight: 750 !important;
        color: #263238;
        letter-spacing: -1.2px;
    }

    h2, h3 {
        color: #263238;
        font-weight: 650;
    }

    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: #344054;
        line-height: 1.8;
    }

    hr {
        border-color: #E1E6EC;
    }
</style>
""", unsafe_allow_html=True)


# ==================================================
# DATA LOADING
# ==================================================

@st.cache_data(show_spinner=False)
def load_csv(filename):

    path = DATA / filename

    if not path.exists():
        return pd.DataFrame()

    try:
        return pd.read_csv(path, low_memory=False)
    except Exception:
        return pd.DataFrame()


def has_data(df):
    return df is not None and not df.empty


def to_number(value):

    try:
        result = float(value)

        if pd.isna(result):
            return None

        return result

    except (ValueError, TypeError):
        return None


def format_value(value, unit="decimal"):

    number = to_number(value)

    if number is None:
        return "N/A"

    if unit == "count":
        return f"{int(number):,}"

    if unit == "percent":
        return f"{number:,.2f}%"

    return f"{number:,.4f}"


def get_kpis():

    df = load_csv("executive_kpis.csv")

    if not has_data(df):
        return pd.DataFrame()

    return df


def get_kpi(dataset, metric):

    df = get_kpis()

    if not has_data(df):
        return None, "decimal"

    row = df[
        (df["dataset"] == dataset) &
        (df["metric"] == metric)
    ]

    if row.empty:
        return None, "decimal"

    return (
        row.iloc[0]["value"],
        row.iloc[0].get("unit", "decimal")
    )


def metric_cards(items):

    cols = st.columns(len(items))

    for col, item in zip(cols, items):

        label, dataset, metric = item

        value, unit = get_kpi(dataset, metric)

        col.metric(
            label,
            format_value(value, unit)
        )


def show_table(df, title=None, limit=100):

    if title:
        st.subheader(title)

    if not has_data(df):
        st.info("This analysis is not available in the current dataset.")
        return

    st.dataframe(
        df.head(limit),
        width="stretch",
        hide_index=True
    )


def show_chart(
    df,
    x,
    y,
    title,
    chart_type="line",
    height=390
):

    if not has_data(df):
        st.info("Chart data is not available.")
        return

    if x not in df.columns:
        st.info(f"Required dimension is unavailable: {x}")
        return

    metrics = [
        column for column in y
        if column in df.columns
    ]

    if not metrics:
        st.info("Required metrics are unavailable.")
        return

    data = df.copy()

    for column in metrics:
        data[column] = pd.to_numeric(
            data[column], errors="coerce"
        )

    if x == "activity_month":
        data[x] = pd.to_datetime(
            data[x], errors="coerce"
        )

    data = data.dropna(subset=[x])

    if data.empty:
        st.info("No valid records for this chart.")
        return

    labels = {
        column: column.replace("_", " ").title()
        for column in [x] + metrics
    }

    if chart_type == "bar":

        fig = px.bar(
            data,
            x=x,
            y=metrics,
            barmode="group",
            title=title,
            labels=labels,
            color_discrete_sequence=["#168477", "#4472C4"]
        )

    elif chart_type == "scatter":

        fig = px.scatter(
            data,
            x=x,
            y=metrics[0],
            title=title,
            labels=labels,
            color_discrete_sequence=["#168477"]
        )

    else:

        fig = px.line(
            data,
            x=x,
            y=metrics,
            markers=True,
            title=title,
            labels=labels,
            color_discrete_sequence=["#168477", "#4472C4"]
        )

    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=15, r=15, t=55, b=15),
        legend_title_text="",
        hovermode="x unified",
        font=dict(family="Arial", size=12)
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )


def show_segment(filename, title, metrics):

    df = load_csv(filename)

    if not has_data(df):
        st.info(
            f"{title}: This segment is not available "
            "in the current dataset."
        )
        return

    st.markdown(f"### {title}")

    available = [
        m for m in metrics if m in df.columns
    ]

    if available:
        show_chart(
            df,
            "segment_value",
            available,
            title,
            "bar"
        )

    show_table(df, limit=30)


def section_header(title, description=None):

    st.subheader(title)

    if description:
        st.caption(description)


# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

st.sidebar.markdown("## Expedia<br>Analytics", unsafe_allow_html=True)

st.sidebar.caption("Navigation")

pages = [
    "Executive Overview",
    "Search Performance",
    "Customer Segments",
    "Recommendation Analytics",
    "Machine Learning",
    "Data & Methodology"
]

page = st.sidebar.radio(
    "Navigation",
    pages,
    index=0,
    label_visibility="collapsed"
)

st.sidebar.divider()

st.sidebar.markdown("**Dataset**")
st.sidebar.markdown("Expedia Official")
st.sidebar.markdown("Competition Data")

st.sidebar.markdown("**Period**")
st.sidebar.markdown("Historical Data")

st.sidebar.divider()

# PAGE 1: EXECUTIVE OVERVIEW
# ==================================================

if page == "Executive Overview":

    st.title("Expedia Travel Analytics")

    st.caption(
        "Search Performance & Hotel Recommendation Intelligence"
    )

    metric_cards([
        ("Search Sessions", "Personalized Search", "total_searches"),
        ("Impressions", "Personalized Search", "total_impressions"),
        ("Clicked Impressions", "Personalized Search", "clicked_impressions"),
        ("Booking Rate", "Personalized Search", "search_booking_rate_pct"),
    ])

    st.markdown("## Search Performance")

    show_chart(
        load_csv("search_position.csv"),
        "search_position",
        ["ctr_pct", "booking_rate_pct"],
        "Search Performance by Position"
    )

# ==================================================
# PAGE 2: SEARCH PERFORMANCE
# ==================================================

elif page == "Search Performance":

    st.title("Search Performance Analytics")

    st.caption(
        "Understanding hotel search exposure, clicks, bookings, "
        "pricing and ranking behavior."
    )

    metric_cards([
        ("Search Sessions", "Personalized Search", "total_searches"),
        ("Impressions", "Personalized Search", "total_impressions"),
        ("CTR", "Personalized Search", "impression_ctr_pct"),
        ("Booking Rate", "Personalized Search", "search_booking_rate_pct"),
    ])

    tabs = st.tabs([
        "Ranking",
        "Pricing",
        "Hotel Performance",
        "Booking Behavior",
        "Destinations"
    ])

    with tabs[0]:

        section_header(
            "Search Ranking Performance",
            "Click-through and booking performance by hotel result position."
        )

        df = load_csv("search_position.csv")

        show_chart(
            df,
            "search_position",
            ["ctr_pct", "booking_rate_pct"],
            "Position Performance"
        )

        show_table(df, "Position-Level Metrics", 50)

    with tabs[1]:

        section_header(
            "Price Analysis",
            "Hotel search performance across price deciles."
        )

        df = load_csv("search_pricing.csv")

        show_chart(
            df,
            "price_decile",
            ["ctr_pct", "booking_rate_pct"],
            "Price Decile Performance"
        )

        show_table(df, "Price Decile Metrics", 20)

    with tabs[2]:

        left, right = st.columns(2)

        with left:

            show_chart(
                load_csv("search_ratings.csv"),
                "prop_starrating",
                ["ctr_pct", "booking_rate_pct"],
                "Hotel Rating Performance",
                "bar"
            )

        with right:

            show_chart(
                load_csv("search_promotions.csv"),
                "promotion_flag",
                ["ctr_pct", "booking_rate_pct"],
                "Promotion Performance",
                "bar"
            )

        show_table(
            load_csv("search_ratings.csv"),
            "Hotel Rating Metrics"
        )

    with tabs[3]:

        left, right = st.columns(2)

        with left:

            show_chart(
                load_csv("search_booking_window.csv"),
                "booking_window_group",
                ["booking_per_impression_pct"],
                "Booking Window Performance",
                "bar"
            )

        with right:

            show_chart(
                load_csv("search_stay_duration.csv"),
                "stay_duration_group",
                ["booking_per_impression_pct"],
                "Length of Stay Performance",
                "bar"
            )

        show_table(
            load_csv("search_booking_window.csv"),
            "Booking Window Metrics"
        )

    with tabs[4]:

        df = load_csv("search_destinations.csv")

        show_chart(
            df,
            "srch_destination_id",
            ["bookings"],
            "Top Search Destinations",
            "bar"
        )

        show_table(df, "Destination Performance", 100)


# ==================================================
# PAGE 3: CUSTOMER SEGMENTATION
# ==================================================

elif page == "Customer Segments":

    st.title("Customer Behavior & Segmentation")

    st.caption(
        "Compare observed search and recommendation behavior "
        "across available customer segments."
    )

    st.markdown("## Personalized Search")

    st.caption(
        "The search dataset is analyzed using impression-level outcomes."
    )

    left, right = st.columns(2)

    with left:

        show_segment(
            "search_mobile.csv",
            "Search Device Segmentation",
            ["ctr_pct", "booking_per_impression_pct"]
        )

    with right:

        show_segment(
            "search_package.csv",
            "Search Package Segmentation",
            ["ctr_pct", "booking_per_impression_pct"]
        )

    st.divider()

    st.markdown("## Hotel Recommendations")

    st.caption(
        "Recommendation data uses event-level booking indicators."
    )

    show_segment(
        "recommendation_mobile.csv",
        "Recommendation Device Segmentation",
        ["booking_event_share_pct"]
    )

    show_segment(
        "recommendation_package.csv",
        "Recommendation Package Segmentation",
        ["booking_event_share_pct"]
    )

    show_segment(
        "recommendation_channel.csv",
        "Recommendation Channel Segmentation",
        ["booking_event_share_pct"]
    )

    st.info(
        "The two datasets have different observation units. "
        "Their segment rates should not be treated as directly equivalent."
    )


# ==================================================
# PAGE 4: RECOMMENDATION ANALYTICS
# ==================================================

elif page == "Recommendation Analytics":

    st.title("Hotel Recommendation Analytics")

    st.caption(
        "Destination patterns, hotel cluster popularity "
        "and recommendation baseline evaluation."
    )

    metric_cards([
        ("Event Records", "Hotel Recommendations", "event_records"),
        ("Distinct Searches", "Hotel Recommendations", "distinct_searches"),
        ("Distinct Users", "Hotel Recommendations", "distinct_users"),
        ("Booking Event Share", "Hotel Recommendations", "booking_event_share_pct"),
    ])

    st.divider()

    section_header(
        "Recommendation Model Performance",
        "Temporal holdout validation of the destination-aware popularity baseline."
    )

    metrics = load_csv("recommendation_metrics.csv")

    if has_data(metrics):

        cols = st.columns(3)

        for col, metric_name in zip(
            cols,
            ["Hit Rate@5", "MRR@5", "NDCG@5"]
        ):

            row = metrics[metrics["metric"] == metric_name]

            if not row.empty:
                col.metric(
                    metric_name,
                    format_value(row.iloc[0]["value"])
                )

        show_table(metrics, "Recommendation Evaluation Metrics")

    else:
        st.info("Recommendation evaluation metrics unavailable.")

    st.divider()

    tabs = st.tabs([
        "Hotel Clusters",
        "Destinations",
        "Monthly Trends",
        "Customer Segments"
    ])

    with tabs[0]:

        df = load_csv("recommendation_clusters.csv")

        if has_data(df):

            if "event_records" in df.columns:
                df = df.sort_values(
                    "event_records",
                    ascending=False
                ).head(20)

        show_chart(
            df,
            "hotel_cluster",
            ["event_records", "booking_events"],
            "Hotel Cluster Popularity",
            "bar"
        )

        show_table(df, "Hotel Cluster Results", 30)

    with tabs[1]:

        df = load_csv("recommendation_destinations.csv")

        if has_data(df):
            df = df.head(30)

        show_chart(
            df,
            "srch_destination_id",
            ["event_records", "booking_events"],
            "Destination Performance",
            "bar"
        )

        show_table(df, "Destination Results", 100)

    with tabs[2]:

        df = load_csv("recommendation_trends.csv")

        show_chart(
            df,
            "activity_month",
            ["event_records", "booking_events"],
            "Monthly Recommendation Events"
        )

        show_table(df, "Monthly Trend Data", 100)

    with tabs[3]:

        show_segment(
            "recommendation_mobile.csv",
            "Mobile",
            ["booking_event_share_pct"]
        )

        show_segment(
            "recommendation_package.csv",
            "Package",
            ["booking_event_share_pct"]
        )

        show_segment(
            "recommendation_channel.csv",
            "Channel",
            ["booking_event_share_pct"]
        )


# ==================================================
# PAGE 5: MACHINE LEARNING
# ==================================================

elif page == "Machine Learning":

    st.title("Machine Learning Performance")

    st.caption(
        "Click prediction, booking prediction and hotel recommendation evaluation."
    )

    ml = load_csv("ml_model_metrics.csv")

    if has_data(ml):

        st.markdown("## Classification Models")

        if "target" in ml.columns:

            for _, row in ml.iterrows():

                label = str(row["target"]).replace("_", " ").title()

                cols = st.columns(4)

                cols[0].metric(
                    f"{label} ROC-AUC",
                    format_value(row.get("roc_auc"))
                )

                cols[1].metric(
                    "PR-AUC",
                    format_value(row.get("average_precision"))
                )

                cols[2].metric(
                    "Brier Score",
                    format_value(row.get("brier_score"))
                )

                cols[3].metric(
                    "NDCG@5",
                    format_value(row.get("model_ndcg_at_5"))
                )

        metrics_to_plot = [
            m for m in ["roc_auc", "average_precision"]
            if m in ml.columns
        ]

        if metrics_to_plot:

            melted = ml.melt(
                id_vars=["target"],
                value_vars=metrics_to_plot,
                var_name="metric",
                value_name="score"
            )

            show_chart(
                melted,
                "target",
                ["score"],
                "Classification Model Metrics",
                "bar"
            )

        show_table(ml, "Classification Evaluation Results")

    else:
        st.warning("Classification metrics are not available.")

    st.divider()

    st.markdown("## Hotel Recommendation Model")

    rec = load_csv("recommendation_metrics.csv")

    show_table(rec, "Recommendation Evaluation")

    st.divider()

    st.markdown("## Statistical Significance")

    stats = load_csv("statistical_tests.csv")

    if has_data(stats):

        show_table(stats, "Chi-Square & Cramér's V Results", 100)

        st.caption(
            "P-values measure statistical evidence of association. "
            "Cramér's V describes association strength. "
            "Neither establishes causality."
        )

    else:
        st.info("Statistical test results are unavailable.")


# ==================================================
# PAGE 6: DATA & METHODOLOGY
# ==================================================

elif page == "Data & Methodology":

    st.title("Data & Methodology")

    st.caption(
        "Data sources, analytical definitions, validation "
        "and project limitations."
    )

    st.markdown("## Data Sources")

    st.markdown("""
    **Dataset A — Expedia Personalized Hotel Search**

    Historical hotel search-result observations used for search,
    click, booking and hotel performance analysis.

    **Dataset B — Expedia Hotel Recommendations**

    Historical user search and hotel-cluster interaction events
    used for destination-aware recommendation analysis.
    """)

    st.divider()

    st.markdown("## Data Catalog")

    catalog = load_csv("tableau_data_catalog.csv")

    show_table(catalog, "Published Analytical Data Files", 100)

    st.divider()

    st.markdown("## Metric Definitions")

    definitions = pd.DataFrame([
        {
            "Metric": "Impression CTR",
            "Definition": "Clicked impressions / total impressions"
        },
        {
            "Metric": "Booking per Impression",
            "Definition": "Booked impressions / total impressions"
        },
        {
            "Metric": "Search Booking Rate",
            "Definition": "Distinct searches with booking / distinct searches"
        },
        {
            "Metric": "Booking Event Share",
            "Definition": "Recommendation booking events / total recommendation events"
        },
        {
            "Metric": "ROC-AUC",
            "Definition": "Classification ranking discrimination metric"
        },
        {
            "Metric": "PR-AUC",
            "Definition": "Area under the precision-recall curve"
        },
        {
            "Metric": "Hit Rate@5",
            "Definition": "Share of validation events with actual cluster in top five"
        },
        {
            "Metric": "MRR@5",
            "Definition": "Mean reciprocal rank of the actual cluster within top five"
        },
        {
            "Metric": "NDCG@5",
            "Definition": "Normalized discounted cumulative gain at five"
        }
    ])

    show_table(definitions)

    st.divider()

    st.markdown("## Analytical Limitations")

    st.markdown("""
    - The two Expedia datasets are analyzed independently.
    - Search impression metrics and recommendation event metrics
      use different denominators.
    - Hotel cluster identifiers are anonymized categorical IDs.
    - The recommendation model is a popularity-based baseline,
      not a fully personalized collaborative filtering system.
    - Classification results use a sampled search dataset.
    - Recommendation validation uses a temporal holdout sample.
    - Predictive relationships and statistical associations
      do not establish causality.
    - Historical competition data may not represent current
      travel-market conditions.
    """)

    st.divider()

    st.markdown("## Data Redistribution")

    st.caption(
        "This application packages derived analytical aggregates, "
        "not the original raw competition datasets. "
        "Applicable Kaggle competition terms should be checked "
        "before public distribution."
    )


# ==================================================

# PROJECT_LINKS_FOOTER
st.sidebar.markdown("---")

st.sidebar.markdown(
    "[Tableau Dashboard](https://public.tableau.com/app/profile/kay.zin1529/viz/ExpediaTravelIntelligence/ExpediaTravelIntelligence)"
)

st.sidebar.markdown(
    "[GitHub Repository](https://github.com/kayzin-ajou/expedia-travel-intelligence-analytics)"
)
