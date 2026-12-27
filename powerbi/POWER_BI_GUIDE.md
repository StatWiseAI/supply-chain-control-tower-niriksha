# Power BI Dashboard Guide

This guide tells you exactly which files to load, how to connect them, and
which DAX measures to write for each KPI in the proposal.

## 1. Files to import

All files live in `data/powerbi/` after you've run the Python pipeline (see
`docs/STEP_BY_STEP_GUIDE.md`, Part 2). In Power BI Desktop: **Get Data >
Text/CSV**, and import each of these:

| File | Role | Grain |
|---|---|---|
| `fact_orders.csv` | Fact table | 1 row per order line |
| `dim_product.csv` | Dimension | 1 row per Product ID |
| `dim_supplier.csv` | Dimension | 1 row per Supplier |
| `dim_warehouse.csv` | Dimension | 1 row per Warehouse |
| `dim_date.csv` | Date dimension | 1 row per calendar day |
| `kpi_supplier_performance.csv` | Pre-aggregated | 1 row per Supplier |
| `kpi_monthly_summary.csv` | Pre-aggregated | 1 row per Year-Month |
| `stockout_risk_scores.csv` | ML output | 1 row per Product ID |
| `supplier_clusters.csv` | ML output | 1 row per Supplier |
| `forecast_demand.csv` | ML output | 1 row per Category x Month |

## 2. Relationships (Model view)

Build a star schema:

- `fact_orders[Product ID]` → `dim_product[Product ID]` (many-to-one)
- `fact_orders[Supplier]` → `dim_supplier[Supplier]` (many-to-one)
- `fact_orders[Warehouse]` → `dim_warehouse[Warehouse]` (many-to-one)
- `fact_orders[Order Date]` → `dim_date[Date]` (many-to-one) — mark
  `dim_date` as a **Date Table** (Modeling ribbon > Mark as Date Table)
- `stockout_risk_scores[Product ID]` → `dim_product[Product ID]`
- `supplier_clusters[Supplier]` → `dim_supplier[Supplier]`
- `forecast_demand[Product Category]` → `dim_product[Product Category]`
  (set cross-filter direction to **Both** since Product Category lives on
  the dimension, not as its own dimension table)

Keep `kpi_supplier_performance` and `kpi_monthly_summary` as **disconnected
tables** used only for quick single-page visuals — they're pre-aggregated
convenience tables, not meant to be sliced by other dimensions.

## 3. Suggested pages & visuals

**Page 1 — Executive Overview**
- KPI cards: Total Revenue, Avg Profit Margin, On-Time Delivery Rate,
  Stockout Risk Count (High tier)
- Line chart: Revenue by Month (`kpi_monthly_summary`)
- Map or bar: Revenue by Customer Region

**Page 2 — Procurement & Suppliers**
- Scatter: On-Time Rate vs Avg Lead Time, colored by `Performance_Tier`
  (from `supplier_clusters`)
- Bar: Procurement Spend by Supplier
- Table: Supplier scorecard with conditional formatting on On-Time Rate

**Page 3 — Warehouse & Inventory**
- Bar: Inventory Turnover by Warehouse (see DAX below)
- Table: Top 20 products by `Stockout_Risk_Score`, conditional-formatted by
  `Risk_Tier`
- Card: Count of High-risk products

**Page 4 — Logistics**
- Bar: Avg Delivery Delay by Warehouse / Route (Warehouse↔Region pair)
- KPI: On-Time Delivery %, Avg Transportation Cost

**Page 5 — Sales & Forecast**
- Line chart: `forecast_demand` — Units by YearMonth, split by `Type`
  (Actual vs Forecast), filterable by Product Category
- Bar: Revenue and Profit Margin by Product Category

## 4. Core DAX measures

Create these in a dedicated **Measures** table (Modeling > New Table >
paste `Measures = {}` then add measures to it) so they aren't scattered
across your fact table.

```DAX
Total Revenue = SUM(fact_orders[Sales Revenue])

Total Profit = SUM(fact_orders[Sales Revenue]) - SUM(fact_orders[Purchase Cost])

Avg Profit Margin = AVERAGE(fact_orders[Profit Margin])

On-Time Delivery Rate =
DIVIDE(
    CALCULATE(COUNTROWS(fact_orders), fact_orders[Is On-Time] = TRUE),
    CALCULATE(COUNTROWS(fact_orders), fact_orders[Order Status] <> "Cancelled")
)

Fill Rate =
DIVIDE(
    CALCULATE(COUNTROWS(fact_orders), fact_orders[Order Status] = "Delivered"),
    COUNTROWS(fact_orders)
)

Stockout Rate =
DIVIDE(
    CALCULATE(COUNTROWS(fact_orders), fact_orders[Is Stockout Risk] = TRUE),
    COUNTROWS(fact_orders)
)

Avg Lead Time = AVERAGE(fact_orders[Lead Time])

Inventory Turnover =
DIVIDE(
    SUM(fact_orders[Sales Quantity]),
    AVERAGE(fact_orders[Inventory Quantity])
)

On-Time Delivery Count = CALCULATE(COUNTROWS(fact_orders), fact_orders[Is On-Time] = TRUE)

Avg Transportation Cost = AVERAGE(fact_orders[Transportation Cost])

Avg Delivery Delay = AVERAGE(fact_orders[Delivery Delay (Days)])

Cancelled Order Rate =
DIVIDE(
    CALCULATE(COUNTROWS(fact_orders), fact_orders[Order Status] = "Cancelled"),
    COUNTROWS(fact_orders)
)

High Risk Product Count =
CALCULATE(
    DISTINCTCOUNT(stockout_risk_scores[Product ID]),
    stockout_risk_scores[Risk_Tier] = "High"
)

Repeat Purchase Rate =
VAR CustomersWithMultipleOrders =
    CALCULATE(
        COUNTROWS(
            FILTER(
                VALUES(fact_orders[Customer ID]),
                CALCULATE(COUNTROWS(fact_orders)) > 1
            )
        )
    )
VAR TotalCustomers = DISTINCTCOUNT(fact_orders[Customer ID])
RETURN DIVIDE(CustomersWithMultipleOrders, TotalCustomers)
```

## 5. Publishing / sharing

- **File > Publish > Publish to Power BI** (needs a Power BI account —
  free accounts can publish to "My Workspace").
- To share with the instructor: either publish and share a link, or export
  the `.pbix` file itself and add it to the GitHub repo's `powerbi/`
  folder (binary file — Git can version it, just won't diff nicely).
