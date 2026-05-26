import os
import sqlite3
import pandas as pd
import streamlit as st
import plotly.express as px
from datetime import datetime

# Import ingestion, scoring, and ai_agent
from src.ingestion import sync_data, DB_PATH
from src.scoring import calculate_risk_scores, CATEGORY_WEIGHTS
from src.ai_agent import generate_ai_brief

# Page configurations
st.set_page_config(
    page_title="SpendSignal AI — CFO Early Warning Radar",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Theme-Responsive Glassmorphic CSS Injections (100% Light & Dark Mode Compatible)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap');
    
    /* Typography Overrides */
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }
    
    /* Header styling */
    .dashboard-title {
        font-size: 42px;
        font-weight: 800;
        background: linear-gradient(90deg, #3b82f6 0%, #06b6d4 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 5px;
    }
    
    .dashboard-subtitle {
        color: #64748b;
        font-size: 16px;
        margin-bottom: 25px;
        font-weight: 400;
    }
    
    /* 
       Native Streamlit Container Overrides:
       Styles st.container(border=True) as a premium glassmorphic B2B card.
       Uses a neutral transparent base that blends flawlessly into both Light and Dark modes!
    */
    div[data-testid="stVerticalBlockBorderOnly"] {
        background: rgba(128, 128, 128, 0.05) !important;
        border: 1px solid rgba(128, 128, 128, 0.1) !important;
        border-radius: 16px !important;
        padding: 24px !important;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.05) !important;
        backdrop-filter: blur(12px) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        margin-bottom: 20px !important;
    }
    
    /* Automatically style Markdown Subheaders (###) inside border containers as Card Headers */
    div[data-testid="stVerticalBlockBorderOnly"] h3 {
        font-size: 17px !important;
        font-weight: 600 !important;
        color: #3b82f6 !important; /* Soft B2B blue accent */
        border-bottom: 1px solid rgba(128, 128, 128, 0.1) !important;
        padding-bottom: 10px !important;
        margin-bottom: 15px !important;
        margin-top: 0px !important;
        letter-spacing: 0.5px !important;
    }
    
    /* Static Metric glass-card styles (fully self-contained, alignment-safe) */
    .glass-card {
        background: rgba(128, 128, 128, 0.05);
        border: 1px solid rgba(128, 128, 128, 0.1);
        border-radius: 16px;
        padding: 24px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.05);
        backdrop-filter: blur(12px);
        margin-bottom: 20px;
    }
    
    .glass-card-header {
        font-size: 13px;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        color: #64748b; /* Slate gray */
        font-weight: 600;
        margin-bottom: 12px;
    }
    
    /* Risk Badges and metrics */
    .metric-value-high {
        font-size: 32px;
        font-weight: 800;
        color: #ef4444;
        text-shadow: 0 0 15px rgba(239, 68, 68, 0.2);
    }
    
    .metric-value-med {
        font-size: 32px;
        font-weight: 800;
        color: #f59e0b;
        text-shadow: 0 0 15px rgba(245, 158, 11, 0.2);
    }
    
    .metric-value-low {
        font-size: 32px;
        font-weight: 800;
        color: #10b981;
        text-shadow: 0 0 15px rgba(16, 185, 129, 0.2);
    }
    
    /* Streamlit overrides for inputs and widgets */
    div[data-testid="stSidebar"] {
        border-right: 1px solid rgba(128, 128, 128, 0.1);
    }
</style>
""", unsafe_allow_html=True)

# Static Workflow Actions Matrix matching threat levels
WORKFLOW_ACTIONS = {
    "Logistics": {
        "High": "🔒 HIGH RISK ACTION: Enforce mandatory pre-approvals on all freight surcharges > $1,000. Immediately lock in spot-rates for critical shipping lanes.",
        "Medium": "⚠️ MEDIUM RISK ACTION: Request spot-rate quotes from alternative carriers. Audit ocean cargo logistics contracts for dynamic fuel clauses.",
        "Low": "✅ LOW RISK: Logistics overheads stable. Standard cargo monitoring applies."
    },
    "Cloud Software": {
        "High": "🔒 HIGH RISK ACTION: Freeze all non-essential cloud sandbox instances. Mandate executive CFO sign-off for any new SaaS licenses > $200/mo.",
        "Medium": "⚠️ MEDIUM RISK ACTION: Perform a dynamic seat license audit using Moss card logs. Terminate redundant SaaS seats in underutilized divisions.",
        "Low": "✅ LOW RISK: SaaS rates stable. Maintain current licensing schedules."
    },
    "Energy": {
        "High": "🔒 HIGH RISK ACTION: Trigger emergency energy-hedging clauses in supply contracts. Temporarily scale back energy-intensive production spikes.",
        "Medium": "⚠️ MEDIUM RISK ACTION: Review corporate building efficiency goals. Evaluate multi-year Power Purchase Agreements (PPAs).",
        "Low": "✅ LOW RISK: Energy rates are trading within normal margins."
    },
    "Travel": {
        "High": "🔒 HIGH RISK ACTION: Enforce strict travel caps. Block premium bookings; auto-flag all corporate flights > €500 and delay regional travel by 30 days.",
        "Medium": "⚠️ MEDIUM RISK ACTION: Encourage hybrid meeting alternatives. Recommend rail travel for domestic regional visits instead of commercial air travel.",
        "Low": "✅ LOW RISK: Travel pricing is nominal. Standard travel pre-approvals apply."
    },
    "Office Supplies": {
        "High": "🔒 HIGH RISK ACTION: Centralize purchasing with 2 core vendors under capped monthly limits. Freeze bulk ergonomic furniture procurement.",
        "Medium": "⚠️ MEDIUM RISK ACTION: Encourage digital documentation to reduce paper overheads. Delay non-essential office accessory orders.",
        "Low": "✅ LOW RISK: Office supply pricing nominal. Fulfill orders as standard."
    },
    "Professional Services": {
        "High": "🔒 HIGH RISK ACTION: Enforce absolute caps on consulting billing hours. Freeze onboarding of advisory retainers not approved by the CFO.",
        "Medium": "⚠️ MEDIUM RISK ACTION: Review statement of work (SOW) deliverables for all external firms. Renegotiate standard hourly billing rate schedules.",
        "Low": "✅ LOW RISK: Service contracts operating within expected margins."
    },
    "Marketing Spend": {
        "High": "🔒 HIGH RISK ACTION: Instantly pause high-CPC keywords on search networks. Audit agency commissions and reallocate marketing budgets to organic hubs.",
        "Medium": "⚠️ MEDIUM RISK ACTION: Adjust B2B bidding strategies downward on highly competitive ad groups. Maintain strict Cost-Per-Acquisition limits.",
        "Low": "✅ LOW RISK: B2B advertising auctions nominal. Maintain campaign momentum."
    },
    "Hardware": {
        "High": "🔒 HIGH RISK ACTION: Delay all standard employee laptop replacement cycles by 90 days. Procurement limited to pre-approved wholesale channels.",
        "Medium": "⚠️ MEDIUM RISK ACTION: Perform a physical audit of local IT warehouse hardware. Consider leasing legacy systems vs purchasing.",
        "Low": "✅ LOW RISK: Hardware parts availability stable. Maintain standard replacement cycle."
    }
}

# Helper database functions
def db_has_data():
    """Checks if the SQLite database is ready and contains articles."""
    if not os.path.exists(DB_PATH):
        return False
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM articles")
        count = cursor.fetchone()[0]
        conn.close()
        return count > 0
    except Exception:
        return False

def get_latest_brief():
    """Pulls the most recent brief from sqlite."""
    if not db_has_data():
        return "No brief has been compiled yet. Trigger a live sync."
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT brief FROM ai_briefs ORDER BY id DESC LIMIT 1")
        row = cursor.fetchone()
        conn.close()
        return row[0] if row else None
    except Exception:
        return None

def load_data():
    """Loads scores and articles from SQLite."""
    conn = sqlite3.connect(DB_PATH)
    # Load scores
    scores_df = pd.read_sql_query("SELECT category, score, signals_count FROM risk_scores", conn)
    # Load articles
    articles_df = pd.read_sql_query("SELECT title, url, domain, seendate, category FROM articles ORDER BY id DESC", conn)
    conn.close()
    return scores_df, articles_df

# Initialize session state for loaded timespan to enable fully reactive auto-syncs
if 'loaded_timespan' not in st.session_state:
    st.session_state.loaded_timespan = None

# --- SIDEBAR CONTROLS ---
st.sidebar.markdown("<h2 style='color:#3b82f6;'>⚙️ Control Hub</h2>", unsafe_allow_html=True)

# 2. Ingestion Settings
st.sidebar.markdown("---")
st.sidebar.markdown("### Ingestion Scope")

# Set the dropdown value based on session state, default to "24h"
default_index = 0
if st.session_state.loaded_timespan in ["24h", "7d", "30d"]:
    default_index = ["24h", "7d", "30d"].index(st.session_state.loaded_timespan)

timespan = st.sidebar.selectbox("Google News Lookback Range", ["24h", "7d", "30d"], index=default_index)

# Dynamic, fully reactive auto-ingest cycle on timespan changes or initial cold boot
if st.session_state.loaded_timespan != timespan:
    with st.spinner(f"Timeframe shifted to '{timespan}'! Automatically sync-fetching fresh live Google News..."):
        sync_data(timespan=timespan)
        calculate_risk_scores()
        generate_ai_brief()
        st.session_state.loaded_timespan = timespan
        st.toast(f"Successfully loaded and verified live {timespan} lookback context!", icon="📡")
        st.rerun()

# Load DB data (guaranteed to have the fresh, verified data for this timespan)
scores_df, articles_df = load_data()

# 3. Actions
st.sidebar.markdown("---")
if st.sidebar.button("📡 Ingest Live News & Recalculate", width="stretch"):
    with st.spinner("Querying Google News RSS and running link verification..."):
        # Run manual fresh sync and update data
        sync_data(timespan=timespan)
        calculate_risk_scores()
        generate_ai_brief()
        st.toast("Success: Refreshed live Google News data with 100% verified links!")
        st.rerun()

if st.sidebar.button("✍️ Regenerate AI Brief", width="stretch"):
    with st.spinner("Synthesizing CFO brief..."):
        generate_ai_brief()
        st.toast("Success: Refreshed brief!")
        st.rerun()

st.sidebar.markdown("---")
st.sidebar.markdown(f"""
<div style='color:#64748b; font-size:12px; text-align:center;'>
    SpendSignal AI MVP v1.6<br/>
    Active Database: <b>spendsignal.db</b><br/>
    Verified Signals: <b>{len(articles_df)}</b>
</div>
""", unsafe_allow_html=True)


# --- MAIN PANEL ---
st.markdown("<div class='dashboard-title'>📡 SpendSignal AI</div>", unsafe_allow_html=True)
st.markdown("<div class='dashboard-subtitle'>AI-Powered Macro Spend Risk & Market Intelligence Agent for B2B Finance Teams</div>", unsafe_allow_html=True)

# Compute quick metrics
highest_row = scores_df.sort_values(by="score", ascending=False).iloc[0]
highest_category = highest_row['category']
highest_score = highest_row['score']
total_signals = scores_df['signals_count'].sum()

# Dynamic metric badge classes
metric_class = "metric-value-high"
if highest_score < 40:
    metric_class = "metric-value-low"
elif highest_score < 70:
    metric_class = "metric-value-med"

# Render custom HTML cards - Self-contained structure to prevent layout shifts
col1, col2 = st.columns(2)
with col1:
    st.markdown(f"""
    <div class="glass-card">
        <div class="glass-card-header">🔴 Critical Risk Vector</div>
        <div style="display: flex; align-items: baseline; justify-content: space-between;">
            <span class="{metric_class}">{highest_category}</span>
            <span style="font-size: 24px; font-weight: 800;">
                {highest_score}<span style="font-size:14px; font-weight:400; color:#64748b;">/100</span>
            </span>
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="glass-card">
        <div class="glass-card-header">📊 Active Market Signals</div>
        <div style="display: flex; align-items: baseline; justify-content: space-between;">
            <span class="metric-value-low" style="color: #3b82f6; text-shadow: 0 0 15px rgba(59, 130, 246, 0.2);">
                {total_signals}
            </span>
            <span style="font-size: 14px; color: #64748b;">
                Linked Verified Articles
            </span>
        </div>
    </div>
    """, unsafe_allow_html=True)

# Layout for AI Brief and Chart using fully native alignment-safe containers
col_left, col_right = st.columns([1, 1.1])

with col_left:
    with st.container(border=True):
        st.markdown("### 🤖 Executive CFO Briefing")
        brief_text = get_latest_brief() or "*Brief generating... click 'Ingest Live News' in the sidebar.*"
        # Render markdown directly inside the native styled card - resolves asterisks (*) rendering perfectly!
        st.markdown(brief_text)

with col_right:
    # Plotly Bar Chart of category scores
    sorted_scores = scores_df.sort_values(by="score", ascending=True)
    
    # Custom color gradient based on score value
    fig = px.bar(
        sorted_scores,
        x="score",
        y="category",
        orientation="h",
        text="score",
        labels={"score": "Risk Score", "category": "Category"},
        color="score",
        color_continuous_scale=["#10b981", "#f59e0b", "#ef4444"]
    )
    
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font_family='Outfit',
        font_color='#64748b',
        margin=dict(l=10, r=10, t=10, b=10),
        xaxis=dict(showgrid=True, gridcolor='rgba(128,128,128,0.1)', range=[0, 105]),
        yaxis=dict(showgrid=False),
        coloraxis_showscale=False
    )
    fig.update_traces(
        textposition='outside',
        marker_line_color='rgba(0,0,0,0)',
        hovertemplate="Category: <b>%{y}</b><br>Risk Score: <b>%{x}/100</b>"
    )
    
    with st.container(border=True):
        st.markdown("### 📈 Risk Score Matrix")
        st.plotly_chart(fig, width="stretch", config={'displayModeBar': False})

# Actionable Workflows using robust Streamlit Native Callouts
st.markdown("<h3 style='margin-top: 15px; margin-bottom: 15px;'>⚡ CFO Automated Workflow Playbook</h3>", unsafe_allow_html=True)
col_act1, col_act2 = st.columns(2)

with col_act1:
    with st.container(border=True):
        st.markdown("### 🔴 HIGH RISK ALERTS (≥ 70)")
        
        high_threat_found = False
        for _, row in scores_df.iterrows():
            cat = row['category']
            score = row['score']
            if score >= 70:
                high_threat_found = True
                rec_action = WORKFLOW_ACTIONS.get(cat, {}).get("High", "Consolidate spend.")
                st.error(f"**{cat} (Score: {score})**  \n{rec_action}")
                
        if not high_threat_found:
            st.markdown("<div style='font-size:13px; color:#64748b;'>No category scores currently exceed the 70 critical threshold.</div>", unsafe_allow_html=True)

with col_act2:
    with st.container(border=True):
        st.markdown("### ⚠️ MEDIUM RISK WARNINGS (40-69)")
        
        med_threat_found = False
        for _, row in scores_df.iterrows():
            cat = row['category']
            score = row['score']
            if 40 <= score < 70:
                med_threat_found = True
                rec_action = WORKFLOW_ACTIONS.get(cat, {}).get("Medium", "Audit card limits.")
                st.warning(f"**{cat} (Score: {score})**  \n{rec_action}")
                
        if not med_threat_found:
            st.markdown("<div style='font-size:13px; color:#64748b;'>No category scores currently reside within the 40-69 caution bracket.</div>", unsafe_allow_html=True)

# Evidence Table inside structured local card
with st.container(border=True):
    st.markdown("### 📰 Google News B2B Risk Ledger")
    
    if len(articles_df) > 0:
        # Dynamic date format inference - resolves timezone-aware RFC-822 strings!
        articles_df['seendate'] = pd.to_datetime(
            articles_df['seendate'], 
            format='mixed', 
            errors='coerce',
            utc=True
        ).dt.strftime('%b %d, %Y %H:%M')

        # Streamlit native dataframe with interactive hyperlinked config & full container width
        st.dataframe(
            articles_df,
            column_config={
                "title": st.column_config.TextColumn("News Headline", width="stretch"),
                "url": st.column_config.LinkColumn("Evidence Link", width="stretch", display_text="Source URL"),
                "domain": st.column_config.TextColumn("Publisher", width="stretch"),
                "seendate": st.column_config.TextColumn("Detected Time", width="stretch"),
                "category": st.column_config.TextColumn("Category Tag", width="stretch")
            },
            width="stretch",
            hide_index=True
        )
    else:
        st.markdown("<div style='color:#64748b; font-size:13px; text-align:center;'>No verified active articles in ledger. Click 'Ingest Live News' to sync.</div>", unsafe_allow_html=True)
