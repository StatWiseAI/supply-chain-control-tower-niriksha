"""
supplier_performance_clustering.py
------------------------------------
Business question answered: "Which suppliers deliver on time?" (and more
broadly: how do we segment suppliers for a Supplier Scorecard page?)

Method: K-Means clustering on standardized supplier KPIs (on-time rate,
average lead time, cancellation rate, cost). Unlike a simple sort, this
groups suppliers into natural performance tiers a procurement manager can
act on (e.g. "renegotiate/replace" vs "strategic partner").

Run (AFTER src/etl/build_powerbi_tables.py has been run once):
    python src/models/supplier_performance_clustering.py

Input:
    data/powerbi/kpi_supplier_performance.csv

Output:
    data/powerbi/supplier_clusters.csv
        Adds a Cluster (0..k-1) and a human-readable Performance_Tier column
        -> import into Power BI for the Procurement page (scatter: On-Time
           Rate vs Avg Lead Time, colored by Performance_Tier).
"""

import os
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

IN_PATH = "data/powerbi/kpi_supplier_performance.csv"
OUT_PATH = "data/powerbi/supplier_clusters.csv"
N_CLUSTERS = 3

df = pd.read_csv(IN_PATH)

features = ["On_Time_Rate", "Avg_Lead_Time", "Cancelled_Rate", "Avg_Transportation_Cost"]
X = df[features].copy()

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

kmeans = KMeans(n_clusters=N_CLUSTERS, n_init=10, random_state=42)
df["Cluster"] = kmeans.fit_predict(X_scaled)

# Rank clusters by a composite score so labels are meaningful, not arbitrary
cluster_summary = df.groupby("Cluster")[features].mean()
cluster_summary["score"] = (
    cluster_summary["On_Time_Rate"] - cluster_summary["Cancelled_Rate"]
    - (cluster_summary["Avg_Lead_Time"] / cluster_summary["Avg_Lead_Time"].max()) * 0.3
)
ranked = cluster_summary["score"].sort_values(ascending=False).index.tolist()
tier_names = ["Strategic Partner", "Reliable", "Needs Improvement"][:N_CLUSTERS]
tier_map = {cluster_id: tier_names[i] for i, cluster_id in enumerate(ranked)}
df["Performance_Tier"] = df["Cluster"].map(tier_map)

os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
df.sort_values("On_Time_Rate", ascending=False).to_csv(OUT_PATH, index=False)

print("=== Supplier Performance Clustering ===")
print(cluster_summary.round(3))
print("\nTier assignment:")
print(df[["Supplier", "On_Time_Rate", "Avg_Lead_Time", "Performance_Tier"]]
      .sort_values("On_Time_Rate", ascending=False).to_string(index=False))
print(f"\nSaved -> {OUT_PATH}")
