import pandas as pd
import streamlit as st

from database import DatabaseError


db = st.session_state["db"]

st.caption("Search passengers by name or PNR and view their complete booking history.")

search_query = st.text_input(
    "Search passengers by name or PNR",
    placeholder="Enter passenger name or PNR...",
)

try:
    passengers = db.search_passengers(search_query)
except DatabaseError as exc:
    st.error(str(exc))
    st.stop()

with st.container(border=True):
    st.subheader("Registered passengers")
    if not passengers:
        st.info("No matching passenger records found.")
    else:
        df = pd.DataFrame(passengers)
        display_df = pd.DataFrame(
            {
                "Passenger ID": df["passenger_id"],
                "Name": df["name"],
                "Age": df["age"],
                "Gender": df["gender"],
                "Phone": df["phone"],
                "Total bookings": df["total_bookings"],
            }
        )
        st.dataframe(display_df, hide_index=True)

        pax_options = {
            f"#{p['passenger_id']} - {p['name']} ({p['phone']})": p
            for p in passengers
        }
        selected_pax_label = st.selectbox("Select passenger to view booking history", list(pax_options.keys()))
        selected_pax = pax_options[selected_pax_label]

        try:
            history = db.get_passenger_bookings(selected_pax["passenger_id"])
        except DatabaseError as exc:
            st.error(str(exc))
            history = []

        st.divider()
        st.subheader(f"Booking history for {selected_pax['name']}")
        if not history:
            st.info("This passenger has no bookings yet.")
        else:
            hist_df = pd.DataFrame(history)
            st.dataframe(
                pd.DataFrame(
                    {
                        "PNR number": hist_df["pnr"],
                        "Train": hist_df["train_number"] + " - " + hist_df["train_name"],
                        "Route": hist_df["source"] + " -> " + hist_df["destination"],
                        "Journey date": hist_df["journey_date"],
                        "Class": hist_df["travel_class"],
                        "Fare (Rs.)": hist_df["fare"].map(lambda x: f"{x:,.2f}"),
                        "Status": hist_df["status"],
                    }
                ),
                hide_index=True,
            )
