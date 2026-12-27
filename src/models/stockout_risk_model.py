"""
stockout_risk_model.py
------------------------
Business question answered: "Which products are at risk of stockout?"

Method: Random Forest classifier trained at ORDER-LINE grain (not
pre-aggregated to product level) so the model has enough rows and real
signal to learn from. Label = 1 if that order line's Inventory Quantity
fell below its Reorder Level. Features are things that plausibly drive
stock risk (lead time, order quantity, transportation cost,
category/supplier/warehouse) -- Inventory Quantity and Reorder Level are
excluded from X to avoid leaking the label.

Predictions are then averaged UP to Product ID to give the dashboard a
single risk score per product (0-1) and a Low/Medium/High tier.

Run (AFTER src/etl/build_powerbi_tables.py has been run once):
    python src/models/stockout_risk_model.py

Input:
    data/powerbi/fact_orders.csv   (the cleaned fact table)

Output:
    data/powerbi/stockout_risk_scores.csv
        One row per Product ID with a Stockout_Risk_Score and Risk_Tier
        -> import into Power BI as a conditional-formatted table or a
           risk-tier bar chart on the Inventory page.
    Console: model accuracy / feature importance (for the student's slide)
"""

import os
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

RAW_PATH = "data/powerbi/fact_orders.csv"  # cleaned fact table (run build_powerbi_tables.py first)
OUT_PATH = "data/powerbi/stockout_risk_scores.csv"

df = pd.read_csv(RAW_PATH, parse_dates=["Order Date"])
df["Stockout_Label"] = (df["Inventory Quantity"] < df["Reorder Level"]).astype(int)

feature_cols_num = ["Lead Time", "Sales Quantity", "Transportation Cost"]
feature_cols_cat = ["Product Category", "Supplier", "Warehouse"]

X = df[feature_cols_num + feature_cols_cat]
y = df["Stockout_Label"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y
)

preprocess = ColumnTransformer([
    ("cat", OneHotEncoder(handle_unknown="ignore"), feature_cols_cat),
], remainder="passthrough")

clf = Pipeline([
    ("prep", preprocess),
    ("model", RandomForestClassifier(n_estimators=300, max_depth=8,
                                      min_samples_leaf=20,
                                      class_weight="balanced", random_state=42)),
])
clf.fit(X_train, y_train)

y_pred = clf.predict(X_test)
y_proba = clf.predict_proba(X_test)[:, 1]
print("=== Stockout Risk Model — Test Set Performance (order-line grain) ===")
print(classification_report(y_test, y_pred, digits=3))
print(f"ROC-AUC: {roc_auc_score(y_test, y_proba):.3f}")

# Feature importance (after one-hot expansion) rolled up to original feature names
ohe = clf.named_steps["prep"].named_transformers_["cat"]
ohe_names = ohe.get_feature_names_out(feature_cols_cat)
all_names = list(ohe_names) + feature_cols_num
importances = clf.named_steps["model"].feature_importances_
imp_df = pd.DataFrame({"feature": all_names, "importance": importances})
imp_df["base_feature"] = imp_df["feature"].apply(
    lambda f: next((c for c in feature_cols_cat if f.startswith(c)), f)
)
print("\nTop drivers of stockout risk:")
print(imp_df.groupby("base_feature")["importance"].sum().sort_values(ascending=False))

# Score every order line, then average up to Product ID for the dashboard
df["Stockout_Risk_Score"] = clf.predict_proba(X)[:, 1]

product_risk = df.groupby(["Product ID", "Product Category"]).agg(
    Avg_Lead_Time=("Lead Time", "mean"),
    Avg_Sales_Qty=("Sales Quantity", "mean"),
    Reorder_Level=("Reorder Level", "first"),
    Avg_Inventory=("Inventory Quantity", "mean"),
    Stockout_Risk_Score=("Stockout_Risk_Score", "mean"),
).reset_index()
product_risk["Stockout_Risk_Score"] = product_risk["Stockout_Risk_Score"].round(3)
product_risk["Risk_Tier"] = pd.cut(
    product_risk["Stockout_Risk_Score"],
    bins=[-0.01, 0.40, 0.60, 1.0],
    labels=["Low", "Medium", "High"]
)

os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
product_risk.sort_values("Stockout_Risk_Score", ascending=False).to_csv(OUT_PATH, index=False)
print(f"\nSaved per-product risk scores -> {OUT_PATH}")
print(product_risk["Risk_Tier"].value_counts())
