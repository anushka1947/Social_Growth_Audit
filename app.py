"""
app.py — Streamlit dashboard for the Social Media Growth Audit.

Launch with:  streamlit run app.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import seaborn as sns
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src.metrics import (
    compute_mau,
    compute_cohort_retention,
    compute_resurrection_rate,
    compute_resurrection_rate_vs_mau,
    compute_engagement_depth,
    compute_new_vs_returning,
)

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Growth Audit Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Dark-themed metric cards */
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 12px;
        padding: 16px 20px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.3);
    }
    div[data-testid="stMetric"] label {
        color: #a0aec0 !important;
        font-size: 0.85rem !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: #e2e8f0 !important;
        font-weight: 700 !important;
    }
    
    /* Tab styling */
    .stTabs [data-baseweb="tab"] {
        font-size: 1rem;
        font-weight: 600;
    }
    
    /* Sidebar polish */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f0c29 0%, #1a1a2e 100%);
    }
    section[data-testid="stSidebar"] .stMarkdown p,
    section[data-testid="stSidebar"] .stMarkdown h1,
    section[data-testid="stSidebar"] .stMarkdown h2,
    section[data-testid="stSidebar"] .stMarkdown h3 {
        color: #e2e8f0;
    }
    
    /* Hide default header */
    header[data-testid="stHeader"] {
        background: rgba(0,0,0,0);
    }
</style>
""", unsafe_allow_html=True)


# ── Data loading ─────────────────────────────────────────────────────────────

@st.cache_data
def load_sessions():
    df = pd.read_csv('data/processed/user_sessions.csv')
    df['event_date'] = pd.to_datetime(df['event_date'])
    df['signup_date'] = pd.to_datetime(df['signup_date'])
    df['event_month'] = df['event_date'].dt.to_period('M')
    df['signup_month'] = df['signup_date'].dt.to_period('M')
    return df


@st.cache_data
def load_precomputed():
    metrics = pd.read_csv('data/processed/metrics_monthly.csv')
    retention = pd.read_csv('data/processed/cohort_table.csv', index_col=0)
    retention.columns = [int(c) for c in retention.columns]
    return metrics, retention


df = load_sessions()
metrics_df, retention_matrix = load_precomputed()

# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("# 📊 Growth Audit")
    st.markdown("**SocialPulse App**")
    st.markdown("---")
    st.markdown(
        "Decomposing MAU to separate **real product-driven growth** "
        "from **acquisition-driven inflation**."
    )
    st.markdown("---")
    
    st.markdown("### Key Numbers")
    total_users = df['user_id'].nunique()
    total_events = len(df)
    date_start = df['event_date'].min().strftime('%b %Y')
    date_end = df['event_date'].max().strftime('%b %Y')
    
    st.markdown(f"- **Users:** {total_users:,}")
    st.markdown(f"- **Events:** {total_events:,}")
    st.markdown(f"- **Period:** {date_start} — {date_end}")
    
    st.markdown("---")
    dormancy_threshold = st.slider(
        "Dormancy threshold (days)",
        min_value=14, max_value=90, value=30, step=7,
        help="Users inactive for longer than this are classified as 'dormant'. "
             "Resurrections = dormant users who reappear in MAU."
    )

# ── Recompute resurrection with slider value ─────────────────────────────────
resurrection_df = compute_resurrection_rate(df, dormancy_days=dormancy_threshold)
final_mau = compute_resurrection_rate_vs_mau(
    compute_mau(df), resurrection_df
)

# ── Header ───────────────────────────────────────────────────────────────────
st.markdown(
    "# 📊 Social App Growth Audit Dashboard\n"
    "*Is our 20% MoM MAU growth real — or are we counting resurrected "
    "dormant users and one-session tourists as \"active\"?*"
)

# ── Top KPI row ──────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)

current_mau = int(metrics_df['mau'].iloc[-1])
prev_mau = int(metrics_df['mau'].iloc[-2])
mom_growth = metrics_df['mau_growth_pct'].iloc[-1]
avg_resurrection = final_mau['resurrection_rate'].mean()
last_resurrection = final_mau['resurrection_rate'].iloc[-1]

m1_avg = retention_matrix[1].dropna().mean() if 1 in retention_matrix.columns else 0
last_engagement = metrics_df['avg_engagement_depth'].iloc[-1] if 'avg_engagement_depth' in metrics_df.columns else 0

col1.metric("Current MAU", f"{current_mau:,}", delta=f"{mom_growth:.1f}% MoM")
col2.metric(
    "Resurrection Rate",
    f"{last_resurrection:.1f}%",
    delta=f"avg {avg_resurrection:.1f}%",
    delta_color="inverse",
    help="% of MAU who were dormant 30+ days"
)
col3.metric("Month-1 Retention", f"{m1_avg:.1f}%", help="Avg across all cohorts")
col4.metric("Engagement Depth", f"{last_engagement:.1f}", help="Meaningful actions/user/month")

st.markdown("---")

# ── Tabs ─────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "📈 MAU Overview",
    "🔄 Cohort Retention", 
    "👻 Resurrection Analysis",
    "💡 Growth Diagnosis",
])

# ── Tab 1: MAU Overview ─────────────────────────────────────────────────────
with tab1:
    st.subheader("Monthly Active Users Over Time")

    col_a, col_b = st.columns(2)

    with col_a:
        fig1, ax1 = plt.subplots(figsize=(10, 5))
        months_str = [str(m) for m in metrics_df['month']]
        x = range(len(metrics_df))
        ax1.bar(x, metrics_df['mau'], color='#3498DB', alpha=0.85, edgecolor='white', width=0.7)
        ax1.set_xticks(list(x))
        ax1.set_xticklabels(months_str, rotation=45, ha='right', fontsize=9)
        ax1.set_title('MAU (Monthly Active Users)', fontweight='bold', fontsize=13)
        ax1.set_ylabel('Users')
        ax1.grid(axis='y', alpha=0.25)
        for i, v in enumerate(metrics_df['mau']):
            ax1.text(i, v + 30, f'{v:,}', ha='center', va='bottom', fontsize=8, color='#2C3E50')
        plt.tight_layout()
        st.pyplot(fig1)
        plt.close(fig1)

    with col_b:
        fig2, ax2 = plt.subplots(figsize=(10, 5))
        growth_vals = metrics_df['mau_growth_pct'].fillna(0)
        colors = ['#27AE60' if v > 0 else '#E74C3C' for v in growth_vals]
        ax2.bar(x, growth_vals, color=colors, alpha=0.85, edgecolor='white', width=0.7)
        ax2.axhline(y=0, color='#2C3E50', linewidth=0.8)
        ax2.set_xticks(list(x))
        ax2.set_xticklabels(months_str, rotation=45, ha='right', fontsize=9)
        ax2.set_title('Month-over-Month Growth %', fontweight='bold', fontsize=13)
        ax2.set_ylabel('Growth %')
        ax2.grid(axis='y', alpha=0.25)
        plt.tight_layout()
        st.pyplot(fig2)
        plt.close(fig2)

    # New vs Returning breakdown
    st.subheader("New vs Returning Users")
    nvr = compute_new_vs_returning(df)
    fig3, ax3 = plt.subplots(figsize=(12, 5))
    months_nvr = [str(m) for m in nvr['month']]
    ax3.bar(range(len(nvr)), nvr['new_users'], label='New Users', color='#1ABC9C', alpha=0.85)
    ax3.bar(range(len(nvr)), nvr['returning_users'], bottom=nvr['new_users'],
            label='Returning Users', color='#3498DB', alpha=0.85)
    ax3.set_xticks(range(len(nvr)))
    ax3.set_xticklabels(months_nvr, rotation=45, ha='right')
    ax3.set_title('MAU Decomposition: New vs Returning', fontweight='bold', fontsize=13)
    ax3.set_ylabel('Users')
    ax3.legend()
    ax3.grid(axis='y', alpha=0.25)
    plt.tight_layout()
    st.pyplot(fig3)
    plt.close(fig3)


# ── Tab 2: Cohort Retention ─────────────────────────────────────────────────
with tab2:
    st.subheader("Cohort Retention Heatmap")
    st.markdown(
        "Each row = users who signed up in that month. "
        "Each column = % still active N months later."
    )

    max_period = st.slider("Show up to month", 2, 11, 7, key="heatmap_slider")

    display = retention_matrix.iloc[:, :max_period].copy()
    display.index = [str(i) for i in display.index]
    display.columns = [f"M+{c}" for c in display.columns]

    fig4, ax4 = plt.subplots(figsize=(14, 9))
    sns.heatmap(
        display, annot=True, fmt='.0f', cmap='YlOrRd_r',
        vmin=0, vmax=100, linewidths=0.6, linecolor='white',
        cbar_kws={'label': 'Retention %', 'shrink': 0.8}, ax=ax4,
    )
    ax4.set_xlabel('Months Since Signup', fontsize=12)
    ax4.set_ylabel('Signup Cohort', fontsize=12)
    ax4.set_title('Cohort Retention Matrix', fontweight='bold', fontsize=14)
    plt.tight_layout()
    st.pyplot(fig4)
    plt.close(fig4)

    # Month-1 retention trend
    st.subheader("Month-1 Retention Trend")
    st.markdown("The single best early signal of product health.")
    if 1 in retention_matrix.columns:
        m1 = retention_matrix[1].dropna()
        fig5, ax5 = plt.subplots(figsize=(12, 4))
        labels = [str(i) for i in m1.index]
        ax5.plot(range(len(m1)), m1.values, 'o-', color='#E67E22', linewidth=2.5, markersize=8)
        ax5.fill_between(range(len(m1)), m1.values, alpha=0.15, color='#E67E22')
        ax5.axhline(y=m1.mean(), linestyle='--', color='gray', label=f'Avg: {m1.mean():.1f}%')
        ax5.set_xticks(range(len(m1)))
        ax5.set_xticklabels(labels, rotation=45, ha='right')
        ax5.set_ylabel('Month-1 Retention %')
        ax5.set_title('Month-1 Retention Across Cohorts', fontweight='bold')
        ax5.legend()
        ax5.set_ylim(bottom=0)
        plt.tight_layout()
        st.pyplot(fig5)
        plt.close(fig5)


# ── Tab 3: Resurrection Analysis ────────────────────────────────────────────
with tab3:
    st.subheader(f"Resurrection Rate (dormancy = {dormancy_threshold} days)")
    st.markdown(
        f"Users inactive for **{dormancy_threshold}+ days** who reappear in MAU. "
        "These users inflate the headline number but represent weak engagement."
    )

    col_r1, col_r2 = st.columns(2)

    with col_r1:
        fig6, ax6 = plt.subplots(figsize=(10, 5))
        months_str_r = [str(m) for m in final_mau['month']]
        res_vals = final_mau['resurrection_rate'].fillna(0)
        ax6.plot(range(len(final_mau)), res_vals, 'o-', color='#E67E22', linewidth=2.5, markersize=7)
        ax6.fill_between(range(len(final_mau)), res_vals, alpha=0.18, color='#E67E22')
        ax6.axhline(y=25, color='#E74C3C', linestyle='--', alpha=0.6, label='Warning (25%)', linewidth=1.5)
        ax6.set_xticks(range(len(final_mau)))
        ax6.set_xticklabels(months_str_r, rotation=45, ha='right')
        ax6.set_title('Resurrection Rate Over Time', fontweight='bold', fontsize=13)
        ax6.set_ylabel('% of MAU')
        ax6.legend()
        ax6.grid(axis='y', alpha=0.25)
        plt.tight_layout()
        st.pyplot(fig6)
        plt.close(fig6)

    with col_r2:
        fig7, ax7 = plt.subplots(figsize=(10, 5))
        ax7.bar(range(len(final_mau)), final_mau['mau'], label='Total MAU', color='#3498DB', alpha=0.5)
        ax7.bar(range(len(final_mau)), final_mau['resurrected_users'],
                label='Resurrected Users', color='#E74C3C', alpha=0.85)
        ax7.set_xticks(range(len(final_mau)))
        ax7.set_xticklabels(months_str_r, rotation=45, ha='right')
        ax7.set_title('Resurrected Users vs Total MAU', fontweight='bold', fontsize=13)
        ax7.set_ylabel('Users')
        ax7.legend()
        ax7.grid(axis='y', alpha=0.25)
        plt.tight_layout()
        st.pyplot(fig7)
        plt.close(fig7)

    # Engagement depth
    st.subheader("Engagement Depth")
    if 'avg_engagement_depth' in metrics_df.columns:
        fig8, ax8 = plt.subplots(figsize=(12, 4))
        eng_vals = metrics_df['avg_engagement_depth']
        months_e = [str(m) for m in metrics_df['month']]
        ax8.plot(range(len(eng_vals)), eng_vals, 's-', color='#8E44AD', linewidth=2.5, markersize=7)
        ax8.fill_between(range(len(eng_vals)), eng_vals, alpha=0.15, color='#8E44AD')
        ax8.set_xticks(range(len(eng_vals)))
        ax8.set_xticklabels(months_e, rotation=45, ha='right')
        ax8.set_title('Meaningful Actions per Active User per Month', fontweight='bold', fontsize=13)
        ax8.set_ylabel('Actions / User')
        ax8.grid(axis='y', alpha=0.25)
        plt.tight_layout()
        st.pyplot(fig8)
        plt.close(fig8)


# ── Tab 4: Growth Diagnosis ─────────────────────────────────────────────────
with tab4:
    st.subheader("Automated Growth Diagnosis")

    # Resurrection assessment
    if avg_resurrection > 30:
        st.error(
            f"⚠️ **HIGH RESURRECTION RATE: {avg_resurrection:.1f}%** — "
            "Growth is campaign-dependent, not organic. Most 'active' users are actually "
            "resurrected dormant accounts driven back by push notifications."
        )
    elif avg_resurrection > 15:
        st.warning(
            f"⚡ **MODERATE RESURRECTION RATE: {avg_resurrection:.1f}%** — "
            "Re-engagement campaigns are contributing meaningfully to MAU. "
            "Monitor closely as this can mask declining organic retention."
        )
    else:
        st.success(
            f"✅ **HEALTHY RESURRECTION RATE: {avg_resurrection:.1f}%** — "
            "Growth appears predominantly organic. Resurrection is low, "
            "meaning most MAU users are genuinely active."
        )

    # Retention assessment
    if m1_avg < 20:
        st.error(f"🚨 **CRITICAL RETENTION: {m1_avg:.1f}%** Month-1 retention — product has a severe activation problem.")
    elif m1_avg < 40:
        st.warning(f"⚡ **LOW RETENTION: {m1_avg:.1f}%** Month-1 retention — typical for social apps, but room to improve.")
    else:
        st.success(f"✅ **STRONG RETENTION: {m1_avg:.1f}%** Month-1 retention — significantly above industry average.")

    # Engagement assessment
    eng_trend = "declining" if last_engagement < metrics_df['avg_engagement_depth'].iloc[0] else "improving"
    if eng_trend == "declining":
        st.warning(f"📉 **ENGAGEMENT DECLINING:** Depth dropped from {metrics_df['avg_engagement_depth'].iloc[0]:.1f} to {last_engagement:.1f} actions/user. More users, doing less.")
    else:
        st.info(f"📈 **ENGAGEMENT IMPROVING:** Depth rose from {metrics_df['avg_engagement_depth'].iloc[0]:.1f} to {last_engagement:.1f} actions/user — a positive signal.")

    st.markdown("---")
    st.subheader("Full Audit Report")

    report_path = os.path.join('reports', 'growth_audit_report.md')
    if os.path.exists(report_path):
        with open(report_path, 'r', encoding='utf-8') as f:
            report_content = f.read()
        st.markdown(report_content)
    else:
        st.warning("Report not found. Run Phase 4 (04_story.py) first.")

# ── Footer ───────────────────────────────────────────────────────────────────
st.markdown("---")
st.caption(
    "Growth Audit Framework — Built to separate signal from noise in MAU metrics | "
    "Data: Synthetic (5,000 users, Jan–Dec 2023)"
)
