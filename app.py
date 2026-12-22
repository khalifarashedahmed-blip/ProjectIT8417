"""Event ticketing dashboard: one live app connected to all four databases.
Run it from the project folder with: .venv\\Scripts\\streamlit run app.py"""
import sys
from pathlib import Path

import streamlit as st

# The dashboard reuses the project's own scripts, so Python must know where they are
ROOT = Path(__file__).resolve().parent
for folder in ("etl", "mongo", "vector"):
    path = str(ROOT / folder)
    if path not in sys.path:
        sys.path.append(path)

from dashboard.theme import apply_theme  # noqa: E402

st.set_page_config(page_title="Event Ticketing", page_icon="🎫", layout="wide")

# One page per database. Each page is its own file in the dashboard folder.
page = st.navigation([
    st.Page("dashboard/home.py", title="Home", icon=":material/home:", default=True),
    st.Page("dashboard/operational.py", title="Operational data", icon=":material/database:"),
])
apply_theme(page.title)
page.run()
