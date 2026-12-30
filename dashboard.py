import html
import sqlite3

import altair as alt
import pandas as pd
import requests
import streamlit as st

from src.ai_agent import generate_brief
from src.ingestion import TIMESPANS, connect, sync_data
from src.scoring import HIGH, MEDIUM, calculate_risk_scores, level

st.set_page_config(page_title="SpendSignal AI", page_icon=":material/query_stats:", layout="wide")

COLOURS = {"High": "#b42318", "Medium": "#b54708", "Low": "#067647"}
PERIODS = {"24h": "Last 24 hours", "7d": "Last 7 days", "30d": "Last 30 days"}

# What a finance team could check first. Suggestions to discuss, not advice.
ACTIONS = {
    "Logistics": ("Ask for approval on new freight surcharges and compare spot with contract rates.",
                  "Request quotes from a second carrier and read the fuel clauses."),
    "Cloud Software": ("Pause new licences until each has an owner and a budget.",
                       "Review unused seats before the next renewal."),
    "Energy": ("Check how much of next year's use has a fixed price.",
               "Compare the current tariff with a longer contract."),
    "Travel": ("Book needed trips now and move the rest online.",
               "Prefer rail for short routes and book earlier."),
    "Office Supplies": ("Bundle orders with one supplier and agree a price limit.",
                        "Move large orders to the next framework contract."),
    "Professional Services": ("Agree fee caps before new work starts.",
                              "Compare hourly rates across firms."),
    "Marketing Spend": ("Review the most expensive campaigns this week.",
                        "Set a cost limit per campaign."),
    "Hardware": ("Bring forward purchases that cannot wait, delay the rest.",
                 "Ask suppliers how long today's quotes hold."),
}


def refresh(timespan):
    try:
        with st.spinner("Reading the news..."):
            sync_data(timespan)
            calculate_risk_scores()
            generate_brief()
    except (ConnectionError, requests.RequestException, sqlite3.Error) as error:
        st.session_state.problem = str(error)
    else:
        st.session_state.problem = None


def load():
    conn = connect()
    scores = pd.read_sql_query("SELECT * FROM scores", conn)
    news = pd.read_sql_query("SELECT category, title, publisher, published, direction, url FROM headlines", conn)
    run = conn.execute("SELECT timespan, finished_at, failed, brief, brief_source FROM runs ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    return scores, news, run


scores, news, run = load()

st.title("SpendSignal AI")
st.write("Which spend categories do this period's headlines say are getting dearer or harder to supply?")

left, right, _ = st.columns([1, 1, 3], vertical_alignment="bottom")
current = run[0] if run else "7d"
timespan = left.selectbox("Period", TIMESPANS, index=TIMESPANS.index(current), format_func=PERIODS.get)
if right.button("Read the news", type="primary", width="stretch") or run is None or timespan != current:
    refresh(timespan)
    scores, news, run = load()

if st.session_state.get("problem"):
    st.error(st.session_state.problem)
if run is None:
    st.stop()

st.caption(f"{PERIODS[run[0]]}, read {run[1]} UTC. {len(news)} headlines from Google News.")
if run[2]:
    st.warning(f"Could not read: {run[2]}. These categories have no score in this run.")

scores["level"] = [level(None if pd.isna(value) else value) for value in scores["score"]]
scored = scores.dropna(subset=["score"]).sort_values("score", ascending=False)
thin = scores[scores["score"].isna()]

chart_side, brief_side = st.columns([3, 2], gap="large")
with chart_side:
    st.subheader("Cost pressure in the news")
    if scored.empty:
        st.write("Not enough clear headlines to score any category.")
    else:
        base = alt.Chart(scored).encode(
            y=alt.Y("category:N", sort=None, title=None, axis=alt.Axis(labelLimit=200, labelFontSize=14, ticks=False, domain=False)),
            x=alt.X("score:Q", scale=alt.Scale(domain=[0, 100]), title="0 = all relief, 50 = balanced, 100 = all pressure",
                    axis=alt.Axis(values=[0, 50, 100], grid=True)),
            tooltip=[alt.Tooltip("category", title="Category"), alt.Tooltip("score", title="Score"),
                     alt.Tooltip("rising", title="Rising"), alt.Tooltip("falling", title="Falling"),
                     alt.Tooltip("total", title="All headlines")],
        )
        bars = base.mark_bar(height=22, cornerRadiusEnd=3).encode(
            color=alt.Color("level:N", legend=alt.Legend(title=None, orient="top"),
                            scale=alt.Scale(domain=list(COLOURS), range=list(COLOURS.values())))
        )
        numbers = base.mark_text(align="left", dx=6, fontSize=14, fontWeight="bold", color="gray").encode(text="score:Q")
        st.altair_chart((bars + numbers).properties(height=52 * len(scored) + 70), width="stretch")
    if not thin.empty:
        st.caption(f"Not enough clear news to score: {', '.join(thin['category'])}.")

with brief_side:
    st.subheader("Briefing")
    st.html(f"<p style='font-size:1.05rem;line-height:1.6'>{html.escape(run[3] or 'No briefing yet.')}</p>")
    st.caption("Written by Gemini from the scores and headlines on this page. Check it against them."
               if run[4] == "gemini" else "Built from the counts. Set GEMINI_API_KEY for a written briefing.")

flagged = scored[scored["score"] >= MEDIUM]
if not flagged.empty:
    st.subheader("What to check first")
    st.dataframe(
        pd.DataFrame({
            "Category": flagged["category"],
            "Level": flagged["level"],
            "Suggestion": [ACTIONS[c][0 if s >= HIGH else 1] for c, s in zip(flagged["category"], flagged["score"])],
        }),
        hide_index=True, width="stretch",
    )

st.subheader("The headlines behind the scores")
pick, only_clear = st.columns([1, 1], vertical_alignment="bottom")
category = pick.selectbox("Category", ["All", *scores["category"]])
if only_clear.toggle("Only headlines that count", value=True):
    news = news[news["direction"].isin(["rising", "falling"])]
if category != "All":
    news = news[news["category"] == category]
news["published"] = pd.to_datetime(news["published"], utc=True, format="ISO8601")
st.dataframe(
    news.sort_values("published", ascending=False)[["direction", "title", "publisher", "published", "category", "url"]],
    column_config={
        "direction": "Reads as", "title": st.column_config.TextColumn("Headline", width="large"),
        "publisher": "Publisher", "published": st.column_config.DatetimeColumn("Published (UTC)", format="D MMM, HH:mm"),
        "category": "Category", "url": st.column_config.LinkColumn("Source", display_text="Open"),
    },
    hide_index=True, width="stretch", height=420,
)
