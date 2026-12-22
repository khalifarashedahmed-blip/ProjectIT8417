"""The design shared by every page: styles, colours, animated background and opening title."""
import streamlit as st

from dashboard.color_tool import DESIGN, color_tool

# This loads once, when the app starts. Restart the app after editing a .js file.
animations = st.components.v2.component("animations", js=(DESIGN / "animations.js").read_text("utf-8"))


def apply_theme(page_title):
    st.html(DESIGN / "style.css")
    with st.sidebar:
        color_tool()
    with st.container(key="design_animations"):
        animations(key="animations", data={"page": page_title})
