from datetime import datetime
import pandas as pd
import streamlit as st

from database import DatabaseError


db = st.session_state["db"]


def _valid_hhmm(time_text: str) -> bool:
    try:
        datetime.strptime(time_text.strip(), "%H:%M")
        return True
    except ValueError:
        return False


if not st.session_state.get("admin_logged_in", False):
    st.caption("Sign in to add, update, or delete trains and inspect all system records.")
    with st.container(border=True):
        st.subheader("Admin login")
        with st.form("admin_login_form", border=False):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            login_clicked = st.form_submit_button("Login to admin panel", icon=":material/login:", type="primary")
        st.caption("Default demo credentials: `admin` / `admin123`")

    if login_clicked:
        if db.verify_admin(username, password):
            st.session_state["admin_logged_in"] = True
            st.rerun()
        else:
            st.error("Invalid admin username or password.")
    st.stop()

with st.container(horizontal=True, horizontal_alignment="distribute"):
    st.caption("Manage train schedules, fares, and review all passenger and booking records.")
    if st.button("Logout", icon=":material/logout:", width="content"):
        st.session_state["admin_logged_in"] = False
        st.rerun()

manage_tab, bookings_tab, passengers_tab = st.tabs(
    ["Manage trains", "All bookings", "Passenger records"],
    on_change="rerun",
)

if manage_tab.open:
    with manage_tab:
        try:
            trains = db.get_all_trains()
        except DatabaseError as exc:
            st.error(str(exc))
            trains = []

        with st.container(border=True):
            st.subheader("All trains")
            if trains:
                t_df = pd.DataFrame(trains)
                st.dataframe(
                    pd.DataFrame(
                        {
                            "ID": t_df["train_id"],
                            "Train no.": t_df["train_number"],
                            "Train name": t_df["train_name"],
                            "Source": t_df["source"],
                            "Destination": t_df["destination"],
                            "Departure": t_df["departure_time"],
                            "Arrival": t_df["arrival_time"],
                            "Seats": t_df["available_seats"],
                            "Base fare (Rs.)": t_df["fare"].map(lambda x: f"{x:,.2f}"),
                        }
                    ),
                    hide_index=True,
                )
            else:
                st.info("No trains found.")

        col_add, col_edit = st.columns(2)
        with col_add:
            with st.container(border=True):
                st.subheader("Add new train")
                with st.form("admin_add_train_form", border=False):
                    new_num = st.text_input("Train number")
                    new_name = st.text_input("Train name")
                    c1, c2 = st.columns(2)
                    with c1:
                        new_src = st.text_input("Source station")
                        new_dep = st.text_input("Departure (HH:MM)", placeholder="06:30")
                        new_seats = st.number_input("Available seats", min_value=0, value=60, step=1)
                    with c2:
                        new_dst = st.text_input("Destination station")
                        new_arr = st.text_input("Arrival (HH:MM)", placeholder="14:45")
                        new_fare = st.number_input("Base fare (Rs.)", min_value=1.0, value=800.0, step=50.0)
                    add_clicked = st.form_submit_button("Add train", icon=":material/add:", type="primary")

                if add_clicked:
                    if not all([new_num.strip(), new_name.strip(), new_src.strip(), new_dst.strip()]):
                        st.warning("Please fill in all train details.")
                    elif new_src.strip().lower() == new_dst.strip().lower():
                        st.warning("Source and destination stations must differ.")
                    elif not (_valid_hhmm(new_dep) and _valid_hhmm(new_arr)):
                        st.warning("Departure and arrival times must be in HH:MM 24-hour format.")
                    else:
                        try:
                            db.add_train(
                                new_num, new_name, new_src, new_dst, new_dep, new_arr, int(new_seats), float(new_fare)
                            )
                            st.success("New train added successfully.")
                            st.rerun()
                        except DatabaseError as exc:
                            st.error(str(exc))

        with col_edit:
            with st.container(border=True):
                st.subheader("Update or delete train")
                if not trains:
                    st.info("Add a train first to update or delete it.")
                else:
                    train_lookup = {
                        f"{t['train_number']} - {t['train_name']}": t
                        for t in trains
                    }
                    edit_choice = st.selectbox("Select train", list(train_lookup.keys()))
                    chosen = train_lookup[edit_choice]

                    with st.form("admin_edit_train_form", border=False):
                        upd_num = st.text_input("Train number", value=chosen["train_number"])
                        upd_name = st.text_input("Train name", value=chosen["train_name"])
                        e1, e2 = st.columns(2)
                        with e1:
                            upd_src = st.text_input("Source station", value=chosen["source"])
                            upd_dep = st.text_input("Departure (HH:MM)", value=chosen["departure_time"])
                            upd_seats = st.number_input(
                                "Available seats", min_value=0, value=int(chosen["available_seats"]), step=1
                            )
                        with e2:
                            upd_dst = st.text_input("Destination station", value=chosen["destination"])
                            upd_arr = st.text_input("Arrival (HH:MM)", value=chosen["arrival_time"])
                            upd_fare = st.number_input(
                                "Base fare (Rs.)", min_value=1.0, value=float(chosen["fare"]), step=50.0
                            )
                        with st.container(horizontal=True):
                            upd_clicked = st.form_submit_button("Update train", icon=":material/save:", type="primary")
                            del_clicked = st.form_submit_button("Delete train", icon=":material/delete:")

                    if upd_clicked:
                        if not all([upd_num.strip(), upd_name.strip(), upd_src.strip(), upd_dst.strip()]):
                            st.warning("Please fill in all train details.")
                        elif upd_src.strip().lower() == upd_dst.strip().lower():
                            st.warning("Source and destination stations must differ.")
                        elif not (_valid_hhmm(upd_dep) and _valid_hhmm(upd_arr)):
                            st.warning("Departure and arrival times must be in HH:MM 24-hour format.")
                        else:
                            try:
                                db.update_train(
                                    chosen["train_id"],
                                    upd_num,
                                    upd_name,
                                    upd_src,
                                    upd_dst,
                                    upd_dep,
                                    upd_arr,
                                    int(upd_seats),
                                    float(upd_fare),
                                )
                                st.success("Train updated successfully.")
                                st.rerun()
                            except DatabaseError as exc:
                                st.error(str(exc))

                    if del_clicked:
                        try:
                            db.delete_train(chosen["train_id"])
                            st.success("Train deleted successfully.")
                            st.rerun()
                        except DatabaseError as exc:
                            st.error(str(exc))

if bookings_tab.open:
    with bookings_tab:
        try:
            all_bookings = db.get_all_bookings()
        except DatabaseError as exc:
            st.error(str(exc))
            all_bookings = []

        with st.container(border=True):
            st.subheader("All bookings")
            if not all_bookings:
                st.info("No bookings recorded yet.")
            else:
                b_df = pd.DataFrame(all_bookings)
                st.dataframe(
                    pd.DataFrame(
                        {
                            "PNR": b_df["pnr"],
                            "Passenger": b_df["passenger_name"],
                            "Phone": b_df["phone"],
                            "Train": b_df["train_number"] + " - " + b_df["train_name"],
                            "Journey date": b_df["journey_date"],
                            "Class": b_df["travel_class"],
                            "Fare (Rs.)": b_df["fare"].map(lambda x: f"{x:,.2f}"),
                            "Status": b_df["status"],
                        }
                    ),
                    hide_index=True,
                )

if passengers_tab.open:
    with passengers_tab:
        try:
            all_pax = db.search_passengers("")
        except DatabaseError as exc:
            st.error(str(exc))
            all_pax = []

        with st.container(border=True):
            st.subheader("Passenger records")
            if not all_pax:
                st.info("No passenger records found.")
            else:
                p_df = pd.DataFrame(all_pax)
                st.dataframe(
                    pd.DataFrame(
                        {
                            "Passenger ID": p_df["passenger_id"],
                            "Full name": p_df["name"],
                            "Age": p_df["age"],
                            "Gender": p_df["gender"],
                            "Phone": p_df["phone"],
                            "Total bookings": p_df["total_bookings"],
                        }
                    ),
                    hide_index=True,
                )
