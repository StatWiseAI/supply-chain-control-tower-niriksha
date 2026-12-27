# Project Insights — [Your Name]

_Fill this in after you've built the dashboard and explored the model
outputs. Aim for ~1 page. This is where you demonstrate business judgment,
not just technical execution._

## 1. What the data shows

Summarize 3-4 concrete findings, each backed by a number from your
dashboard or model output. Example format:

> Supplier-13 has an on-time delivery rate of only 55% and the longest
> average lead time (29 days), placing it in the "Needs Improvement"
> cluster — it supplies X% of our [category] products.

## 2. Model results that mattered most

- **Demand forecast:** which category is expected to grow/shrink over the
  next 3 months, and what should procurement do about it?
- **Stockout risk:** which products/categories are highest risk, and what
  do the top drivers (see console output of `stockout_risk_model.py`)
  suggest about *why*?
- **Supplier clustering:** how many suppliers fall in each tier, and is
  there a concentration risk (e.g. too much spend with "Needs
  Improvement" suppliers)?

## 3. Recommendations

3-5 specific, actionable recommendations a supply chain manager could act
on this quarter. Tie each one back to a specific number or chart.

## 4. Limitations

Be honest about what the model/data can't tell you (e.g. synthetic data
won't capture real seasonal shocks; the stockout model is trained on
historical patterns and won't catch novel disruptions).
