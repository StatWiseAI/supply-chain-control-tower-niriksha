# AI-Powered Supply Chain Control Tower

An end-to-end Business Intelligence project: SQL/Python data pipeline →
machine learning models → Power BI dashboard → Streamlit AI agent
companion app, deployed publicly via GitHub + Streamlit Community Cloud.

> 🎓 **Students:** start with [`docs/STEP_BY_STEP_GUIDE.md`](docs/STEP_BY_STEP_GUIDE.md) —
> it walks through every step below in order, including exact commands.

## Business problem

A manufacturing company collects operational data across departments,
making it hard for managers to spot inventory shortages, supplier delays,
logistics bottlenecks, and declining service levels. This project builds a
centralized Control Tower that answers:

- Which suppliers deliver on time?
- Which warehouse has the highest inventory turnover?
- Which products have the highest profit margin?
- Which products are at risk of stockout?
- Which regions generate the most revenue?
- Which customers generate the highest sales?
- What is the demand forecast for the next three months?
- Which transportation routes have the highest delays?

## Repository structure

```
supply_chain_bi/
├── data/
│   ├── supply_chain_orders.csv        # raw dataset (generated)
│   └── powerbi/                       # cleaned star-schema + ML outputs
│       ├── fact_orders.csv
│       ├── dim_product.csv
│       ├── dim_supplier.csv
│       ├── dim_warehouse.csv
│       ├── dim_date.csv
│       ├── kpi_supplier_performance.csv
│       ├── kpi_monthly_summary.csv
│       ├── stockout_risk_scores.csv
│       ├── supplier_clusters.csv
│       └── forecast_demand.csv
├── src/
│   ├── etl/
│   │   ├── generate_dataset.py        # builds the raw dataset
│   │   └── build_powerbi_tables.py    # cleans data, builds star schema + KPI tables
│   └── models/
│       ├── demand_forecasting.py      # Gradient Boosting: 3-month demand forecast
│       ├── stockout_risk_model.py     # Random Forest: stockout risk classification
│       └── supplier_performance_clustering.py  # K-Means: supplier tiering
├── streamlit_app/
│   └── app.py                         # AI agent companion app
├── powerbi/
│   └── POWER_BI_GUIDE.md              # data model, relationships, DAX measures
├── docs/
│   └── STEP_BY_STEP_GUIDE.md          # full student walkthrough
├── requirements.txt
├── .streamlit/secrets.toml.example
└── .gitignore
```

## Pipeline overview

```
generate_dataset.py  →  supply_chain_orders.csv  (raw, has some missing data on purpose)
        │
        ▼
build_powerbi_tables.py  →  cleaned star schema (fact + dims) + KPI helper tables
        │
        ├──► demand_forecasting.py             →  forecast_demand.csv
        ├──► stockout_risk_model.py            →  stockout_risk_scores.csv
        └──► supplier_performance_clustering.py →  supplier_clusters.csv
        │
        ▼
data/powerbi/*.csv  ──►  Power BI dashboard  AND  Streamlit AI agent app
```

## Quick start

```bash
pip install -r requirements.txt
python src/etl/generate_dataset.py
python src/etl/build_powerbi_tables.py
python src/models/demand_forecasting.py
python src/models/stockout_risk_model.py
python src/models/supplier_performance_clustering.py
streamlit run streamlit_app/app.py
```

Then open Power BI Desktop and follow `powerbi/POWER_BI_GUIDE.md` to build
the dashboard from the files in `data/powerbi/`.

## What students write vs. what's provided

| Component | Who does it |
|---|---|
| Data generation & cleaning scripts | Provided |
| ML models (forecasting, classification, clustering) | Provided |
| Power BI dashboard (visuals, DAX, layout, storytelling) | **Student** |
| Streamlit app UI polish / extra questions the agent should handle | **Student** (optional extension) |
| GitHub repo setup, commits, deployment | **Student** |
| Business insights & recommendations write-up | **Student** |

## License

Course material — for educational use within this Business Intelligence
course only.
