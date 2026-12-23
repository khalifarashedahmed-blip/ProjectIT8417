"""Event ticketing dashboard: one live app connected to all four databases.
Run it from the project folder with: .venv\\Scripts\\streamlit run app.py"""
import sys
import traceback
from pathlib import Path

import streamlit as st

# The dashboard reuses the project's own scripts, so Python must know where they are
ROOT = Path(__file__).resolve().parent
for folder in ("etl", "mongo", "vector"):
    path = str(ROOT / folder)
    if path not in sys.path:
        sys.path.append(path)

from dashboard.access import has_access, is_our_pc  # noqa: E402
from dashboard.feedback import show_result  # noqa: E402
from dashboard.theme import apply_theme  # noqa: E402

st.set_page_config(page_title="Event Ticketing", page_icon="🎫", layout="wide")

# One page per database. Each page is its own file in the dashboard folder.
page = st.navigation([
    st.Page("dashboard/home.py", title="Home", icon=":material/home:", default=True),
    st.Page("dashboard/operational.py", title="Operational data", icon=":material/database:"),
    st.Page("dashboard/search.py", title="Find events", icon=":material/search:"),
    st.Page("dashboard/warehouse.py", title="Sales warehouse", icon=":material/bar_chart:"),
    st.Page("dashboard/reviews.py", title="Reviews", icon=":material/reviews:"),
], position="sidebar" if is_our_pc() or st.session_state.get("access_ok") else "hidden")
apply_theme(page.title)
try:
    if has_access():
        page.run()
except Exception:  # any page: a friendly message for the user, the details in the terminal for us
    traceback.print_exc()
    show_result(False, "Something went wrong on this page. Please try again.")
