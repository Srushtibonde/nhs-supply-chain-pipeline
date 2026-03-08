"""
NHS Supply Chain Analytics Pipeline
Dashboard: Streamlit Analytics App
Run with: streamlit run dashboard.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os

# ── Page config ────────────────────────────────────────────────
st.set_page_config(
    page_title="NHS Supply Chain Analytics",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Custom CSS ─────────────────────────────────────────────────
st.markdown("""
<style>
    .main { background-color: #f8f9fa; }
    .metric-card {
        background: white;
        padding: 20px;
        border-radius: 10px;
        border-left: 4px solid #005EB8;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .stMetric { background: white; padding: 15px; border-radius: 8px; }
    h1 { color: #003087; }
    h2, h3 { color: #005EB8; }
</style>
""", unsafe_allow_html=True)

GOLD_DIR = "data/gold"

@st.cache_data
def load_data():
    data = {}
    files = {
        "monthly":    "monthly_summary.csv",
        "practices":  "top_practices.csv",
        "regional":   "regional_breakdown.csv",
        "eps":        "eps_vs_non_eps.csv",
        "governance": "governance_summary.csv",
        "trend":      "practice_monthly_trend.csv",
    }
    for key, fname in files.items():
        path = os.path.join(GOLD_DIR, fname)
        if os.path.exists(path):
            data[key] = pd.read_csv(path)
        else:
            data[key] = pd.DataFrame()
    return data

data = load_data()

# ── Sidebar ────────────────────────────────────────────────────
st.sidebar.image("https://www.england.nhs.uk/wp-content/themes/nhsengland/static/img/nhs-logo.png", width=120)
st.sidebar.title("NHS Supply Chain")
st.sidebar.markdown("**Analytics Pipeline Dashboard**")
st.sidebar.markdown("---")
st.sidebar.markdown("### Pipeline Info")
st.sidebar.markdown("- **Data:** Practice Dispensing Data")
st.sidebar.markdown("- **Months:** Sep–Nov 2025")
st.sidebar.markdown("- **Architecture:** Medallion (Bronze → Silver → Gold)")
st.sidebar.markdown("- **Records:** 2,262,193")
st.sidebar.markdown("---")
page = st.sidebar.radio("Navigate", [
    "Executive Summary",
    "Monthly Trends",
    "Top Practices",
    "Regional Analysis",
    "EPS Analysis",
    "Data Governance"
])

# ── Header ─────────────────────────────────────────────────────
st.title("NHS Supply Chain Analytics Dashboard")
st.markdown("*Real NHS Practice Dispensing Data — Sep to Nov 2025 | 2,262,193 records processed*")
st.markdown("---")

# ══════════════════════════════════════════════════════════════
# PAGE 1: Executive Summary
# ══════════════════════════════════════════════════════════════
if page == "Executive Summary":
    st.header("Executive Summary")

    # KPI row
    col1, col2, col3, col4 = st.columns(4)

    if not data["monthly"].empty:
        total_items   = int(data["monthly"]["total_items"].sum())
        total_records = 2262193
        months        = len(data["monthly"])
        avg_monthly   = int(total_items / months)

        with col1:
            st.metric("Total Items Dispensed", f"{total_items:,}")
        with col2:
            st.metric("Total Records Processed", f"{total_records:,}")
        with col3:
            st.metric("Months Covered", str(months))
        with col4:
            st.metric("Avg Items / Month", f"{avg_monthly:,}")

    st.markdown("---")
    col_a, col_b = st.columns(2)

    # Monthly items trend
    with col_a:
        st.subheader("Monthly Dispensing Volume")
        if not data["monthly"].empty:
            fig = px.bar(
                data["monthly"],
                x="period", y="total_items",
                color="total_items",
                color_continuous_scale="Blues",
                labels={"period": "Month", "total_items": "Items Dispensed"},
                text="total_items"
            )
            fig.update_traces(texttemplate="%{text:,.0f}", textposition="outside")
            fig.update_layout(showlegend=False, coloraxis_showscale=False,
                              plot_bgcolor="white", height=350)
            st.plotly_chart(fig, use_container_width=True)

    # EPS vs non-EPS pie
    with col_b:
        st.subheader("EPS vs Non-EPS Items (Latest Month)")
        if not data["eps"].empty:
            latest = data["eps"].iloc[-1]
            fig = px.pie(
                values=[latest["total_eps_items"], latest["non_eps_items"]],
                names=["EPS Items", "Non-EPS Items"],
                color_discrete_sequence=["#005EB8", "#41B6E6"],
                hole=0.4
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)

    # Top 10 practices bar
    st.subheader("Top 10 Practices by Items Dispensed")
    if not data["practices"].empty:
        top10 = data["practices"].head(10)
        fig = px.bar(
            top10,
            x="total_items", y="organisation",
            orientation="h",
            color="total_items",
            color_continuous_scale="Blues",
            labels={"total_items": "Total Items", "organisation": "Practice"}
        )
        fig.update_layout(yaxis={"categoryorder": "total ascending"},
                          coloraxis_showscale=False,
                          plot_bgcolor="white", height=400)
        st.plotly_chart(fig, use_container_width=True)

# ══════════════════════════════════════════════════════════════
# PAGE 2: Monthly Trends
# ══════════════════════════════════════════════════════════════
elif page == "Monthly Trends":
    st.header("Monthly Dispensing Trends")

    if not data["monthly"].empty:
        fig = make_subplots(rows=2, cols=1,
                            subplot_titles=("Total Items Dispensed per Month",
                                            "Month-on-Month Change (%)"))

        fig.add_trace(go.Bar(
            x=data["monthly"]["period"],
            y=data["monthly"]["total_items"],
            marker_color="#005EB8",
            name="Total Items"
        ), row=1, col=1)

        fig.add_trace(go.Scatter(
            x=data["monthly"]["period"],
            y=data["monthly"]["items_pct_change"],
            mode="lines+markers+text",
            marker=dict(color="#41B6E6", size=10),
            line=dict(color="#41B6E6", width=2),
            text=data["monthly"]["items_pct_change"].apply(
                lambda x: f"{x:+.1f}%" if pd.notnull(x) else ""),
            textposition="top center",
            name="MoM Change %"
        ), row=2, col=1)

        fig.update_layout(height=600, plot_bgcolor="white", showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(data["monthly"].style.format({
            "total_items": "{:,.0f}",
            "record_count": "{:,.0f}",
            "items_pct_change": "{:+.2f}%"
        }), use_container_width=True)

# ══════════════════════════════════════════════════════════════
# PAGE 3: Top Practices
# ══════════════════════════════════════════════════════════════
elif page == "Top Practices":
    st.header("Top Practices by Items Dispensed")

    if not data["practices"].empty:
        n = st.slider("Show top N practices", 5, 50, 20)
        df_top = data["practices"].head(n)

        fig = px.bar(
            df_top,
            x="total_items", y="organisation",
            orientation="h",
            color="total_items",
            color_continuous_scale="Blues",
            labels={"total_items": "Total Items Dispensed", "organisation": "Practice Name"}
        )
        fig.update_layout(
            yaxis={"categoryorder": "total ascending"},
            coloraxis_showscale=False,
            plot_bgcolor="white",
            height=max(400, n * 22)
        )
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Full Data Table")
        st.dataframe(data["practices"].style.format({
            "total_items": "{:,.0f}",
            "record_count": "{:,.0f}"
        }), use_container_width=True)

# ══════════════════════════════════════════════════════════════
# PAGE 4: Regional Analysis
# ══════════════════════════════════════════════════════════════
elif page == "Regional Analysis":
    st.header("Regional Breakdown")

    if not data["regional"].empty:
        col1, col2 = st.columns(2)

        with col1:
            fig = px.bar(
                data["regional"].head(20),
                x="region", y="total_items",
                color="total_items",
                color_continuous_scale="Blues",
                labels={"region": "Region", "total_items": "Total Items"}
            )
            fig.update_layout(xaxis_tickangle=-45, coloraxis_showscale=False,
                              plot_bgcolor="white", height=450)
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            fig = px.pie(
                data["regional"].head(10),
                values="total_items", names="region",
                color_discrete_sequence=px.colors.sequential.Blues_r,
                title="Top 10 Regions Share"
            )
            fig.update_layout(height=450)
            st.plotly_chart(fig, use_container_width=True)

        st.dataframe(data["regional"].style.format({
            "total_items": "{:,.0f}"
        }), use_container_width=True)

# ══════════════════════════════════════════════════════════════
# PAGE 5: EPS Analysis
# ══════════════════════════════════════════════════════════════
elif page == "EPS Analysis":
    st.header("Electronic Prescription Service (EPS) Analysis")
    st.markdown("EPS items are digitally prescribed — a key NHS digital transformation metric.")

    if not data["eps"].empty:
        fig = go.Figure()
        fig.add_trace(go.Bar(name="EPS Items",
                             x=data["eps"]["period"],
                             y=data["eps"]["total_eps_items"],
                             marker_color="#005EB8"))
        fig.add_trace(go.Bar(name="Non-EPS Items",
                             x=data["eps"]["period"],
                             y=data["eps"]["non_eps_items"],
                             marker_color="#41B6E6"))
        fig.update_layout(barmode="stack", plot_bgcolor="white",
                          height=400, title="EPS vs Non-EPS Items by Month")
        st.plotly_chart(fig, use_container_width=True)

        # EPS adoption rate
        fig2 = px.line(data["eps"], x="period", y="eps_pct",
                       markers=True, labels={"eps_pct": "EPS Adoption (%)", "period": "Month"},
                       title="EPS Adoption Rate (%)")
        fig2.update_traces(line_color="#003087", marker_color="#005EB8", marker_size=10)
        fig2.update_layout(plot_bgcolor="white", height=300)
        st.plotly_chart(fig2, use_container_width=True)

        st.dataframe(data["eps"].style.format({
            "total_items": "{:,.0f}",
            "total_eps_items": "{:,.0f}",
            "non_eps_items": "{:,.0f}",
            "eps_pct": "{:.1f}%"
        }), use_container_width=True)

# ══════════════════════════════════════════════════════════════
# PAGE 6: Data Governance
# ══════════════════════════════════════════════════════════════
elif page == "Data Governance":
    st.header("Data Governance & Pipeline Quality")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Pipeline Architecture")
        st.markdown("""
        | Stage | Status | Records |
        |-------|--------|---------|
        | Raw (CSV) | ✅ Complete | 2,262,193 |
        | Bronze (Ingestion) | ✅ Complete | 2,262,193 |
        | Silver (Cleansed) | ✅ Complete | 2,262,193 |
        | Gold (Analytical) | ✅ Complete | 6 tables |
        | Streaming | ✅ Complete | 60 events |
        """)

        st.subheader("Quality Check Results")
        st.markdown("""
        | Check | Sep 2025 | Oct 2025 | Nov 2025 |
        |-------|----------|----------|----------|
        | No empty rows | ✅ | ✅ | ✅ |
        | Non-negative values | ✅ | ✅ | ✅ |
        | Completeness >80% | 18/20 | 18/20 | 18/20 |
        | Deduplication | ✅ | ✅ | ✅ |
        """)

    with col2:
        st.subheader("Governance Summary")
        if not data["governance"].empty:
            st.dataframe(data["governance"], use_container_width=True, hide_index=True)

        st.subheader("Metadata Catalogue")
        st.markdown("""
        Each pipeline run generates:
        - JSON schema catalogue per file
        - MD5 file hash for lineage tracking
        - Row counts, null rates, data types
        - Quality report with pass/fail per check
        - Full audit log with timestamps
        """)

    st.subheader("Tools & Azure Equivalents")
    st.markdown("""
    | Component | Tool Used | Azure Equivalent |
    |-----------|-----------|-----------------|
    | Orchestration | Python Orchestrator | Azure Data Factory |
    | Data Lake | Medallion folder structure | ADLS Gen2 |
    | Warehouse | DuckDB | Azure Synapse |
    | Data Quality | Custom rules engine | Azure Purview |
    | Streaming | Event simulation | Azure Event Hubs |
    | BI Layer | Streamlit + Plotly | Power BI Service |
    """)

st.markdown("---")
st.markdown("*Built by Srushti Bonde | NHS Supply Chain Analytics Pipeline | Real NHSBSA Open Data*")
