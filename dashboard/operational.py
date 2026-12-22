"""Operational page: live view of both PostgreSQL schemas."""
import pandas as pd
import psycopg
import streamlit as st

from extract_load import SECRETS, SOURCE_TABLES

SCHEMA_NAMES = {"citywide_events": "Citywide Events", "partner_venue": "Partner Venue"}
NOTES = {
    "citywide_events": "Modern system: normalised tables, unique emails, prices stored once per ticket type.",
    "partner_venue": "Older system: names, prices and seat classes are typed freely, so it has duplicates "
                     "and missing values. The Databricks pipeline cleans them.",
}


def read_table(schema, table):
    # schema and table only come from the fixed list in SOURCE_TABLES, never from typed text
    with psycopg.connect(SECRETS["postgres"]["url"]) as pg:
        result = pg.execute(f"SELECT * FROM {schema}.{table} ORDER BY 1 DESC")
        return pd.DataFrame(result.fetchall(), columns=[c.name for c in result.description])


st.title("Operational data")
st.write("Live data from PostgreSQL. The two sellers store the same kind of information in different ways.")

schema = st.radio("Seller", list(SOURCE_TABLES), format_func=SCHEMA_NAMES.get, horizontal=True)
st.info(NOTES[schema])

table = st.selectbox("Table", SOURCE_TABLES[schema])
data = read_table(schema, table)

rows, columns = st.columns(2)
rows.metric("Rows", f"{len(data):,}")
columns.metric("Columns", len(data.columns))
st.dataframe(data, hide_index=True, width="stretch")
