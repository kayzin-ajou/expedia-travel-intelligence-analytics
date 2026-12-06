# Expedia Travel Intelligence Analytics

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
