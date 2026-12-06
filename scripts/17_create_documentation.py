from pathlib import Path
import pandas as pd
import joblib

BASE = Path.cwd()

DOCS = BASE / "docs"
DOCS.mkdir(exist_ok=True)


def read_csv(path):
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def fmt(value):
    try:
        return f"{float(value):.5f}"
    except (ValueError, TypeError):
        return "N/A"


# --------------------------------------------------
# DATA CATALOG
# --------------------------------------------------

catalog = read_csv(
    BASE / "reports/tableau_data/tableau_data_catalog.csv"
)

lines = [
    "# Data Catalog",
    "",
    "## Analytical Data Sources",
    "",
    "The following files contain derived analytical outputs.",
    "Original competition datasets are not included in the deployment package.",
    "",
    "| File | Source | Rows | Columns |",
    "|---|---|---:|---:|"
]

if not catalog.empty:

    for _, row in catalog.iterrows():

        lines.append(
            f"| {row['file']} | {row['source']} | "
            f"{int(row['rows']):,} | {int(row['columns'])} |"
        )

else:
    lines.append("| Catalog unavailable | N/A | N/A | N/A |")

lines.extend([
    "",
    "## Data Handling",
    "",
    "- Raw competition files remain local.",
    "- Analytical outputs are exported as CSV.",
    "- DuckDB provides the analytical warehouse.",
    "- The Streamlit application reads derived CSV files.",
    "- Search and recommendation datasets are analyzed independently.",
    ""
])

(DOCS / "DATA_CATALOG.md").write_text(
    "\n".join(lines),
    encoding="utf-8"
)


# --------------------------------------------------
# MODEL CARD
# --------------------------------------------------

ml = read_csv(
    BASE / "reports/python_eda/ml_model_metrics.csv"
)

rec = read_csv(
    BASE / "reports/recommendations/recommendation_baseline_metrics.csv"
)

model_lines = [
    "# Expedia Machine Learning Model Card",
    "",
    "## 1. Model Overview",
    "",
    "This project includes three predictive and ranking components:",
    "",
    "1. Hotel Click Prediction",
    "2. Hotel Booking Prediction",
    "3. Destination-aware Hotel Recommendation",
    "",
    "## 2. Classification Models",
    "",
    "| Target | ROC-AUC | PR-AUC | Brier Score |",
    "|---|---:|---:|---:|"
]

if not ml.empty:

    for _, row in ml.iterrows():

        model_lines.append(
            f"| {row['target']} | "
            f"{fmt(row.get('roc_auc'))} | "
            f"{fmt(row.get('average_precision'))} | "
            f"{fmt(row.get('brier_score'))} |"
        )

model_lines.extend([
    "",
    "## 3. Recommendation Evaluation",
    "",
    "| Metric | Observed Value |",
    "|---|---:|"
])

if not rec.empty:

    for _, row in rec.iterrows():

        model_lines.append(
            f"| {row['metric']} | {fmt(row['value'])} |"
        )

model_lines.extend([
    "",
    "## 4. Validation Methodology",
    "",
    "- Classification models use search-session group-based validation.",
    "- Click and booking outcomes are modeled separately.",
    "- Recommendation evaluation uses a temporal holdout.",
    "- Recommendation results are compared with a global popularity baseline.",
    "",
    "## 5. Limitations",
    "",
    "- Classification results are based on a sampled search dataset.",
    "- Existing search position is included as a classification feature.",
    "- Recommendation uses a popularity-based baseline rather than a fully personalized collaborative filtering model.",
    "- Validation results are internal project evaluations, not official Kaggle competition scores.",
    "- Statistical association and predictive performance do not establish causality.",
    "- Historical competition data may not represent current travel-market conditions.",
    "",
    "## 6. Model Artifacts",
    "",
    "- `models/expedia_click_model.joblib`",
    "- `models/expedia_booking_model.joblib`",
    "",
    "Detailed metrics are available in `reports/python_eda/` and `reports/recommendations/`.",
    ""
])

(DOCS / "MODEL_CARD.md").write_text(
    "\n".join(model_lines),
    encoding="utf-8"
)


# --------------------------------------------------
# README
# --------------------------------------------------

readme = """# Expedia Travel Intelligence Analytics

End-to-end analytics project examining hotel search behavior,
booking outcomes, customer segmentation, hotel recommendations,
and machine learning performance using official Expedia competition datasets.

## Project Overview

The project investigates two related but independently analyzed datasets.

### 1. Personalized Hotel Search

Official source:

https://www.kaggle.com/competitions/expedia-personalized-sort/data

Business focus:

- Hotel search impressions
- Search ranking performance
- Click-through behavior
- Booking conversion
- Hotel pricing and ratings
- Search and booking behavior

### 2. Hotel Recommendations

Official source:

https://www.kaggle.com/competitions/expedia-hotel-recommendations/data

Business focus:

- Hotel recommendation events
- Destination behavior
- Hotel cluster popularity
- Booking behavior
- Destination-aware hotel recommendations

## Analytical Workflow

1. Official data collection
2. Data inspection and quality validation
3. Data cleaning and preparation
4. DuckDB analytical warehouse
5. SQL business analysis
6. Python exploratory data analysis
7. Statistical analysis
8. Click and booking prediction
9. Hotel recommendation baseline
10. Excel business reporting
11. Streamlit analytics application
12. Automated testing and documentation

## Technology Stack

- Python
- Pandas and NumPy
- DuckDB
- SQL
- Scikit-learn
- SciPy
- Matplotlib
- Plotly
- Streamlit
- Excel and openpyxl
- Tableau Public

## Machine Learning

Three analytical components are included:

- Click Prediction
- Booking Prediction
- Destination-aware Hotel Recommendation

Classification performance is evaluated using ROC-AUC,
Precision-Recall AUC and Brier Score.

Recommendation performance is evaluated using Hit Rate@5,
MRR@5 and NDCG@5.

See `docs/MODEL_CARD.md` for measured results and limitations.

## Streamlit Application

The application provides six analytical sections:

1. Executive Overview
2. Search Performance
3. Customer Segments
4. Recommendation Analytics
5. Machine Learning
6. Data & Methodology

The application uses derived analytical CSV files.
Visitors do not need to upload datasets.

### Run Locally

```bash
cd ~/data_analysis/project5

python -m venv .venv
source .venv/bin/activate

pip install -r dashboard/requirements.txt

streamlit run dashboard/app.py
```

Local address:

http://localhost:8501

## Project Structure

```text
project5/
├── data/
│   ├── raw/
│   └── staging/
├── database/
│   └── expedia_analytics.duckdb
├── sql/
├── scripts/
├── notebooks/
├── models/
├── reports/
│   ├── excel/
│   ├── python_eda/
│   ├── recommendations/
│   └── tableau_data/
├── dashboard/
│   ├── app.py
│   ├── requirements.txt
│   ├── .streamlit/
│   └── data/
├── tests/
├── docs/
├── README.md
└── .gitignore
```

## Data Governance

The original competition datasets are subject to Kaggle competition
terms and access restrictions.

Raw competition data is not included in the public application package.

Only selected derived analytical outputs are packaged for the
Streamlit application. Applicable dataset and competition terms
must be reviewed before public redistribution.

## Methodological Limitations

- The datasets are historical competition datasets.
- Search and recommendation observations are analyzed separately.
- Click and booking prediction are not causal models.
- The recommendation baseline is not a fully personalized recommender.
- Internal validation metrics are not official competition leaderboard scores.
- Historical behavior does not necessarily represent current travel demand.

## Documentation

- `docs/DATA_CATALOG.md`
- `docs/MODEL_CARD.md`
- `reports/python_eda/final_model_evaluation.md`
- `reports/excel/Expedia_Business_Analytics_Report.xlsx`

## Testing

Run automated tests:

```bash
python -m pytest tests/test_project5.py -v
```

"""

(BASE / "README.md").write_text(
    readme,
    encoding="utf-8"
)

print("SUCCESS: Documentation generated")

for path in [
    BASE / "README.md",
    DOCS / "DATA_CATALOG.md",
    DOCS / "MODEL_CARD.md"
]:
    print(path.relative_to(BASE), path.stat().st_size, "bytes")
