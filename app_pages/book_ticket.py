from datetime import date
import streamlit as st

from database import DatabaseError


db = st.session_state["db"]

st.caption("Enter passenger details, select train and travel class, and confirm your PNR.")

try:
    trains = db.get_all_trains()
except DatabaseError as exc:
    st.error(str(exc))
    st.stop()

if not trains:
    st.warning("No trains are currently available. Please contact an administrator.")
    st.stop()

train_by_label = {
    f"{t['train_number']} - {t['train_name']} ({t['source']} -> {t['destination']})": t
    for t in trains
}
labels = list(train_by_label.keys())

default_index = 0
prefill_id = st.session_state.get("prefill_train_id")
if prefill_id is not None:
    for idx, label in enumerate(labels):
        if train_by_label[label]["train_id"] == prefill_id:
            default_index = idx
            break

left_col, right_col = st.columns([3, 2])

with left_col:
    with st.container(border=True):
        st.subheader("Passenger and journey details")
        selected_label = st.selectbox("Select train", labels, index=default_index)
        selected_train = train_by_label[selected_label]

        travel_class = st.segmented_control(
            "Travel class",
            ["Sleeper", "AC"],
            default="Sleeper",
            selection_mode="single",
        ) or "Sleeper"

        with st.form("booking_form", border=False):
            passenger_name = st.text_input("Passenger name", placeholder="Full name")
            col_a, col_b = st.columns(2)
            with col_a:
                age = st.number_input("Age", min_value=1, max_value=120, value=25, step=1)
            with col_b:
                gender = st.selectbox("Gender", ["Male", "Female", "Other"])
            phone = st.text_input("Phone number (10 digits)", max_chars=10, placeholder="e.g. 9876543210")
            journey_date = st.date_input(
                "Journey date",
                value=st.session_state.get("prefill_date", date.today()),
                min_value=date.today(),
            )
            submit_booking = st.form_submit_button(
                "Confirm booking",
                icon=":material/check_circle:",
                type="primary",
            )

with right_col:
    with st.container(border=True):
        st.subheader("Selected train and fare summary")
        calculated_fare = db.calculate_fare(selected_train["fare"], travel_class)
        st.markdown(f"**Train:** {selected_train['train_number']} - {selected_train['train_name']}")
        st.markdown(f"**Route:** {selected_train['source']} -> {selected_train['destination']}")
        st.markdown(f"**Timings:** {selected_train['departure_time']} to {selected_train['arrival_time']}")
        st.metric("Available seats", selected_train["available_seats"], border=True)
        st.metric(f"Total fare ({travel_class})", f"Rs. {calculated_fare:,.2f}", border=True)
        st.caption("AC class fare is calculated at 1.6x of the base Sleeper fare.")

if submit_booking:
    clean_name = passenger_name.strip()
    clean_phone = phone.strip()

    if not clean_name:
        st.warning("Please enter the passenger's full name.")
    elif not (clean_phone.isdigit() and len(clean_phone) == 10):
        st.warning("Phone number must be exactly 10 digits.")
    else:
        try:
            receipt = db.book_ticket(
                name=clean_name,
                age=int(age),
                gender=gender,
                phone=clean_phone,
                train_id=selected_train["train_id"],
                journey_date=journey_date.strftime("%Y-%m-%d"),
                travel_class=travel_class,
            )
            st.session_state["prefill_train_id"] = None
            st.session_state["last_booking_receipt"] = receipt
            st.rerun()
        except DatabaseError as exc:
            st.error(str(exc))

if st.session_state.get("last_booking_receipt"):
    receipt = st.session_state["last_booking_receipt"]
    st.success(
        f"Ticket confirmed! PNR: **{receipt['pnr']}** | "
        f"Passenger: **{receipt['passenger_name']}** | "
        f"Train: **{receipt['train_number']} - {receipt['train_name']}** | "
        f"Date: **{receipt['journey_date']}** | "
        f"Class: **{receipt['travel_class']}** | "
        f"Fare: **Rs. {receipt['fare']:,.2f}**"
    )
    if st.button("Dismiss confirmation", width="content"):
        st.session_state["last_booking_receipt"] = None
        st.rerun()
