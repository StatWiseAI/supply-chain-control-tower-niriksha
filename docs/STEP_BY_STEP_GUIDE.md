# Step-by-Step Implementation Guide

Follow these parts in order. Each part tells you exactly what to run, what
you should see, and what you're expected to add yourself.

---

## Part 0 — Prerequisites

Install once:
- [Python 3.10+](https://www.python.org/downloads/)
- [Git](https://git-scm.com/downloads)
- [Power BI Desktop](https://powerbi.microsoft.com/desktop/) (Windows only;
  Mac users can use a lab PC or Power BI Service in-browser)
- A free [Anthropic Console](https://console.anthropic.com/) account (for
  the AI agent's API key)
- A GitHub account, and access to the class Organization (instructor will
  invite you)

---

## Part 1 — Get your repo

1. Go to the class Organization and find the template repo.
2. Click **"Use this template" → "Create a new repository"**. Name it
   `supply-chain-controltower-<your-lastname>`.
3. Clone it locally:
   ```bash
   git clone https://github.com/<org-name>/supply-chain-controltower-<your-lastname>.git
   cd supply-chain-controltower-<your-lastname>
   ```
4. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

---

## Part 2 — Build the data pipeline

Run these **in order** — each step depends on the previous one's output.

```bash
# 1. Generate the raw dataset (~9,000 order lines, 2023-2025)
python src/etl/generate_dataset.py

# 2. Clean it and build the Power BI-ready star schema
python src/etl/build_powerbi_tables.py
```

Check: `data/supply_chain_orders.csv` and a new `data/powerbi/` folder with
7 CSV files should now exist.

**What to understand (you'll be asked about this):** open
`src/etl/build_powerbi_tables.py` and read the comments. Notice it prints
missing-value counts *before and after* cleaning — always verify actual
missing-data numbers on the file in front of you rather than trusting a
teammate's earlier notes, since they can go stale the moment the data
changes.

---

## Part 3 — Run the ML models

You do **not** need to write any modeling code — it's provided and
already tuned for this dataset. Run each script and read its printed
output; you'll reference these numbers (accuracy, ROC-AUC, feature
importance) in your final presentation.

```bash
python src/models/demand_forecasting.py
python src/models/stockout_risk_model.py
python src/models/supplier_performance_clustering.py
```

Each one prints a short report to the console AND writes a CSV to
`data/powerbi/` that your dashboard and AI agent will use.

| Script | Question it answers | Method |
|---|---|---|
| `demand_forecasting.py` | What is demand for the next 3 months? | Gradient Boosting on lag/seasonal features, per category |
| `stockout_risk_model.py` | Which products are at risk of stockout? | Random Forest classifier, order-line grain |
| `supplier_performance_clustering.py` | Which suppliers are reliable vs risky? | K-Means clustering into 3 tiers |

**Your task:** in your write-up, explain in your own words what each
model's top drivers/output mean for the business — you don't need to
modify the code, but you do need to interpret it.

---

## Part 4 — Build the Power BI dashboard

Follow `powerbi/POWER_BI_GUIDE.md` step by step. It tells you:
- Exactly which CSVs to import
- How to connect them (relationships/star schema)
- Every DAX measure you need, ready to paste
- Suggested pages and visuals for each business question

**This part is yours to design** — the guide gives you the data model and
measures, but page layout, chart choice, colors, and storytelling are your
work.

Save your `.pbix` file into the `powerbi/` folder before committing.

---

## Part 5 — Run and deploy the AI agent (Streamlit app)

### 5.1 Get an API key
1. Go to https://console.anthropic.com/settings/keys and create a key.
2. Locally, copy the template and add your key:
   ```bash
   cp .streamlit/secrets.toml.example .streamlit/secrets.toml
   ```
   Then edit `.streamlit/secrets.toml` and paste your key. **This file is
   git-ignored — never commit it.**

### 5.2 Run it locally
```bash
streamlit run streamlit_app/app.py
```
It should open in your browser at `http://localhost:8501` with 5 tabs:
Ask the Agent, Overview, Suppliers, Inventory Risk, Forecast.

Try asking the agent: *"Which suppliers are highest risk?"* — it should
answer using the actual `supplier_clusters.csv` numbers, not a generic
answer.

### 5.3 Deploy publicly on Streamlit Community Cloud
1. Push your code to GitHub (see Part 6 below) — **make sure
   `data/powerbi/*.csv` and `data/supply_chain_orders.csv` are committed**,
   since the deployed app reads them from the repo.
2. Go to https://share.streamlit.io and sign in with GitHub.
3. Click **"New app"**, select your repo, branch `main`, and set the main
   file path to `streamlit_app/app.py`.
4. Under **Advanced settings > Secrets**, paste:
   ```toml
   ANTHROPIC_API_KEY = "sk-ant-your-real-key"
   ```
5. Click **Deploy**. You'll get a public URL like
   `https://your-app-name.streamlit.app` — add this to your README.

**Your task (optional extension for extra credit):** add 1-2 more
questions the agent should be able to answer well by expanding
`build_context_summary()` in `streamlit_app/app.py` with another data
table or a richer summary.

---

## Part 6 — Push everything to GitHub

```bash
git add .
git commit -m "Final submission: pipeline, models, dashboard, AI agent"
git push origin main
```

Read `docs/GITHUB_ARCHITECTURE.md` for the full commit/branch conventions
and what must vs. must not be committed (never commit
`.streamlit/secrets.toml`).

---

## Part 7 — Final deliverables checklist

- [ ] `data/` populated (raw + cleaned + model outputs)
- [ ] Power BI `.pbix` file in `powerbi/`, covering all 8 business
      questions from the proposal
- [ ] Streamlit app runs locally AND is deployed publicly
- [ ] Deployed app link + Power BI link added to top of `README.md`
- [ ] Short write-up (add as `docs/INSIGHTS.md`, ~1 page) answering: what
      did the data show, which model results mattered most, and what
      would you recommend the company do next?
- [ ] Repo pushed to the class GitHub Organization, `main` branch clean
      and working
