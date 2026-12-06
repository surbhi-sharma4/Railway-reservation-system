# Railway Reservation System

A lightweight **Railway Reservation System** available as both a **Tkinter desktop application** (`main.py`) and a **Streamlit web application** (`streamlit_app.py`), sharing a unified **SQLite3** backend (`database.py`).

---

## Features

- **Dashboard:** Displays total trains, total bookings, available seats, cancelled tickets, and recent reservations.
- **Train Search:** Search trains by source station, destination station, and journey date, with one-click navigation to book a selected train.
- **Ticket Booking:** Validates passenger details, journey date (prevents past dates), duplicate bookings, and seat availability; supports **Sleeper** and **AC** classes; generates a unique **PNR** inside an atomic SQLite transaction.
- **Passenger Management:** Search passengers by name or PNR and inspect their complete booking history.
- **Ticket Cancellation:** Look up any ticket by PNR, review passenger and train details, cancel confirmed tickets atomically, restore seat availability, and prevent double cancellation.
- **Booking History:** View and filter all confirmed and cancelled bookings by PNR, passenger name, train, or status.
- **Admin Panel:** Authenticated admin console to add, update, and delete trains, and inspect all booking and passenger records.

---

## Project Structure

```text
RAILWAY RESERVATION SYSTEM/
├── main.py                  # Tkinter desktop UI
├── streamlit_app.py         # Streamlit web entrypoint (for live deployment)
├── app_pages/               # Streamlit multi-page modules
├── .streamlit/config.toml   # Streamlit theme configuration
├── database.py              # SQLite3 schema, seed data, transactions, and queries
├── requirements.txt         # Dependencies for web deployment
├── railway.db               # SQLite database (auto-created on first run)
└── README.md                # Documentation and deployment instructions
```

---

## Running Locally

### 1. Desktop Application (Tkinter — zero external dependencies)
```bash
python main.py
```

### 2. Web Application (Streamlit)
```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

On first launch, `railway.db` is created automatically and populated with **10 sample Indian Railways trains**.

---

## Deploying Live on Streamlit Community Cloud

1. Push this repository to GitHub (already linked to `surbhi-sharma4/Railway-reservation-system`).
2. Visit [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
3. Click **Create app** → **Deploy a public app from GitHub**.
4. Select:
   - **Repository:** `surbhi-sharma4/Railway-reservation-system`
   - **Branch:** `main`
   - **Main file path:** `streamlit_app.py`
5. Click **Deploy!** to receive your live HTTPS web URL.

*(Note: Streamlit Community Cloud uses ephemeral container storage, so data changes made on the free hosted instance reset whenever the app container restarts or redeploys.)*

---

## Admin Login Credentials

- **Username:** `admin`
- **Password:** `admin123`

---

## Database Schema

- **`Trains`**: `train_id` (PK), `train_number` (UNIQUE), `train_name`, `source`, `destination`, `departure_time`, `arrival_time`, `available_seats`, `fare`
- **`Passengers`**: `passenger_id` (PK), `name`, `age`, `gender`, `phone`
- **`Bookings`**: `booking_id` (PK), `pnr` (UNIQUE), `passenger_id` (FK -> `Passengers`), `train_id` (FK -> `Trains`), `journey_date`, `travel_class`, `fare`, `status`
