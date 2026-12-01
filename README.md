# Railway Reservation System

A lightweight desktop application built with **Python**, **Tkinter (`ttk`)**, and **SQLite3** for managing train searches, ticket bookings, passenger records, PNR-based cancellations, booking history, and admin train operations.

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
├── main.py          # Tkinter desktop UI and application controller
├── database.py      # SQLite3 schema, seed data, transactions, and queries
├── railway.db       # SQLite database (auto-created on first run)
└── README.md        # Project documentation and usage guide
```

---

## Requirements

- **Python 3.10+** (tested on Python 3.14.0)
- **Built-in standard libraries only** (`tkinter`, `sqlite3`, `datetime`, `random`, `os`) — no external packages or `pip install` required.

---

## Installation & Execution

1. Open a terminal in the project folder:
   ```bash
   cd "c:\Users\surbh\OneDrive\Documents\RAILWAY RESERVATION SYSTEM"
   ```
2. Run the application:
   ```bash
   python main.py
   ```
3. On first launch, `railway.db` is created automatically and populated with **10 sample Indian Railways trains**.

---

## Admin Login Credentials

- **Username:** `admin`
- **Password:** `admin123`

---

## Database Schema

- **`Trains`**: `train_id` (PK), `train_number` (UNIQUE), `train_name`, `source`, `destination`, `departure_time`, `arrival_time`, `available_seats`, `fare`
- **`Passengers`**: `passenger_id` (PK), `name`, `age`, `gender`, `phone`
- **`Bookings`**: `booking_id` (PK), `pnr` (UNIQUE), `passenger_id` (FK -> `Passengers`), `train_id` (FK -> `Trains`), `journey_date`, `travel_class`, `fare`, `status`
