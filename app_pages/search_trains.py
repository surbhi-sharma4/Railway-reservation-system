from datetime import date
import pandas as pd
import streamlit as st

from database import DatabaseError


db = st.session_state["db"]

st.caption("Find available trains by source station, destination station, and journey date.")

try:
    stations = db.get_station_names()
except DatabaseError as exc:
    st.error(str(exc))
    st.stop()

station_options = ["All stations", *stations]

with st.form("train_search_form", border=True):
    col1, col2, col3 = st.columns(3)
    with col1:
        source_choice = st.selectbox("Source station", station_options, index=0)
    with col2:
        dest_choice = st.selectbox("Destination station", station_options, index=0)
    with col3:
        journey_date = st.date_input("Journey date", value=date.today(), min_value=date.today())

    with st.container(horizontal=True):
        search_clicked = st.form_submit_button("Search trains", icon=":material/search:", type="primary")
        show_all_clicked = st.form_submit_button("Show all trains", icon=":material/restart_alt:")

if show_all_clicked:
    source_filter = ""
    dest_filter = ""
    date_filter = ""
elif search_clicked:
    source_filter = "" if source_choice == "All stations" else source_choice
    dest_filter = "" if dest_choice == "All stations" else dest_choice
    date_filter = journey_date.strftime("%Y-%m-%d")
else:
    source_filter = "" if source_choice == "All stations" else source_choice
    dest_filter = "" if dest_choice == "All stations" else dest_choice
    date_filter = ""

try:
    trains = db.search_trains(source_filter, dest_filter, date_filter)
except DatabaseError as exc:
    st.warning(str(exc))
    trains = []

with st.container(border=True):
    st.subheader("Available trains")
    if not trains:
        st.info("No trains matched your search criteria.")
    else:
        df = pd.DataFrame(trains)
        display_df = pd.DataFrame(
            {
                "Train no.": df["train_number"],
                "Train name": df["train_name"],
                "Source": df["source"],
                "Destination": df["destination"],
                "Departure": df["departure_time"],
                "Arrival": df["arrival_time"],
                "Available seats": df["available_seats"],
                "Base fare (Sleeper Rs.)": df["fare"].map(lambda x: f"{x:,.2f}"),
            }
        )
        st.dataframe(display_df, hide_index=True)

        st.divider()
        train_labels = {
            f"{t['train_number']} - {t['train_name']} ({t['source']} -> {t['destination']})": t["train_id"]
            for t in trains
        }
        selected_label = st.selectbox("Select a train to book", list(train_labels.keys()))
        if st.button("Book selected train", icon=":material/confirmation_number:", type="primary", width="content"):
            st.session_state["prefill_train_id"] = train_labels[selected_label]
            st.session_state["prefill_date"] = journey_date
            st.switch_page("app_pages/book_ticket.py")
