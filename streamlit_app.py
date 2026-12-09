import os
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import streamlit as st
import streamlit.components.v1 as components

from dinner_store import DinnerStore

st.set_page_config(page_title="Dinner Circle", page_icon="🍽️", layout="wide")
st.markdown(
    """
    <style>
    .stApp { background: #f7f7f0; }
    .block-container { max-width: none; padding: 0; }
    header[data-testid="stHeader"] { display: none; }
    iframe { display: block; }
    </style>
    """,
    unsafe_allow_html=True,
)

try:
    time_zone_name = st.secrets.get("DINNER_TIME_ZONE", os.environ.get("DINNER_TIME_ZONE", "UTC"))
except FileNotFoundError:
    time_zone_name = os.environ.get("DINNER_TIME_ZONE", "UTC")
try:
    ZoneInfo(time_zone_name)
except (ZoneInfoNotFoundError, ValueError):
    st.error(f"Invalid DINNER_TIME_ZONE: {time_zone_name}. Set it to a valid IANA time zone.")
    st.stop()


@st.cache_resource
def shared_store(zone_name):
    return DinnerStore(ZoneInfo(zone_name))


store = shared_store(time_zone_name)
component = components.declare_component("dinner_circle", path=str(Path(__file__).parent / "public"))
day, responses = store.snapshot()
board = {
    "day": day.isoformat(),
    "timeZone": time_zone_name,
    "responses": [
        {"name": name, "decision": "in" if decision == "Joining" else "out"}
        for name, decision in responses
    ],
}
event = component(
    board=board,
    ack_id=st.session_state.get("last_event_id"),
    error=st.session_state.get("last_event_error"),
    key="dinner_board",
    default=None,
)

if isinstance(event, dict) and event.get("id") != st.session_state.get("last_event_id"):
    event_id = event.get("id")
    if isinstance(event_id, str) and event_id:
        error = None
        method = event.get("method")
        if method == "POST":
            body = event.get("body")
            if not isinstance(body, dict) or body.get("decision") not in ("in", "out"):
                error = "Choose a friend and a dinner response."
            else:
                try:
                    store.save(body.get("name"), "Joining" if body["decision"] == "in" else "Sitting out")
                except ValueError as exc:
                    error = str(exc)
        elif method == "DELETE":
            store.clear()
        elif method != "GET":
            error = "Invalid request."
        st.session_state["last_event_id"] = event_id
        st.session_state["last_event_error"] = error
        st.rerun()
