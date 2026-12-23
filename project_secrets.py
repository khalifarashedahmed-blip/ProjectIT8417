"""One place that reads the passwords and keys of the project.
On our PC they are in .streamlit/secrets.toml. Online they are in the settings of Streamlit Cloud."""
import tomllib
from pathlib import Path

FILE = Path(__file__).resolve().parent / ".streamlit" / "secrets.toml"

if FILE.exists():
    SECRETS = tomllib.loads(FILE.read_text("utf-8"))
else:
    import streamlit as st
    SECRETS = st.secrets.to_dict()
