"""Success and error messages for the whole dashboard: the box, and the spoken sound."""
import base64
import uuid
from pathlib import Path

import streamlit as st

SOUNDS = {name: base64.b64encode((Path(__file__).parent / "sounds" / f"{name}.mp3").read_bytes()).decode()
          for name in ("perfect", "oops")}

sound_player = st.components.v2.component("sound_player", js="""
export default function ({ data }) {
  if (window.lastSound === data.id) return;            // play every message only once
  window.lastSound = data.id;
  window.currentSound?.pause();                        // two sounds never play over each other
  window.currentSound = new Audio("data:audio/mpeg;base64," + data.audio);
  window.currentSound.play().catch(() => {});          // browsers block sound until the first click
}
""")


def play_sound(ok):
    """Say "perfect" after a success and "oops" after an error."""
    sound_id = uuid.uuid4().hex                        # a new ID, so the same sound can play again
    with st.container(key=f"design_sound_{sound_id}"):
        sound_player(data={"id": sound_id, "audio": SOUNDS["perfect" if ok else "oops"]})


def show_box(ok, text):
    """The box only. Use it when several boxes share one sound."""
    if ok:
        st.success(text, icon=":material/check_circle:")
    else:
        st.error(text, icon=":material/error:")


def show_result(ok, text):
    """The box with its sound. Every page uses this to say that something worked or failed."""
    show_box(ok, text)
    play_sound(ok)
