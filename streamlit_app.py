"""
streamlit_app.py
Web entrypoint for the Railway Reservation System (Streamlit).
Reuses database.py for all SQLite3 operations and supports deployment on
Streamlit Community Cloud.
"""

from datetime import date
import streamlit as st

from database import RailwayDatabase


st.set_page_config(
    page_title="Railway Reservation System",
    page_icon=":material/train:",
    layout="wide",
)


@st.cache_resource
def get_database() -> RailwayDatabase:
    """Initialize and share the SQLite database manager across reruns."""
    return RailwayDatabase()


st.session_state["db"] = get_database()
st.session_state.setdefault("admin_logged_in", False)
st.session_state.setdefault("prefill_train_id", None)
st.session_state.setdefault("prefill_date", date.today())
st.session_state.setdefault("cancel_lookup_pnr", "")
st.session_state.setdefault("last_booking_receipt", None)

page = st.navigation(
    {
        "Reservation portal": [
            st.Page("app_pages/dashboard.py", title="Dashboard", icon=":material/dashboard:"),
            st.Page("app_pages/search_trains.py", title="Search trains", icon=":material/search:"),
            st.Page("app_pages/book_ticket.py", title="Book ticket", icon=":material/confirmation_number:"),
            st.Page("app_pages/passengers.py", title="Passengers", icon=":material/group:"),
            st.Page("app_pages/cancel_ticket.py", title="Cancel ticket", icon=":material/cancel:"),
            st.Page("app_pages/booking_history.py", title="Booking history", icon=":material/history:"),
        ],
        "Administration": [
            st.Page("app_pages/admin_panel.py", title="Admin panel", icon=":material/admin_panel_settings:"),
        ],
    },
    position="sidebar",
)

with st.sidebar:
    st.caption(f"Today: {date.today().strftime('%d %b %Y')}")
    st.caption("Local SQLite storage (`railway.db`)")

st.title(f"{page.icon} {page.title}")
page.run()
