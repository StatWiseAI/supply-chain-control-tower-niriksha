"""
build_powerbi_tables.py
------------------------
Cleans the raw order-line data and produces a small star schema that Power BI
will import directly (Fact table + Dimension tables + a couple of
pre-aggregated KPI helper tables). This is the file students point Power BI's
"Get Data > Text/CSV" at.

Run:
    python src/etl/build_powerbi_tables.py

Inputs:
    data/supply_chain_orders.csv

Outputs (all in data/powerbi/):
    fact_orders.csv
    dim_product.csv
    dim_supplier.csv
    dim_warehouse.csv
    dim_date.csv
    kpi_supplier_performance.csv
    kpi_monthly_summary.csv
"""

import os
import numpy as np
import pandas as pd

RAW_PATH = "data/supply_chain_orders.csv"
OUT_DIR = "data/powerbi"
os.makedirs(OUT_DIR, exist_ok=True)

df = pd.read_csv(RAW_PATH, parse_dates=["Order Date", "Delivery Date"])

# ---------------------------------------------------------------------------
# 1. Cleaning
#    NOTE: the earlier project draft under-reported how much missing data
#    existed. Always re-check .isna().sum() on the ACTUAL file before writing
#    cleaning steps into a report -- don't assume prior documentation is
#    still accurate once the generator or source data changes.
# ---------------------------------------------------------------------------
missing_before = df.isna().sum()

# Transportation Cost: impute by Warehouse+Lead Time median (cost scales with distance/time)
df["Transportation Cost"] = df.groupby("Warehouse")["Transportation Cost"] \
    .transform(lambda s: s.fillna(s.median()))

# Delivery Date: impute as Order Date + Lead Time where missing
missing_delivery = df["Delivery Date"].isna()
df.loc[missing_delivery, "Delivery Date"] = (
    df.loc[missing_delivery, "Order Date"] +
    pd.to_timedelta(df.loc[missing_delivery, "Lead Time"], unit="D")
)

# Customer Region: fill with the most common region for that Warehouse
mode_region_by_wh = df.groupby("Warehouse")["Customer Region"] \
    .agg(lambda s: s.mode().iloc[0] if not s.mode().empty else "Unknown")
df["Customer Region"] = df.apply(
    lambda r: mode_region_by_wh[r["Warehouse"]] if pd.isna(r["Customer Region"]) else r["Customer Region"],
    axis=1
)

missing_after = df.isna().sum()
print("Missing values BEFORE cleaning:\n", missing_before[missing_before > 0])
print("\nMissing values AFTER cleaning:\n", missing_after[missing_after > 0] if missing_after.sum() else "None")

# ---------------------------------------------------------------------------
# 2. Dimension tables
# ---------------------------------------------------------------------------
dim_product = df[["Product ID", "Product Category", "Reorder Level"]].drop_duplicates("Product ID")
dim_supplier = df[["Supplier"]].drop_duplicates().reset_index(drop=True)
dim_warehouse = df[["Warehouse"]].drop_duplicates().reset_index(drop=True)

date_range = pd.date_range(df["Order Date"].min().normalize(), df["Order Date"].max().normalize())
dim_date = pd.DataFrame({"Date": date_range})
dim_date["Year"] = dim_date["Date"].dt.year
dim_date["Month"] = dim_date["Date"].dt.month
dim_date["MonthName"] = dim_date["Date"].dt.strftime("%b")
dim_date["Quarter"] = dim_date["Date"].dt.quarter
dim_date["YearMonth"] = dim_date["Date"].dt.strftime("%Y-%m")

# ---------------------------------------------------------------------------
# 3. Fact table (order-grain, ready for Power BI relationships)
# ---------------------------------------------------------------------------
fact_orders = df.copy()
fact_orders["Is On-Time"] = (fact_orders["Delivery Delay (Days)"].fillna(0) == 0) & \
                             (fact_orders["Order Status"] != "Cancelled")
fact_orders["Is Stockout Risk"] = fact_orders["Inventory Quantity"] < fact_orders["Reorder Level"]

# ---------------------------------------------------------------------------
# 4. Pre-aggregated KPI helper tables (fast DAX, good for a Supplier Scorecard page)
# ---------------------------------------------------------------------------
kpi_supplier = fact_orders.groupby("Supplier").agg(
    Orders=("Order ID", "count"),
    On_Time_Rate=("Is On-Time", "mean"),
    Avg_Lead_Time=("Lead Time", "mean"),
    Cancelled_Rate=("Order Status", lambda s: (s == "Cancelled").mean()),
    Total_Purchase_Cost=("Purchase Cost", "sum"),
    Avg_Transportation_Cost=("Transportation Cost", "mean"),
).reset_index()
kpi_supplier["On_Time_Rate"] = kpi_supplier["On_Time_Rate"].round(3)
kpi_supplier["Cancelled_Rate"] = kpi_supplier["Cancelled_Rate"].round(3)

kpi_monthly = fact_orders.copy()
kpi_monthly["YearMonth"] = kpi_monthly["Order Date"].dt.strftime("%Y-%m")
kpi_monthly = kpi_monthly.groupby("YearMonth").agg(
    Revenue=("Sales Revenue", "sum"),
    Units_Sold=("Sales Quantity", "sum"),
    Avg_Profit_Margin=("Profit Margin", "mean"),
    On_Time_Rate=("Is On-Time", "mean"),
    Stockout_Risk_Orders=("Is Stockout Risk", "sum"),
    Avg_Transportation_Cost=("Transportation Cost", "mean"),
).reset_index()

# ---------------------------------------------------------------------------
# 5. Write outputs
# ---------------------------------------------------------------------------
fact_orders.to_csv(f"{OUT_DIR}/fact_orders.csv", index=False)
dim_product.to_csv(f"{OUT_DIR}/dim_product.csv", index=False)
dim_supplier.to_csv(f"{OUT_DIR}/dim_supplier.csv", index=False)
dim_warehouse.to_csv(f"{OUT_DIR}/dim_warehouse.csv", index=False)
dim_date.to_csv(f"{OUT_DIR}/dim_date.csv", index=False)
kpi_supplier.to_csv(f"{OUT_DIR}/kpi_supplier_performance.csv", index=False)
kpi_monthly.to_csv(f"{OUT_DIR}/kpi_monthly_summary.csv", index=False)

print(f"\nWrote star-schema tables to {OUT_DIR}/")
for f in os.listdir(OUT_DIR):
    print(" -", f)
