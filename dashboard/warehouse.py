"""Warehouse page: run the ETL with "Sync now", then explore the star schema in charts."""
import threading
import traceback

import altair as alt
import pandas as pd
import streamlit as st

from dashboard.feedback import play_sound, show_box, show_result
from extract_load import databricks_connection
from run_etl import run_etl

SELLERS = ["Citywide Events", "Partner Venue"]
SELLER_COLORS = alt.Scale(domain=SELLERS, range=["#f0705f", "#7f6fe6"])   # tested for colour blindness

SALES_SQL = """
SELECT make_date(d.year, d.month, 1) AS month, e.venue_name, e.category, s.source_name,
       COUNT(*) AS sales, SUM(f.quantity) AS tickets, CAST(SUM(f.amount) AS DOUBLE) AS revenue
FROM workspace.gold.fact_ticket_sale f
JOIN workspace.gold.dim_date d         ON d.date_key = f.date_key
JOIN workspace.gold.dim_event e        ON e.event_key = f.event_key
JOIN workspace.gold.dim_venue_source s ON s.source_key = f.source_key
GROUP BY ALL
"""


@st.cache_data(ttl=600, show_spinner="Reading the warehouse...")   # changing a filter does not ask Databricks again
def load_sales():
    with databricks_connection() as db, db.cursor() as cur:
        cur.execute(SALES_SQL)
        sales = pd.DataFrame(cur.fetchall(), columns=[c[0] for c in cur.description])
    sales["month"] = pd.to_datetime(sales["month"])
    return sales


@st.cache_resource
def sync_lock():
    """One lock for all visitors: two syncs at the same time would overwrite each other's tables."""
    return threading.Lock()


def sync():
    if not sync_lock().acquire(blocking=False):
        show_result(False, "Another sync is already running. Please wait a minute.")
        return
    try:
        with st.spinner("Copying, cleaning and rebuilding the warehouse. This takes about a minute..."):
            st.session_state.sync_result = run_etl()
        load_sales.clear()                       # the charts below must show the new data
        play_sound(True)
    except Exception:
        traceback.print_exc()
        st.session_state.pop("sync_result", None)
        show_result(False, "The sync failed. Please try again.")
    finally:
        sync_lock().release()


def show_sync_result(result):
    before, after = result["before"], result["after"]
    new_rows, new_revenue = after["fact_rows"] - before["fact_rows"], after["revenue_bhd"] - before["revenue_bhd"]
    show_box(True, f"Sync finished in {result['seconds']:.0f} seconds. "
                   + (f"Change in sales: {new_rows:+,}." if new_rows else "There were no new sales."))
    columns = st.columns(4)
    columns[0].metric("Sales before", f"{before['fact_rows']:,}")
    columns[1].metric("Sales after", f"{after['fact_rows']:,}", f"{new_rows:+,}")
    columns[2].metric("Revenue before (BHD)", f"{before['revenue_bhd']:,.2f}")
    columns[3].metric("Revenue after (BHD)", f"{after['revenue_bhd']:,.2f}", f"{new_revenue:+,.2f}")
    with st.expander("What the cleaning removed"):
        st.dataframe(pd.DataFrame([tuple(row) for row in result["cleaning"]],
                                  columns=["Data", "Rows before cleaning", "Rows after cleaning"]), hide_index=True)


def venue_chart(sales):
    venues = sales.groupby(["venue_name", "source_name"], as_index=False)["revenue"].sum()
    totals = venues.groupby("venue_name", as_index=False)["revenue"].sum().sort_values("revenue", ascending=False)
    y = alt.Y("venue_name:N", sort=list(totals["venue_name"]), title=None,
              axis=alt.Axis(labelLimit=220, labelOverlap=False, ticks=False, domain=False))
    bars = alt.Chart(venues).mark_bar(size=18, stroke="#13051f", strokeWidth=2, cornerRadiusEnd=4).encode(
        x=alt.X("revenue:Q", title="Revenue (BHD)", axis=alt.Axis(format="~s", tickCount=5)), y=y,
        color=alt.Color("source_name:N", scale=SELLER_COLORS, title=None, legend=alt.Legend(orient="top")),
        order="source_name:N",
        tooltip=[alt.Tooltip("venue_name", title="Venue"), alt.Tooltip("source_name", title="Seller"),
                 alt.Tooltip("revenue", title="Revenue (BHD)", format=",.2f")])
    labels = alt.Chart(totals).mark_text(align="left", dx=6, color="#f9eef6").encode(
        x="revenue:Q", y=y, text=alt.Text("revenue:Q", format=",.0f"))
    return (bars + labels).properties(height=34 * len(totals) + 130)


def month_chart(sales):
    # Months without sales count as 0, otherwise the line would skip over them
    months = pd.date_range(sales["month"].min(), sales["month"].max(), freq="MS", name="month")
    monthly = (sales.pivot_table(index="month", columns="source_name", values="revenue", aggfunc="sum")
               .reindex(months).fillna(0).reset_index()
               .melt("month", var_name="source_name", value_name="revenue"))
    return alt.Chart(monthly).mark_line(strokeWidth=2, point=alt.OverlayMarkDef(size=64)).encode(
        x=alt.X("month:T", title=None, axis=alt.Axis(format="%b %Y", grid=False, labelOverlap=True)),
        y=alt.Y("revenue:Q", title="Revenue (BHD)", axis=alt.Axis(format="~s", tickCount=5)),
        color=alt.Color("source_name:N", scale=SELLER_COLORS, title=None, legend=alt.Legend(orient="top")),
        tooltip=[alt.Tooltip("month:T", title="Month", format="%B %Y"), alt.Tooltip("source_name", title="Seller"),
                 alt.Tooltip("revenue", title="Revenue (BHD)", format=",.2f")]).properties(height=320)


st.title("Sales warehouse")
st.write("Sales from both sellers, cleaned and merged in Databricks. New orders appear here after a sync.")

if st.button("Sync now", type="primary", icon=":material/sync:"):
    sync()
if "sync_result" in st.session_state:
    show_sync_result(st.session_state.sync_result)

sales = load_sales()
seller_filter, category_filter = st.columns(2)
seller = seller_filter.segmented_control("Seller", ["Both", *SELLERS], default="Both", required=True)
category = category_filter.selectbox("Category", ["All categories", *sorted(sales["category"].unique())])
if seller != "Both":
    sales = sales[sales["source_name"] == seller]
if category != "All categories":
    sales = sales[sales["category"] == category]

if sales.empty:
    st.info("This seller has no sales in this category.")
else:
    numbers = st.columns(3)
    numbers[0].metric("Sales", f"{sales['sales'].sum():,}")
    numbers[1].metric("Tickets", f"{sales['tickets'].sum():,}")
    numbers[2].metric("Revenue (BHD)", f"{sales['revenue'].sum():,.2f}")

    st.subheader("Revenue by venue")
    st.altair_chart(venue_chart(sales), width="stretch")
    st.subheader("Revenue by month")
    st.altair_chart(month_chart(sales), width="stretch")
    with st.expander("See the numbers as a table"):
        st.dataframe(sales.sort_values("month", ascending=False), hide_index=True, width="stretch", column_config={
            "month": st.column_config.DateColumn("Month", format="MMM YYYY"), "venue_name": "Venue",
            "category": "Category", "source_name": "Seller", "sales": "Sales", "tickets": "Tickets",
            "revenue": st.column_config.NumberColumn("Revenue (BHD)", format="%.2f")})
