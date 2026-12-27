"""
Supply Chain Control Tower — AI Agent Companion App
-----------------------------------------------------
A Streamlit app that sits alongside the Power BI dashboard. It lets a
manager ask plain-English questions ("which suppliers are most at risk?",
"what's our forecast for Electronics next quarter?") and get an answer
grounded in the SAME tables the Power BI dashboard uses -- not a generic
chatbot answer.

How it works:
    1. Loads the pre-computed KPI/model output tables from data/powerbi/.
    2. Builds a compact text summary of the relevant tables.
    3. Sends the user's question + that summary to the Claude API.
    4. Displays the answer, plus the underlying chart/table so the manager
       can verify it.

Run locally:
    streamlit run streamlit_app/app.py

Deploy on Streamlit Community Cloud:
    See docs/STEP_BY_STEP_GUIDE.md, Part 5.

Secrets required (Streamlit Cloud: Settings > Secrets, or locally in
.streamlit/secrets.toml):
    ANTHROPIC_API_KEY = "sk-ant-..."
"""

import html
import os
import sys

import pandas as pd
import streamlit as st
import plotly.express as px

try:
    import anthropic
except ImportError:
    anthropic = None

BASE_DIR = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, BASE_DIR)

import statwise_theme as swt  # noqa: E402
import statwise_ai as sw  # noqa: E402

swt.apply_skin("Supply Chain Control Tower", "📦")

DATA_DIR = os.path.join(BASE_DIR, "data", "powerbi")


# ---------------------------------------------------------------------------
# Data loading (cached so the app is fast on every rerun)
# ---------------------------------------------------------------------------
@st.cache_data
def load_data():
    tables = {}
    files = {
        "fact_orders": "fact_orders.csv",
        "kpi_monthly": "kpi_monthly_summary.csv",
        "kpi_supplier": "kpi_supplier_performance.csv",
        "supplier_clusters": "supplier_clusters.csv",
        "stockout_risk": "stockout_risk_scores.csv",
        "forecast_demand": "forecast_demand.csv",
    }
    for key, fname in files.items():
        path = os.path.join(DATA_DIR, fname)
        if os.path.exists(path):
            tables[key] = pd.read_csv(path)
    return tables


tables = load_data()

if not tables:
    st.error(
        "No data found in data/powerbi/. Run the ETL and model scripts first:\n\n"
        "```\npython src/etl/generate_dataset.py\n"
        "python src/etl/build_powerbi_tables.py\n"
        "python src/models/demand_forecasting.py\n"
        "python src/models/stockout_risk_model.py\n"
        "python src/models/supplier_performance_clustering.py\n```"
    )
    st.stop()


uploaded_orders = None

CT_REQUIRED_COLUMNS = [
    "Order Date", "Product Category", "Supplier", "Warehouse",
    "Sales Revenue", "Sales Quantity", "Delivery Delay (Days)", "Order Status",
]

CT_DATA_DICTIONARY = [
    ("Order ID", "Identifier", "Unique order line identifier"),
    ("Order Date", "Date", "Date the order was placed"),
    ("Product ID", "Identifier", "Product identifier"),
    ("Product Category", "Categorical", "Product category name"),
    ("Supplier", "Categorical", "Supplier fulfilling the order"),
    ("Warehouse", "Categorical", "Warehouse shipping the order"),
    ("Inventory Quantity", "Integer", "Units on hand at order time"),
    ("Reorder Level", "Integer", "Inventory threshold that triggers a reorder"),
    ("Lead Time", "Integer", "Planned days between order and delivery"),
    ("Transportation Cost", "Continuous", "Shipping cost for the order line"),
    ("Delivery Date", "Date", "Date the order was delivered"),
    ("Delivery Delay (Days)", "Integer", "Days late relative to schedule (0 = on time)"),
    ("Sales Quantity", "Integer", "Units ordered"),
    ("Sales Revenue", "Continuous", "Revenue of the order line"),
    ("Customer Region", "Categorical", "Region of the customer"),
    ("Customer ID", "Identifier", "Customer identifier"),
    ("Order Status", "Categorical", "Order status (e.g. Completed, Cancelled)"),
    ("Purchase Cost", "Continuous", "Purchase cost of the order line"),
    ("Profit Margin", "Continuous", "Profit margin of the order line"),
]


# ---------------------------------------------------------------------------
# Sidebar: KPI snapshot (mirrors the Power BI landing page)
# ---------------------------------------------------------------------------
st.sidebar.title("📦 Control Tower")
st.sidebar.caption("AI agent companion for the Power BI dashboard")

if "kpi_monthly" in tables:
    kpi = tables["kpi_monthly"]
    latest = kpi.iloc[-1]
    st.sidebar.metric("Latest Month Revenue", f"${latest['Revenue']:,.0f}")
    st.sidebar.metric("Avg Profit Margin", f"{latest['Avg_Profit_Margin']*100:.1f}%")
    st.sidebar.metric("On-Time Delivery Rate", f"{latest['On_Time_Rate']*100:.1f}%")

st.sidebar.divider()
st.sidebar.markdown(
    "**Try asking:**\n"
    "- Which suppliers are highest risk?\n"
    "- What's the demand forecast for Electronics?\n"
    "- Which products are at risk of stockout?\n"
    "- How did revenue trend the last 6 months?\n"
)

# ---------------------------------------------------------------------------
# Main layout: tabs mirror the Power BI dashboard pages
# ---------------------------------------------------------------------------
st.title("AI-Powered Supply Chain Control Tower")
st.caption("Companion app to the Power BI dashboard — ask questions in plain English.")

tab_chat, tab_overview, tab_supplier, tab_inventory, tab_forecast, tab_upload, tab_ds, tab_ai = st.tabs(
    ["💬 Ask the Agent", "📊 Overview", "🚚 Suppliers", "📦 Inventory Risk", "📈 Forecast",
     "📤 Upload My Data", "📖 Data Structure", "✨ AI Insights"]
)

# --- Overview tab -----------------------------------------------------------
with tab_overview:
    if "kpi_monthly" in tables:
        kpi = tables["kpi_monthly"]
        c1, c2 = st.columns(2)
        with c1:
            fig = px.line(kpi, x="YearMonth", y="Revenue", title="Monthly Revenue")
            st.plotly_chart(fig, use_container_width=True)
        with c2:
            fig = px.line(kpi, x="YearMonth", y="On_Time_Rate",
                           title="On-Time Delivery Rate")
            st.plotly_chart(fig, use_container_width=True)

# --- Supplier tab ------------------------------------------------------------
with tab_supplier:
    if "supplier_clusters" in tables:
        sc = tables["supplier_clusters"]
        fig = px.scatter(
            sc, x="Avg_Lead_Time", y="On_Time_Rate", color="Performance_Tier",
            size="Total_Purchase_Cost", hover_name="Supplier",
            title="Supplier Performance Segmentation (K-Means)"
        )
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(sc, use_container_width=True)

# --- Inventory tab -------------------------------------------------------
with tab_inventory:
    if "stockout_risk" in tables:
        sr = tables["stockout_risk"]
        fig = px.bar(
            sr.sort_values("Stockout_Risk_Score", ascending=False).head(20),
            x="Product ID", y="Stockout_Risk_Score", color="Risk_Tier",
            title="Top 20 Products by Stockout Risk"
        )
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(sr, use_container_width=True)

# --- Forecast tab -------------------------------------------------------
with tab_forecast:
    if "forecast_demand" in tables:
        fd = tables["forecast_demand"]
        category = st.selectbox("Product Category", sorted(fd["Product Category"].unique()))
        sub = fd[fd["Product Category"] == category]
        fig = px.line(sub, x="YearMonth", y="Units", color="Type",
                       title=f"Demand Forecast — {category}")
        st.plotly_chart(fig, use_container_width=True)


# --- Upload My Data tab -----------------------------------------------------
with tab_upload:
    st.subheader("📤 Upload My Data")
    st.caption("Upload a CSV in the same format as `data/supply_chain_orders.csv` "
               "(see the 📖 Data Structure tab) to get instant analytics on your "
               "own orders.")
    upload = st.file_uploader("Upload your orders CSV", type=["csv"], key="ct_upload")
    if upload is None:
        swt.note("No file uploaded yet — the bundled example dataset powers the other tabs.")
    else:
        try:
            upload.seek(0)
            try:
                uploaded_orders = pd.read_csv(upload)
            except UnicodeDecodeError:
                upload.seek(0)
                uploaded_orders = pd.read_csv(upload, encoding="ISO-8859-1")
        except Exception as exc:
            st.error(f"Could not read the file as CSV ({exc}).")
            uploaded_orders = None
        if uploaded_orders is not None:
            missing = [c for c in CT_REQUIRED_COLUMNS if c not in uploaded_orders.columns]
            if missing:
                uploaded_orders = None
                st.error("The uploaded file is missing required columns: "
                         + ", ".join(f"`{c}`" for c in missing)
                         + ". See the 📖 Data Structure tab for the expected format "
                           "and a template CSV.")
            else:
                o = uploaded_orders.copy()
                o["Order Date"] = pd.to_datetime(o["Order Date"], errors="coerce")
                o["Sales Revenue"] = pd.to_numeric(o["Sales Revenue"], errors="coerce")
                o["Delivery Delay (Days)"] = pd.to_numeric(
                    o["Delivery Delay (Days)"], errors="coerce")
                rev, delay = o["Sales Revenue"], o["Delivery Delay (Days)"]
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Orders", f"{len(o):,}")
                c2.metric("Total Revenue", f"${rev.sum():,.0f}")
                on_time = (delay <= 0).mean() * 100 if delay.notna().any() else 0
                c3.metric("On-Time Delivery Rate", f"{on_time:.1f}%")
                c4.metric("Avg Delivery Delay", f"{delay.mean():.2f} days")
                c1, c2 = st.columns(2)
                with c1:
                    spend = (o.groupby("Supplier")["Sales Revenue"].sum()
                             .sort_values(ascending=False).head(15).reset_index())
                    fig = px.bar(spend, x="Supplier", y="Sales Revenue",
                                 title="Revenue by Supplier (Top 15)")
                    fig.update_layout(xaxis_tickangle=-40)
                    st.plotly_chart(fig, use_container_width=True)
                with c2:
                    monthly = (o.dropna(subset=["Order Date"])
                               .set_index("Order Date").resample("MS")["Sales Revenue"]
                               .sum().reset_index())
                    fig = px.line(monthly, x="Order Date", y="Sales Revenue",
                                  title="Monthly Revenue Trend")
                    st.plotly_chart(fig, use_container_width=True)
                cat = (o.groupby("Product Category")["Sales Revenue"].sum()
                       .sort_values(ascending=False).reset_index())
                fig = px.bar(cat, x="Product Category", y="Sales Revenue",
                             title="Revenue by Product Category")
                st.plotly_chart(fig, use_container_width=True)
                st.subheader("Sample of your uploaded orders")
                st.dataframe(o.head(200), use_container_width=True)

# --- Data Structure tab -----------------------------------------------------
with tab_ds:
    st.subheader("📖 Data Structure")
    st.caption("Variable dictionary for the orders data this app expects "
               "(columns of `data/supply_chain_orders.csv`).")
    st.dataframe(pd.DataFrame(CT_DATA_DICTIONARY,
                              columns=["Variable", "Type", "Description"]),
                 use_container_width=True)
    st.divider()
    st.markdown("**⬇ Template CSV** — first 5 rows of the bundled example dataset:")
    example_path = os.path.join(BASE_DIR, "data", "supply_chain_orders.csv")
    if os.path.exists(example_path):
        template = pd.read_csv(example_path, nrows=5)
        st.download_button("⬇ Download template CSV",
                           template.to_csv(index=False).encode("utf-8"),
                           "supply_chain_orders_template.csv", "text/csv",
                           key="dl_template")
    else:
        st.info("`data/supply_chain_orders.csv` not found in this repo.")

# --- AI Insights tab --------------------------------------------------------
with tab_ai:
    _active = uploaded_orders if uploaded_orders is not None else tables.get("fact_orders", pd.DataFrame())
    if len(_active):
        _ctx = sw.profile_summary(_active)
        _fallback = ("<div class='sw-note'><b>Analytical summary of the active dataset</b>"
                     " (aggregates only):<br><br><pre style='white-space:pre-wrap'>"
                     + html.escape(_ctx) + "</pre></div>")
        sw.ai_tab(_ctx, _fallback, "control_tower")
    else:
        st.info("No data available to summarize.")


# ---------------------------------------------------------------------------
# AI Agent chat tab
# ---------------------------------------------------------------------------
def build_context_summary(tables: dict) -> str:
    """Compact, token-efficient summary of the KPI tables for grounding the LLM."""
    parts = []

    if "kpi_monthly" in tables:
        recent = tables["kpi_monthly"].tail(6).to_string(index=False)
        parts.append(f"MONTHLY KPI SUMMARY (last 6 months):\n{recent}")

    if "supplier_clusters" in tables:
        sup = tables["supplier_clusters"][
            ["Supplier", "On_Time_Rate", "Avg_Lead_Time", "Cancelled_Rate", "Performance_Tier"]
        ].sort_values("On_Time_Rate").to_string(index=False)
        parts.append(f"SUPPLIER PERFORMANCE (sorted worst to best on-time rate):\n{sup}")

    if "stockout_risk" in tables:
        risk = tables["stockout_risk"].sort_values(
            "Stockout_Risk_Score", ascending=False
        ).head(15).to_string(index=False)
        parts.append(f"TOP 15 PRODUCTS BY STOCKOUT RISK:\n{risk}")

    if "forecast_demand" in tables:
        fc = tables["forecast_demand"][tables["forecast_demand"]["Type"] == "Forecast"]
        parts.append(f"3-MONTH DEMAND FORECAST BY CATEGORY:\n{fc.to_string(index=False)}")

    return "\n\n".join(parts)


SYSTEM_PROMPT = """You are a supply chain analytics assistant embedded in a \
company's Business Intelligence dashboard. You answer questions ONLY using \
the data tables provided in the context below. Be concise, use specific \
numbers from the tables, and recommend a concrete next action when relevant \
(e.g. "consider renegotiating with Supplier-13" or "reorder PRD-0031 soon"). \
If the tables don't contain enough information to answer, say so plainly \
instead of guessing."""

with tab_chat:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("Ask about suppliers, inventory, revenue, forecasts..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            api_key = st.secrets.get("ANTHROPIC_API_KEY", os.environ.get("ANTHROPIC_API_KEY"))
            if not api_key:
                st.error(
                    "No ANTHROPIC_API_KEY found. Add it to .streamlit/secrets.toml "
                    "locally, or to Streamlit Cloud's Secrets settings."
                )
            elif anthropic is None:
                st.error("The `anthropic` Python package is not installed in this "
                         "environment, so the agent chat is unavailable.")
            else:
                client = anthropic.Anthropic(api_key=api_key)
                context = build_context_summary(tables)
                with st.spinner("Analyzing dashboard data..."):
                    response = client.messages.create(
                        model="claude-sonnet-5",
                        max_tokens=700,
                        system=SYSTEM_PROMPT,
                        messages=[{
                            "role": "user",
                            "content": f"DASHBOARD DATA:\n{context}\n\nQUESTION: {prompt}",
                        }],
                    )
                    answer = response.content[0].text
                    st.markdown(answer)
                    st.session_state.messages.append({"role": "assistant", "content": answer})


st.markdown("<div style='text-align:center;color:#8899a6;font-size:.8rem;padding:10px 0 20px'>📊 Built by <b>StatWise AI</b> · statwiseai.com · Business analytics &amp; AI agents</div>", unsafe_allow_html=True)
