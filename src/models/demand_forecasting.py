"""
demand_forecasting.py
-----------------------
Business question answered: "What is the demand forecast for the next
three months?"

Method: Gradient-Boosted trees (scikit-learn) on lag + calendar features,
one model per Product Category. This is deliberately NOT a deep-learning /
Prophet black box -- it's simple enough that students can explain every
feature in their presentation, but still captures trend + seasonality.

Run:
    python src/models/demand_forecasting.py

Input:
    data/supply_chain_orders.csv

Output:
    data/powerbi/forecast_demand.csv
        columns: Product Category, YearMonth, Actual_Units, Forecast_Units, Type
        (Type is "Actual" for history, "Forecast" for the next 3 months)
        -> Import this straight into Power BI and plot Actual_Units vs
           Forecast_Units on a line chart by YearMonth, split by category.
"""

import os
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor

RAW_PATH = "data/supply_chain_orders.csv"
OUT_PATH = "data/powerbi/forecast_demand.csv"
FORECAST_HORIZON = 3  # months
LAGS = [1, 2, 3, 6, 12]

df = pd.read_csv(RAW_PATH, parse_dates=["Order Date"])
df["YearMonth"] = df["Order Date"].dt.to_period("M")

monthly = (
    df.groupby(["Product Category", "YearMonth"])["Sales Quantity"]
    .sum()
    .reset_index()
)


def make_features(series: pd.Series) -> pd.DataFrame:
    """Build lag + calendar features for one category's monthly series."""
    feat = pd.DataFrame({"y": series})
    for lag in LAGS:
        feat[f"lag_{lag}"] = feat["y"].shift(lag)
    feat["month"] = feat.index.month
    feat["rolling_mean_3"] = feat["y"].shift(1).rolling(3).mean()
    return feat


all_forecasts = []
all_history = []

for category, grp in monthly.groupby("Product Category"):
    grp = grp.sort_values("YearMonth").set_index("YearMonth")
    grp.index = grp.index.to_timestamp()
    full_index = pd.date_range(grp.index.min(), grp.index.max(), freq="MS")
    y = grp["Sales Quantity"].reindex(full_index, fill_value=0)

    feat = make_features(y)
    train = feat.dropna()
    if len(train) < 8:
        # not enough history for this category -- skip modeling, just carry
        # the last observed value forward as a naive forecast
        last_val = y.iloc[-1]
        future_idx = pd.date_range(y.index[-1] + pd.offsets.MonthBegin(1),
                                    periods=FORECAST_HORIZON, freq="MS")
        fc = pd.Series([last_val] * FORECAST_HORIZON, index=future_idx)
    else:
        X_train, y_train = train.drop(columns="y"), train["y"]
        model = GradientBoostingRegressor(
            n_estimators=200, max_depth=3, learning_rate=0.05, random_state=42
        )
        model.fit(X_train, y_train)

        # iterative multi-step forecast
        history = y.copy()
        preds = []
        for _ in range(FORECAST_HORIZON):
            next_date = history.index[-1] + pd.offsets.MonthBegin(1)
            tmp = pd.concat([history, pd.Series([np.nan], index=[next_date])])
            feat_step = make_features(tmp)
            x_next = feat_step.drop(columns="y").iloc[[-1]]
            pred = max(0, model.predict(x_next)[0])
            preds.append(pred)
            history.loc[next_date] = pred
        fc = pd.Series(preds, index=history.index[-FORECAST_HORIZON:])

    hist_df = pd.DataFrame({
        "Product Category": category,
        "YearMonth": y.index.strftime("%Y-%m"),
        "Units": y.values,
        "Type": "Actual",
    })
    fc_df = pd.DataFrame({
        "Product Category": category,
        "YearMonth": fc.index.strftime("%Y-%m"),
        "Units": fc.values.round(0),
        "Type": "Forecast",
    })
    all_history.append(hist_df)
    all_forecasts.append(fc_df)

result = pd.concat(all_history + all_forecasts, ignore_index=True)
os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
result.to_csv(OUT_PATH, index=False)
print(f"Saved forecast table -> {OUT_PATH}")
print(result.tail(20))
