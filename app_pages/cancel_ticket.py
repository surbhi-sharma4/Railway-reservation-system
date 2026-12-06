import streamlit as st

from database import DatabaseError


db = st.session_state["db"]

st.caption("Look up a reservation by PNR number and cancel confirmed tickets.")

with st.form("pnr_lookup_form", border=True):
    pnr_input = st.text_input(
        "Enter PNR number",
        value=st.session_state.get("cancel_lookup_pnr", ""),
        placeholder="e.g. PNR1234567",
    )
    find_clicked = st.form_submit_button("Find ticket", icon=":material/search:", type="primary")

if find_clicked:
    st.session_state["cancel_lookup_pnr"] = pnr_input.strip().upper()

lookup_pnr = st.session_state.get("cancel_lookup_pnr", "")
if lookup_pnr:
    try:
        booking = db.get_booking_by_pnr(lookup_pnr)
    except DatabaseError as exc:
        st.error(str(exc))
        booking = None

    if not booking:
        st.warning(f"No booking found for PNR '{lookup_pnr}'.")
    else:
        with st.container(border=True):
            st.subheader(f"Ticket details: {booking['pnr']}")
            status_badge = ":green[Confirmed]" if booking["status"] == "Confirmed" else ":red[Cancelled]"
            st.markdown(f"**Booking status:** {status_badge}")

            col1, col2 = st.columns(2)
            with col1:
                st.markdown(f"**Passenger:** {booking['passenger_name']}")
                st.markdown(f"**Age / gender:** {booking['age']} yrs / {booking['gender']}")
                st.markdown(f"**Phone:** {booking['phone']}")
                st.markdown(f"**Journey date:** {booking['journey_date']}")
            with col2:
                st.markdown(f"**Train:** {booking['train_number']} - {booking['train_name']}")
                st.markdown(f"**Route:** {booking['source']} -> {booking['destination']}")
                st.markdown(f"**Timings:** {booking['departure_time']} to {booking['arrival_time']}")
                st.markdown(f"**Class and fare:** {booking['travel_class']} | Rs. {booking['fare']:,.2f}")

            if booking["status"] == "Confirmed":
                if st.button(
                    "Cancel this ticket",
                    icon=":material/cancel:",
                    type="primary",
                    width="content",
                ):
                    try:
                        result = db.cancel_ticket(booking["pnr"])
                        st.success(
                            f"Ticket {result['pnr']} for {result['passenger_name']} has been cancelled. "
                            f"1 seat restored to {result['train_number']} - {result['train_name']}."
                        )
                        st.rerun()
                    except DatabaseError as exc:
                        st.error(str(exc))
            else:
                st.info("This ticket is already cancelled and cannot be cancelled again.")
