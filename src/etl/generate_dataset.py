"""
generate_dataset.py
--------------------
Generates a realistic, internally-consistent synthetic dataset for the
AI-Powered Supply Chain Control Tower project.

Why synthetic (and not scraped from Kaggle)?
    - Every column matches EXACTLY the feature list the student proposed.
    - Relationships between columns are realistic (e.g. late suppliers ->
      more stockouts -> lower fill rate), so the KPIs and ML models produce
      sensible, teachable results.
    - No licensing/attribution issues for a graded course deliverable.

Run:
    python src/etl/generate_dataset.py

Output:
    data/supply_chain_orders.csv   (~9,000 order lines, 2023-01-01 -> 2025-12-31)
"""

import numpy as np
import pandas as pd
from datetime import timedelta

RNG = np.random.default_rng(42)
N_ORDERS = 9000
START_DATE = pd.Timestamp("2023-01-01")
END_DATE = pd.Timestamp("2025-12-31")

# ---------------------------------------------------------------------------
# 1. Reference/dimension data
# ---------------------------------------------------------------------------
CATEGORIES = ["Electronics", "Automotive Parts", "Industrial Equipment",
              "Consumer Goods", "Packaging Materials", "Raw Materials"]

WAREHOUSES = pd.DataFrame({
    "Warehouse": ["WH-North", "WH-South", "WH-East", "WH-West", "WH-Central"],
    "Capacity": [50000, 35000, 42000, 38000, 60000],
})

REGIONS = ["North America", "Europe", "Asia Pacific", "Latin America",
           "Middle East & Africa", "Australia & Oceania"]

N_SUPPLIERS = 18
suppliers = pd.DataFrame({
    "Supplier": [f"Supplier-{i:02d}" for i in range(1, N_SUPPLIERS + 1)],
    # each supplier has a hidden "true" reliability that drives lead time
    # and on-time delivery -> makes Supplier Performance modeling meaningful
    "BaseReliability": RNG.beta(6, 2, N_SUPPLIERS),          # 0-1, higher=better
    "BaseLeadTimeDays": RNG.integers(5, 30, N_SUPPLIERS),
    "CostFactor": RNG.normal(1.0, 0.12, N_SUPPLIERS).round(3),
})

N_PRODUCTS = 60
products = pd.DataFrame({
    "Product ID": [f"PRD-{i:04d}" for i in range(1, N_PRODUCTS + 1)],
    "Product Category": RNG.choice(CATEGORIES, N_PRODUCTS),
    "UnitCost": RNG.uniform(5, 400, N_PRODUCTS).round(2),
})
# margin varies by category a bit
category_margin_boost = {
    "Electronics": 0.15, "Automotive Parts": 0.05, "Industrial Equipment": 0.08,
    "Consumer Goods": 0.20, "Packaging Materials": 0.10, "Raw Materials": 0.02,
}
products["BaseMarginPct"] = products["Product Category"].map(category_margin_boost) \
    + RNG.uniform(0.05, 0.25, N_PRODUCTS)
products["Supplier"] = RNG.choice(suppliers["Supplier"], N_PRODUCTS)
products["ReorderLevel"] = RNG.integers(50, 500, N_PRODUCTS)

# ---------------------------------------------------------------------------
# 2. Simulate order lines
# ---------------------------------------------------------------------------
order_dates = pd.to_datetime(
    RNG.integers(START_DATE.value // 10**9, END_DATE.value // 10**9, N_ORDERS),
    unit="s"
)
# add mild seasonality: more orders Sep-Dec (Q4 demand ramp), fewer in summer
month_weight = {1: .8, 2: .8, 3: .9, 4: .95, 5: 1.0, 6: .9,
                7: .85, 8: .9, 9: 1.1, 10: 1.25, 11: 1.35, 12: 1.2}
weights = order_dates.month.map(month_weight).to_numpy()
weights = weights / weights.sum()
order_dates = pd.Series(RNG.choice(order_dates, size=N_ORDERS, p=weights, replace=True))

prod_idx = RNG.integers(0, N_PRODUCTS, N_ORDERS)
picked_products = products.iloc[prod_idx].reset_index(drop=True)
sup_lookup = suppliers.set_index("Supplier")

df = pd.DataFrame({
    "Order ID": [f"ORD-{100000+i}" for i in range(N_ORDERS)],
    "Order Date": order_dates.values,
    "Product ID": picked_products["Product ID"],
    "Product Category": picked_products["Product Category"],
    "Supplier": picked_products["Supplier"],
    "Warehouse": RNG.choice(WAREHOUSES["Warehouse"], N_ORDERS),
    "Customer Region": RNG.choice(REGIONS, N_ORDERS),
})

reliability = df["Supplier"].map(sup_lookup["BaseReliability"])
base_lead = df["Supplier"].map(sup_lookup["BaseLeadTimeDays"])
cost_factor = df["Supplier"].map(sup_lookup["CostFactor"])

# Lead time: base + noise, less reliable suppliers -> higher variance
lead_noise = RNG.normal(0, 1, N_ORDERS) * (1.5 + (1 - reliability) * 6)
df["Lead Time"] = np.clip((base_lead + lead_noise).round(), 1, 60).astype(int)

# Delivery date & on-time flag (promised lead time vs actual)
promised_lead = base_lead.round().astype(int)
delay_days = np.clip(df["Lead Time"] - promised_lead, 0, None)
df["Delivery Date"] = df["Order Date"] + pd.to_timedelta(df["Lead Time"], unit="D")
df["Delivery Delay (Days)"] = delay_days

# Order status
status_roll = RNG.uniform(0, 1, N_ORDERS)
cancel_thresh = 0.03
delay_thresh = cancel_thresh + (1 - reliability.to_numpy()) * 0.35
df["Order Status"] = np.select(
    [status_roll < cancel_thresh, status_roll < delay_thresh],
    ["Cancelled", "Delayed"],
    default="Delivered"
)

# Inventory & sales quantities
unit_cost = picked_products["UnitCost"].to_numpy()
reorder_level = picked_products["ReorderLevel"].to_numpy()
df["Reorder Level"] = reorder_level

df["Sales Quantity"] = np.clip(
    RNG.poisson(lam=np.clip(reorder_level / 15, 1, None)), 1, None
).astype(int)
# cancelled orders sell nothing
df.loc[df["Order Status"] == "Cancelled", "Sales Quantity"] = 0

# Inventory depletion is now mechanistic: stock starts near a comfortable
# multiple of reorder level, then is depleted by (daily sales velocity x
# lead time) -- the classic "will I run out before the next delivery
# arrives?" logic. Long lead time + high sales velocity = high stockout risk.
# This makes Lead Time and Sales Quantity genuinely predictive of stockouts,
# which is what the ML model (stockout_risk_model.py) is meant to learn.
daily_velocity = df["Sales Quantity"] / RNG.uniform(3, 10, N_ORDERS)  # days between similar orders
starting_stock = reorder_level * RNG.uniform(1.1, 1.9, N_ORDERS)
depletion = daily_velocity * df["Lead Time"]
noise = RNG.normal(0, reorder_level * 0.08, N_ORDERS)
df["Inventory Quantity"] = np.clip(starting_stock - depletion + noise, 0, None).round().astype(int)

df["Purchase Cost"] = (unit_cost * cost_factor.to_numpy() * df["Sales Quantity"]).round(2)
margin_pct = picked_products["BaseMarginPct"].to_numpy() + RNG.normal(0, 0.03, N_ORDERS)
margin_pct = np.clip(margin_pct, 0.02, 0.6)
df["Sales Revenue"] = (df["Purchase Cost"] / (1 - margin_pct)).round(2)
df.loc[df["Order Status"] == "Cancelled", ["Purchase Cost", "Sales Revenue"]] = 0.0
df["Profit Margin"] = np.where(
    df["Sales Revenue"] > 0,
    ((df["Sales Revenue"] - df["Purchase Cost"]) / df["Sales Revenue"]).round(4),
    0.0
)

df["Transportation Cost"] = (
    (df["Lead Time"] * RNG.uniform(8, 22, N_ORDERS)) +
    (df["Sales Quantity"] * RNG.uniform(0.3, 1.2, N_ORDERS))
).round(2)

# Customer ID for CLV / repeat purchase KPIs
N_CUSTOMERS = 1400
df["Customer ID"] = RNG.integers(1, N_CUSTOMERS + 1, N_ORDERS)
df["Customer ID"] = df["Customer ID"].apply(lambda x: f"CUST-{x:05d}")

# Final column order matching the student's feature list
cols = ["Order ID", "Order Date", "Product ID", "Product Category", "Supplier",
        "Warehouse", "Inventory Quantity", "Reorder Level", "Lead Time",
        "Transportation Cost", "Delivery Date", "Delivery Delay (Days)",
        "Sales Quantity", "Sales Revenue", "Customer Region", "Customer ID",
        "Order Status", "Purchase Cost", "Profit Margin"]
df = df[cols].sort_values("Order Date").reset_index(drop=True)

# ---------------------------------------------------------------------------
# 3. Inject a small, realistic amount of missing data (teaches data-cleaning)
# ---------------------------------------------------------------------------
for col, frac in [("Transportation Cost", 0.015), ("Delivery Date", 0.01),
                   ("Customer Region", 0.005)]:
    mask = RNG.random(len(df)) < frac
    df.loc[mask, col] = np.nan

out_path = "data/supply_chain_orders.csv"
df.to_csv(out_path, index=False)
print(f"Saved {len(df):,} rows -> {out_path}")
print(df.isna().sum()[df.isna().sum() > 0])
