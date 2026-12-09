import os
import json
import hashlib
import logging
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import streamlit as st
import streamlit.components.v1 as components
import gspread
from google.auth.exceptions import GoogleAuthError
from requests.exceptions import RequestException

from dinner_store import FRIENDS, DinnerStore
from pin_auth import PinAuth, save_authenticated_response

logger = logging.getLogger(__name__)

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


try:
    sheet_id = st.secrets["pin_sheet"]["spreadsheet_id"]
    sheet_name = st.secrets["pin_sheet"]["worksheet"]
    credentials = json.dumps(dict(st.secrets["gcp_service_account"]), sort_keys=True)
    invitation_codes = tuple(st.secrets["invitations"][name] for name in FRIENDS)
except (FileNotFoundError, KeyError):
    st.error("PIN protection is not configured. The app owner must set up the private Google Sheet and Streamlit secrets.")
    st.stop()


@st.cache_resource
def shared_services(zone_name, spreadsheet_id, worksheet_name, credentials_json, invitations_and_version):
    invitations, _ = invitations_and_version
    client = gspread.service_account_from_dict(
        json.loads(credentials_json), scopes=["https://www.googleapis.com/auth/spreadsheets"]
    )
    worksheet = client.open_by_key(spreadsheet_id).worksheet(worksheet_name)
    auth = PinAuth(worksheet, dict(zip(FRIENDS, invitations)))
    return DinnerStore(ZoneInfo(zone_name)), auth


try:
    auth_version = hashlib.sha256((Path(__file__).parent / "pin_auth.py").read_bytes()).hexdigest()
    store, auth = shared_services(time_zone_name, sheet_id, sheet_name, credentials, (invitation_codes, auth_version))
    registered = auth.registered()
except (ValueError, KeyError, gspread.exceptions.GSpreadException, GoogleAuthError, RequestException) as exc:
    logger.error("PIN storage configuration or connection failed: %s", type(exc).__name__)
    st.error("Unable to access PIN storage. Please contact the app owner.")
    st.stop()

component = components.declare_component("dinner_circle", path=str(Path(__file__).parent / "public"))
day, responses = store.snapshot()
board = {
    "day": day.isoformat(),
    "timeZone": time_zone_name,
    "registered": registered,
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
            try:
                save_authenticated_response(store, auth, event.get("body"))
            except ValueError as exc:
                error = str(exc)
            except (gspread.exceptions.GSpreadException, GoogleAuthError, RequestException) as exc:
                logger.error("PIN storage request failed: %s", type(exc).__name__)
                error = "Unable to access PIN storage. Please try again."
        elif method != "GET":
            error = "Invalid request."
        st.session_state["last_event_id"] = event_id
        st.session_state["last_event_error"] = error
        st.rerun()
