"""Access code for the online dashboard, so only people we choose can use it."""
import hmac
import time

import streamlit as st

from dashboard.feedback import play_sound, show_result
from project_secrets import SECRETS


def is_our_pc():
    """Only the secrets file on our own PC says required = false. Anything else counts as online."""
    return SECRETS.get("access", {}).get("required") is False


def has_access():
    """Show the code form until the right code is typed. Returns True when the visitor may continue."""
    if is_our_pc():
        return True
    if st.session_state.get("access_ok"):
        if st.session_state.pop("access_just_given", False):
            play_sound(True)
        return True

    st.title("Event Ticketing")
    st.write("This dashboard is private. Please type the access code you received from the project group.")
    with st.form("access", border=False):
        typed = st.text_input("Access code", type="password", max_chars=50)
        opened = st.form_submit_button("Open dashboard", type="primary")
    if opened:
        code = SECRETS.get("access", {}).get("code", "")
        # compare_digest takes the same time for every wrong code, so the time gives no hints
        if code and hmac.compare_digest(typed.strip().upper().encode(), code.encode()):
            st.session_state.update(access_ok=True, access_just_given=True)
            st.rerun()
        time.sleep(1)                            # makes guessing many codes slow
        show_result(False, "This code is not correct.")
    return False
