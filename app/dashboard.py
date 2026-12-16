"""Market anomaly monitor dashboard: streamlit run app/dashboard.py (or `make dashboard`).

Shows the latest alerts with their explanations, and one instrument's price with its alert days marked.
"""

from __future__ import annotations

import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # `streamlit run` does not add the project root

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from app import data  # noqa: E402
from detection.alerts import LIMIT  # noqa: E402

# Colours checked with the dataviz palette validator (first three categorical slots, light surface). Two are below
# 3:1 contrast on white, so each kind also has its own shape, a legend, tooltips and the table below the chart.
KIND_COLOURS = ["#257de0", "#f47230", "#00b894"]
KIND_SHAPES = ["circle", "square", "diamond"]
LINE = "#666666"
PERIODS = {"3 months": 91, "1 year": 365, "3 years": 3 * 365, "All": None}

st.set_page_config(page_title="Market anomaly monitor", layout="wide")


@st.cache_data(ttl=600)
def load():
    with data.connect() as conn:
        return data.alerts(conn), data.newest_days(conn)


@st.cache_data(ttl=600)
def load_prices(symbol: str) -> pd.DataFrame:
    with data.connect() as conn:
        return pd.DataFrame(data.prices(conn, symbol), columns=["date", "price"])


alerts, newest = load()
table = pd.DataFrame(
    [
        {
            "date": a.day,
            "instrument": a.symbol,
            "kind": a.kind,
            "price score": a.return_score,
            "volume score": a.volume_score,
            "explanation": a.explanation,
        }
        for a in alerts
    ]
)

st.title("Market anomaly monitor")
st.caption(
    "Unusual daily moves in 7 euro exchange rates and 5 crypto pairs, found with a robust z-score "
    f"(|score| > {LIMIT}). A record of what happened, not a forecast and not trading advice."
)

# Headline numbers
newest_any = max(newest.values())
last_30 = table[table["date"] > newest_any - timedelta(days=30)]
cols = st.columns(4)
cols[0].metric("Newest crypto day", str(newest.get("crypto", "none")))
cols[1].metric("Newest ECB rate day", str(newest.get("fx", "none")))
cols[2].metric("Alerts, last 30 days", len(last_30))
cols[3].metric("Alerts since 2020", len(table))

# Filters, in one row above the chart
symbols = sorted(table["instrument"].unique())
left, right = st.columns([1, 2])
symbol = left.selectbox("Instrument", symbols, index=symbols.index("BTCUSDT") if "BTCUSDT" in symbols else 0)
period = right.radio("Period", list(PERIODS), index=1, horizontal=True)

prices = load_prices(symbol)
days = PERIODS[period]
if days:
    prices = prices[prices["date"] > prices["date"].max() - timedelta(days=days)]
marked = table[(table["instrument"] == symbol) & table["date"].isin(prices["date"])].merge(prices, on="date")

st.subheader(f"{symbol}: {'reference rate' if symbol.startswith('EUR') else 'daily close'} and alert days")
x = alt.X("date:T", title=None, axis=alt.Axis(format="%b %Y", tickCount="month", labelOverlap=True))
y = alt.Y("price:Q", title=None, scale=alt.Scale(zero=False))
hover = alt.selection_point(fields=["date"], nearest=True, on="pointerover", empty=False, clear="pointerout")
line = alt.Chart(prices).mark_line(color=LINE, strokeWidth=2, strokeCap="round", strokeJoin="round").encode(x, y)
crosshair = (
    alt.Chart(prices)
    .mark_rule(color="#bbbbbb", strokeWidth=1)
    .encode(
        x,
        opacity=alt.condition(hover, alt.value(1), alt.value(0)),
        tooltip=[alt.Tooltip("date:T", title="Date"), alt.Tooltip("price:Q", title="Price", format=",.4~f")],
    )
    .add_params(hover)
)
dots = (
    alt.Chart(marked)
    .mark_point(filled=True, size=120, opacity=1, stroke="white", strokeWidth=2)
    .encode(
        x,
        y,
        color=alt.Color("kind:N", scale=alt.Scale(domain=list(data.KINDS), range=KIND_COLOURS), title="Alert"),
        shape=alt.Shape("kind:N", scale=alt.Scale(domain=list(data.KINDS), range=KIND_SHAPES), title="Alert"),
        tooltip=[
            alt.Tooltip("date:T", title="Date"),
            alt.Tooltip("kind:N", title="Alert"),
            alt.Tooltip("price score:Q", format="+.1f"),
            alt.Tooltip("volume score:Q", format="+.1f"),
            alt.Tooltip("explanation:N", title="Explanation"),
        ],
    )
)
chart = (
    (line + crosshair + dots)
    .properties(height=380)
    .configure_axis(grid=True, gridColor="#eeeeee", domainColor="#cccccc", tickColor="#cccccc", labelColor="#666666")
    .configure_legend(orient="top", labelColor="#191919", titleColor="#666666", symbolSize=120)
    .configure_view(strokeWidth=0)
)
st.altair_chart(chart, width="stretch")
st.caption(f"{len(marked)} alert days in this period. Hover over a dot for its explanation.")

st.subheader("Alerts")
show = table if st.toggle("All instruments", value=False) else table[table["instrument"] == symbol]
st.dataframe(
    show.head(200),
    hide_index=True,
    width="stretch",
    column_config={
        "price score": st.column_config.NumberColumn(format="%+.1f"),
        "volume score": st.column_config.NumberColumn(format="%+.1f"),
        "explanation": st.column_config.TextColumn(width="large"),
    },
)
st.caption(f"{min(200, len(show))} newest of {len(show)} alerts.")

st.divider()
st.caption(
    "Sources: European Central Bank (ECB), euro foreign exchange reference rates, which are for information only and "
    "not trading prices; Binance public data (data.binance.vision), CC BY-NC-SA 4.0. Returns, scores and alerts are "
    "calculations by this project. The detector was compared with a small, self-made list of events: "
    "docs/EVALUATION.md. ECB rate-decision study: docs/ECB_STUDY.md."
)
