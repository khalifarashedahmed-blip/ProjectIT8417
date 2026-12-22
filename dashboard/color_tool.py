"""Colour tool in the side menu: try colours live, then save the ones we like.
The saved colours are in dashboard/design/colors.json and every page uses them."""
import colorsys
import json
from pathlib import Path
from urllib.parse import urlsplit

import streamlit as st

from dashboard.feedback import play_sound

DESIGN = Path(__file__).resolve().parent / "design"
COLORS_FILE = DESIGN / "colors.json"
background = st.components.v2.component("topo_background", js=(DESIGN / "background.js").read_text("utf-8"))

MODES = ["One", "Two", "Gradient"]
DIRECTIONS = ["Top to bottom", "Left to right", "Diagonal", "Circle", "Flowing"]   # same order as background.js
LINES = ["Light", "Dark", "Off"]                                                   # same order as background.js
APPLY_TO = ["Everything", "Background"]
MAX_COLORS = 5

PRESETS = {
    "Purple and coral": {"colors": ["#0d001b", "#2c1a4a", "#6b3c75", "#d8668a", "#ff8a7d"],
                         "direction": "Top to bottom", "lines": "Light"},
    "Orange sunset": {"colors": ["#ffd957", "#ffa300", "#ff5c00", "#a3000d", "#4d0000"],
                      "direction": "Diagonal", "lines": "Dark"},
    "Green night": {"colors": ["#0f7a27", "#07330f", "#020703"],
                    "direction": "Left to right", "lines": "Light"},
}


def load_colors():
    return json.loads(COLORS_FILE.read_text("utf-8"))


def fill_tool(design):
    """Put a design into the tool's buttons and colour pickers."""
    st.session_state.update({f"color_{key}": design[key]
                             for key in ("mode", "direction", "flip", "brightness", "lines", "apply_to")})
    st.session_state.color_count = max(3, len(design["colors"]))
    for i in range(MAX_COLORS):
        st.session_state[f"color_{i}"] = design["colors"][min(i, len(design["colors"]) - 1)]


def use_preset():
    preset = PRESETS.get(st.session_state.color_preset)
    if preset:
        fill_tool(load_colors() | {"mode": "Gradient", "flip": False, "brightness": 100} | preset)


def undo_changes():
    fill_tool(load_colors())
    st.session_state.color_preset = "My own colours"


def is_local():
    """The tool is only for us on our own PC. Visitors of the online version can't change the design."""
    return urlsplit(st.context.url or "").hostname in ("localhost", "127.0.0.1")


def rgb(color):
    """'#ff0000' becomes [1.0, 0.0, 0.0]"""
    return [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]


def shade(color, lightness, saturation=1.0):
    """The same colour, but lighter or darker."""
    hue, _, sat = colorsys.rgb_to_hls(*rgb(color))
    return "#" + "".join(f"{round(c * 255):02x}" for c in colorsys.hls_to_rgb(hue, lightness, sat * saturation))


def apply_colors(design):
    """Send the colours to the background, and to the buttons and cards if wanted."""
    source = design if design["apply_to"] == "Everything" else PRESETS["Purple and coral"]
    strongest = max(source["colors"], key=lambda c: max(rgb(c)) - min(rgb(c)))   # for buttons and numbers
    darkest = min(source["colors"], key=lambda c: sum(rgb(c)))                   # for the panel and cards
    st.html(f"<style>html {{ --night: {shade(darkest, 0.05, 0.9)}; --card: {shade(darkest, 0.27, 0.5)}; "
            f"--accent: {shade(strongest, 0.74)}; }}</style>")
    with st.container(key="design_background"):
        background(key="background", data={
            "colors": [rgb(c) for c in design["colors"]],
            "direction": DIRECTIONS.index(design["direction"]), "flip": design["flip"],
            "brightness": design["brightness"] / 100, "lines": LINES.index(design["lines"])})


@st.fragment  # changing a colour reruns only this tool, so the page does not reload its data
def color_tool():
    if not is_local():
        apply_colors(load_colors())
        return
    if "color_mode" not in st.session_state:
        fill_tool(load_colors())

    with st.expander("Colour tool", icon=":material/palette:"):
        st.selectbox("Start from", ["My own colours", *PRESETS], key="color_preset", on_change=use_preset)
        mode = st.segmented_control("Colours", MODES, key="color_mode", required=True)
        count = MODES.index(mode) + 1
        if mode == "Gradient":
            count = st.slider("Number of colours", 3, MAX_COLORS, key="color_count")
        colors = [column.color_picker(f"Colour {i + 1}", key=f"color_{i}", label_visibility="collapsed")
                  for i, column in enumerate(st.columns(MAX_COLORS)[:count])]

        st.selectbox("Direction", DIRECTIONS, key="color_direction", disabled=mode == "One")
        st.toggle("Flip the order", key="color_flip", disabled=mode == "One")
        st.slider("Brightness", 30, 100, key="color_brightness", format="%d%%")
        st.segmented_control("Contour lines", LINES, key="color_lines", required=True)
        st.segmented_control("Use it on", APPLY_TO, key="color_apply_to", required=True)

        design = {"mode": mode, "colors": colors} | {
            key: st.session_state[f"color_{key}"] for key in ("direction", "flip", "brightness", "lines", "apply_to")}
        save, undo = st.columns(2)
        if save.button("Save", type="primary", width="stretch"):
            try:
                COLORS_FILE.write_text(json.dumps(design, indent=2) + "\n", "utf-8")
                saved = True
            except OSError:
                saved = False
            st.toast(":green[Saved. Every page now uses these colours.]" if saved else ":red[The colours could not be saved.]")
            play_sound(saved)
        undo.button("Undo", width="stretch", on_click=undo_changes)
    apply_colors(design)
