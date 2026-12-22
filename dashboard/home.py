"""Home page: explains the project and checks all four databases live."""
from concurrent.futures import ThreadPoolExecutor

import psycopg
import streamlit as st

from dashboard.feedback import play_sound, show_box
from import_events import SECRETS, mongo_db
from run_etl import fact_summary


def check_postgres():
    with psycopg.connect(SECRETS["postgres"]["url"], connect_timeout=15) as pg:
        orders = pg.execute("SELECT COUNT(*) FROM citywide_events.order_header").fetchone()[0]
        purchases = pg.execute("SELECT COUNT(*) FROM partner_venue.purchase").fetchone()[0]
    return f"{orders + purchases:,} orders in both schemas"


def check_databricks():
    return f"{fact_summary()['fact_rows']:,} sales in the fact table"


def check_mongodb():
    return f"{mongo_db().event_reviews.count_documents({})} events with reviews and likes"


def check_pgvector():
    with psycopg.connect(SECRETS["postgres"]["url"], connect_timeout=15) as pg:
        count = pg.execute("SELECT COUNT(*) FROM citywide_events.event_embeddings").fetchone()[0]
    return f"{count} event embeddings"


DATABASES = [
    ("PostgreSQL", "Daily operations: customers, events and orders", check_postgres),
    ("Databricks", "Data warehouse: clean, merged data for analysis", check_databricks),
    ("MongoDB", "Reviews, ratings and likes", check_mongodb),
    ("pgvector", "Search for events by meaning", check_pgvector),
]

st.title("Event Ticketing")
st.write("Two ticket sellers, **Citywide Events** and **Partner Venue**, brought together using four databases.")

check = st.button("Check all connections", type="primary")
st.caption("Databricks can take a little longer if it has been resting.")

results = {}
if check:
    # Check all four at the same time, so the page only waits for the slowest one
    with st.spinner("Connecting to all four databases..."), ThreadPoolExecutor() as pool:
        jobs = {name: pool.submit(function) for name, _, function in DATABASES}
        for name, job in jobs.items():
            try:
                results[name] = (True, job.result())
            except Exception as error:  # one broken database must not hide the others
                print(f"{name} check failed: {type(error).__name__}")
                results[name] = (False, "Could not connect")

for column, (name, purpose, _) in zip(st.columns(2) + st.columns(2), DATABASES):
    with column.container(key=f"card_{name}", height="stretch"):
        st.subheader(name)
        st.write(purpose)
        if name in results:
            show_box(*results[name])

if results:  # one sound for all four: "perfect" only if every database works
    play_sound(all(ok for ok, _ in results.values()))
