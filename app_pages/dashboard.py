from datetime import date
import pandas as pd
import streamlit as st

from database import DatabaseError


db = st.session_state["db"]

st.caption("Overview of trains, seat availability, reservations, and recent activity.")

try:
    stats = db.get_dashboard_stats()
    recent = db.get_recent_bookings(limit=12)
except DatabaseError as exc:
    st.error(str(exc))
    st.stop()

with st.container(horizontal=True):
    st.metric("Total trains", stats["total_trains"], border=True)
    st.metric("Total bookings", stats["total_bookings"], border=True)
    st.metric("Available seats", stats["available_seats"], border=True)
    st.metric("Cancelled tickets", stats["cancelled_tickets"], border=True)

with st.container(horizontal=True):
    if st.button("Search trains", icon=":material/search:", width="content"):
        st.switch_page("app_pages/search_trains.py")
    if st.button("Book ticket", icon=":material/confirmation_number:", type="primary", width="content"):
        st.switch_page("app_pages/book_ticket.py")
    if st.button("Refresh", icon=":material/refresh:", width="content"):
        st.rerun()

with st.container(border=True):
    st.subheader("Recent bookings")
    if not recent:
        st.info("No bookings recorded yet. Book a ticket to see recent activity here.")
    else:
        df = pd.DataFrame(recent)
        display_df = pd.DataFrame(
            {
                "PNR number": df["pnr"],
                "Passenger": df["passenger_name"],
                "Train": df["train_number"] + " - " + df["train_name"],
                "Journey date": df["journey_date"],
                "Class": df["travel_class"],
                "Fare (Rs.)": df["fare"].map(lambda x: f"{x:,.2f}"),
                "Status": df["status"],
            }
        )
        st.dataframe(display_df, hide_index=True)
