# ============================================================
# statwise_theme.py — shared StatWise AI look & feel
# ------------------------------------------------------------
# Include this module in EVERY StatWise product so all apps
# share one brand: same colours, header, footer, chart palette.
# "The StatWise skin" = this file + .streamlit/config.toml.
# ============================================================
import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ---- Brand ---------------------------------------------------
NAVY = "#1E4C6E"
ORANGE = "#E46726"
INK = "#22303C"
MUTED = "#6B7A88"
BG = "#F7F9FB"
CARD = "#FFFFFF"
PALETTE = ["#1E4C6E", "#E46726", "#3E8E7E", "#7C5CBF", "#C44242",
           "#4A90A4", "#D9A03C", "#5C7A99"]

APP_NAME = "StatWise AI"


def apply_skin(page_title: str, page_icon: str = "📊"):
    """Call right after streamlit import in every app."""
    st.set_page_config(page_title=page_title, page_icon=page_icon,
                       layout="wide", initial_sidebar_state="expanded")
    _inject_css()
    _header(page_title)


def _inject_css():
    st.markdown(f"""
    <style>
      .stApp {{ background: {BG}; }}
      h1, h2, h3, h4 {{ color: {NAVY}; font-family: 'Source Sans Pro', sans-serif; }}
      #MainMenu, footer {{ visibility: hidden; }}
      .statwise-header {{
        background: {NAVY}; border-radius: 12px; padding: 18px 26px;
        margin-bottom: 18px; color: white;
        display: flex; align-items: center; justify-content: space-between;
      }}
      .statwise-header .brand {{ font-size: 1.5rem; font-weight: 800; letter-spacing: .5px; }}
      .statwise-header .brand span {{ color: {ORANGE}; }}
      .statwise-header .sub {{ font-size: .95rem; opacity: .85; }}
      .sw-kpi {{
        background: {CARD}; border-radius: 10px; padding: 14px 18px;
        border: 1px solid #E3E9EF; border-top: 4px solid {ORANGE};
        margin-bottom: 6px;
      }}
      .sw-kpi .v {{ font-size: 1.45rem; font-weight: 800; color: {NAVY}; }}
      .sw-kpi .t {{ font-size: .8rem; color: {MUTED}; text-transform: uppercase; letter-spacing: .6px; }}
      .sw-note {{
        background: #EEF4F9; border-left: 4px solid {NAVY};
        padding: 10px 14px; border-radius: 6px; font-size: .92rem; color: {INK};
      }}
      .sw-warn {{
        background: #FDF1E7; border-left: 4px solid {ORANGE};
        padding: 10px 14px; border-radius: 6px; font-size: .92rem; color: {INK};
      }}
      .statwise-footer {{
        margin-top: 30px; padding: 14px 6px; color: {MUTED};
        font-size: .8rem; border-top: 1px solid #E3E9EF; text-align: center;
      }}
    </style>
    """, unsafe_allow_html=True)


def _header(subtitle: str):
    st.markdown(f"""
    <div class="statwise-header">
      <div><div class="brand">Stat<span>Wise</span> AI</div></div>
      <div class="sub" style="text-align:right">{subtitle}</div>
    </div>
    """, unsafe_allow_html=True)


def footer():
    st.markdown(f"""
    <div class="statwise-footer">
      © {pd.Timestamp.now().year} {APP_NAME} — Data &amp; Analytics Consulting ·
      statwiseai.com · Results are analytical estimates, not guarantees.
    </div>
    """, unsafe_allow_html=True)


def kpi_row(items: list):
    """items: list of (title, value, note)"""
    cols = st.columns(len(items))
    for col, (t, v, n) in zip(cols, items):
        with col:
            st.markdown(f"""
            <div class="sw-kpi"><div class="t">{t}</div>
            <div class="v">{v}</div><div style="font-size:.78rem;color:{MUTED}">{n}</div></div>
            """, unsafe_allow_html=True)


def note(text, warn=False):
    st.markdown(f'<div class="{"sw-warn" if warn else "sw-note"}">{text}</div>',
                unsafe_allow_html=True)


def style_fig(fig: go.Figure, height: int = 340, legend_h: bool = True) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=36, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=INK, size=12, family="'Source Sans Pro', sans-serif"),
        colorway=PALETTE, showlegend=legend_h,
        legend=dict(orientation="h", y=1.12, x=0) if legend_h else {},
        xaxis=dict(gridcolor="#E3E9EF", zeroline=False),
        yaxis=dict(gridcolor="#E3E9EF", zeroline=False),
    )
    return fig
