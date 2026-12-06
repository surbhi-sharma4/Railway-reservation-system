import pandas as pd
import streamlit as st

from database import DatabaseError


db = st.session_state["db"]

st.caption("Complete log of confirmed and cancelled railway reservations.")

with st.container(border=True):
    col1, col2 = st.columns([2, 1])
    with col1:
        search_text = st.text_input(
            "Search by PNR, passenger name, or train",
            placeholder="Type PNR, passenger, or train...",
        )
    with col2:
        status_filter = st.segmented_control(
            "Booking status",
            ["All", "Confirmed", "Cancelled"],
            default="All",
            selection_mode="single",
        ) or "All"

try:
    rows = db.get_all_bookings(search_text, status_filter)
except DatabaseError as exc:
    st.error(str(exc))
    st.stop()

with st.container(border=True):
    if not rows:
        st.info("No booking records match the selected filters.")
    else:
        df = pd.DataFrame(rows)
        display_df = pd.DataFrame(
            {
                "PNR number": df["pnr"],
                "Passenger name": df["passenger_name"],
                "Train details": df["train_number"]
                + " - "
                + df["train_name"]
                + " ("
                + df["source"]
                + " -> "
                + df["destination"]
                + ")",
                "Journey date": df["journey_date"],
                "Class": df["travel_class"],
                "Status": df["status"],
                "Ticket fare (Rs.)": df["fare"].map(lambda x: f"{x:,.2f}"),
            }
        )
        st.dataframe(display_df, hide_index=True)
