"""
database.py
SQLite database layer for the Railway Reservation System.
Handles schema creation, sample Indian Railways seed data,
transactional ticket booking/cancellation, search queries, and admin CRUD.
"""

from contextlib import contextmanager
from datetime import date, datetime
import os
import random
import sqlite3


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "railway.db")

# AC class fare multiplier relative to base Sleeper fare
AC_FARE_MULTIPLIER = 1.6

# Default Admin credentials (for lightweight desktop project demo)
ADMIN_CREDENTIALS = {
    "admin": "admin123",
}


class DatabaseError(Exception):
    """Custom exception raised for validation or database operation failures."""


class RailwayDatabase:
    """Manages all SQLite3 operations for the Railway Reservation System."""

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self.initialize_database()

    def _connect(self) -> sqlite3.Connection:
        """Create a SQLite connection with foreign key constraints enabled."""
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    @contextmanager
    def _session(self):
        """Provide a SQLite connection context that rolls back on error and closes on exit."""
        conn = self._connect()
        try:
            yield conn
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize_database(self) -> None:
        """Create required tables if absent and insert sample trains on first run."""
        try:
            with self._session() as conn:
                cursor = conn.cursor()

                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS Trains (
                        train_id INTEGER PRIMARY KEY AUTOINCREMENT,
                        train_number TEXT NOT NULL UNIQUE,
                        train_name TEXT NOT NULL,
                        source TEXT NOT NULL,
                        destination TEXT NOT NULL,
                        departure_time TEXT NOT NULL,
                        arrival_time TEXT NOT NULL,
                        available_seats INTEGER NOT NULL CHECK (available_seats >= 0),
                        fare REAL NOT NULL CHECK (fare >= 0)
                    );
                    """
                )

                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS Passengers (
                        passenger_id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        age INTEGER NOT NULL CHECK (age > 0 AND age <= 120),
                        gender TEXT NOT NULL,
                        phone TEXT NOT NULL
                    );
                    """
                )

                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS Bookings (
                        booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
                        pnr TEXT NOT NULL UNIQUE,
                        passenger_id INTEGER NOT NULL,
                        train_id INTEGER NOT NULL,
                        journey_date TEXT NOT NULL,
                        travel_class TEXT NOT NULL CHECK (travel_class IN ('Sleeper', 'AC')),
                        fare REAL NOT NULL CHECK (fare >= 0),
                        status TEXT NOT NULL DEFAULT 'Confirmed' CHECK (status IN ('Confirmed', 'Cancelled')),
                        FOREIGN KEY (passenger_id) REFERENCES Passengers(passenger_id) ON DELETE RESTRICT,
                        FOREIGN KEY (train_id) REFERENCES Trains(train_id) ON DELETE RESTRICT
                    );
                    """
                )

                cursor.execute("SELECT COUNT(*) AS cnt FROM Trains;")
                if cursor.fetchone()["cnt"] == 0:
                    self._seed_sample_trains(cursor)

                conn.commit()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to initialize database: {exc}") from exc

    @staticmethod
    def _seed_sample_trains(cursor: sqlite3.Cursor) -> None:
        """Insert 10 realistic Indian Railways sample trains on first run."""
        sample_trains = [
            ("12951", "Mumbai Rajdhani Express", "New Delhi", "Mumbai Central", "16:55", "08:35", 65, 1450.0),
            ("12301", "Howrah Rajdhani Express", "New Delhi", "Howrah Jn", "16:50", "09:55", 58, 1620.0),
            ("12002", "Bhopal Shatabdi Express", "New Delhi", "Rani Kamalapati", "06:00", "14:25", 72, 1180.0),
            ("12622", "Tamil Nadu Express", "New Delhi", "Chennai Central", "21:05", "06:15", 80, 950.0),
            ("12628", "Karnataka Express", "New Delhi", "KSR Bengaluru", "20:20", "12:00", 74, 1080.0),
            ("22436", "Vande Bharat Express", "New Delhi", "Varanasi Jn", "06:00", "14:00", 60, 1750.0),
            ("12860", "Gitanjali Express", "Mumbai CSMT", "Howrah Jn", "06:00", "12:30", 68, 890.0),
            ("12724", "Telangana Express", "New Delhi", "Hyderabad Decan", "16:00", "17:00", 70, 920.0),
            ("12904", "Golden Temple Mail", "Amritsar Jn", "Mumbai Central", "18:55", "23:35", 64, 840.0),
            ("12267", "Mumbai Duronto Express", "Mumbai Central", "Ahmedabad Jn", "23:25", "05:55", 52, 780.0),
        ]
        cursor.executemany(
            """
            INSERT INTO Trains (
                train_number, train_name, source, destination,
                departure_time, arrival_time, available_seats, fare
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """,
            sample_trains,
        )

    @staticmethod
    def calculate_fare(base_fare: float, travel_class: str) -> float:
        """Compute ticket fare for Sleeper (base) or AC class."""
        if travel_class == "AC":
            return round(float(base_fare) * AC_FARE_MULTIPLIER, 2)
        return round(float(base_fare), 2)

    @staticmethod
    def validate_journey_date(journey_date_str: str) -> str:
        """Validate YYYY-MM-DD format and ensure the journey date is not in the past."""
        cleaned = journey_date_str.strip()
        try:
            parsed = datetime.strptime(cleaned, "%Y-%m-%d").date()
        except ValueError as exc:
            raise DatabaseError("Journey date must be in YYYY-MM-DD format (e.g., 2026-12-15).") from exc

        if parsed < date.today():
            raise DatabaseError("Journey date cannot be in the past.")
        return parsed.strftime("%Y-%m-%d")

    @staticmethod
    def _generate_unique_pnr(cursor: sqlite3.Cursor) -> str:
        """Generate a unique 10-character PNR (PNR + 7 random digits)."""
        for _ in range(50):
            pnr = f"PNR{random.randint(1000000, 9999999)}"
            cursor.execute("SELECT 1 FROM Bookings WHERE pnr = ?;", (pnr,))
            if cursor.fetchone() is None:
                return pnr
        raise DatabaseError("Could not generate a unique PNR. Please try again.")

    # ------------------------------------------------------------------
    # Dashboard & Summary Queries
    # ------------------------------------------------------------------
    def get_dashboard_stats(self) -> dict:
        """Return aggregate statistics for the dashboard KPI cards."""
        try:
            with self._session() as conn:
                cur = conn.cursor()
                cur.execute("SELECT COUNT(*) AS total_trains, COALESCE(SUM(available_seats), 0) AS available_seats FROM Trains;")
                train_row = cur.fetchone()

                cur.execute(
                    """
                    SELECT
                        COUNT(*) AS total_bookings,
                        COALESCE(SUM(CASE WHEN status = 'Confirmed' THEN 1 ELSE 0 END), 0) AS confirmed_bookings,
                        COALESCE(SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END), 0) AS cancelled_tickets
                    FROM Bookings;
                    """
                )
                booking_row = cur.fetchone()

                return {
                    "total_trains": int(train_row["total_trains"]),
                    "available_seats": int(train_row["available_seats"]),
                    "total_bookings": int(booking_row["total_bookings"]),
                    "confirmed_bookings": int(booking_row["confirmed_bookings"]),
                    "cancelled_tickets": int(booking_row["cancelled_tickets"]),
                }
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to load dashboard statistics: {exc}") from exc

    def get_recent_bookings(self, limit: int = 10) -> list[dict]:
        """Return the most recent bookings for the dashboard table."""
        try:
            with self._session() as conn:
                cur = conn.cursor()
                cur.execute(
                    """
                    SELECT
                        b.booking_id, b.pnr, b.journey_date, b.travel_class, b.fare, b.status,
                        p.name AS passenger_name, p.phone,
                        t.train_number, t.train_name, t.source, t.destination
                    FROM Bookings b
                    JOIN Passengers p ON b.passenger_id = p.passenger_id
                    JOIN Trains t ON b.train_id = t.train_id
                    ORDER BY b.booking_id DESC
                    LIMIT ?;
                    """,
                    (limit,),
                )
                return [dict(row) for row in cur.fetchall()]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to load recent bookings: {exc}") from exc

    # ------------------------------------------------------------------
    # Train Queries & Admin CRUD
    # ------------------------------------------------------------------
    def get_all_trains(self) -> list[dict]:
        """Return all trains ordered by train number."""
        try:
            with self._session() as conn:
                cur = conn.cursor()
                cur.execute("SELECT * FROM Trains ORDER BY train_number ASC;")
                return [dict(row) for row in cur.fetchall()]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to load trains: {exc}") from exc

    def get_train_by_id(self, train_id: int) -> dict | None:
        """Fetch a single train record by ID."""
        try:
            with self._session() as conn:
                cur = conn.cursor()
                cur.execute("SELECT * FROM Trains WHERE train_id = ?;", (train_id,))
                row = cur.fetchone()
                return dict(row) if row else None
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to fetch train details: {exc}") from exc

    def get_station_names(self) -> list[str]:
        """Return a sorted list of unique station names across source and destination."""
        try:
            with self._session() as conn:
                cur = conn.cursor()
                cur.execute(
                    """
                    SELECT source AS station FROM Trains
                    UNION
                    SELECT destination AS station FROM Trains
                    ORDER BY station ASC;
                    """
                )
                return [row["station"] for row in cur.fetchall()]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to load stations: {exc}") from exc

    def search_trains(self, source: str = "", destination: str = "", journey_date: str = "") -> list[dict]:
        """Search trains by optional source, destination, and validated journey date."""
        if journey_date.strip():
            self.validate_journey_date(journey_date)

        conditions = []
        params = []

        if source.strip():
            conditions.append("LOWER(source) LIKE ?")
            params.append(f"%{source.strip().lower()}%")
        if destination.strip():
            conditions.append("LOWER(destination) LIKE ?")
            params.append(f"%{destination.strip().lower()}%")

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        query = f"SELECT * FROM Trains {where_clause} ORDER BY train_number ASC;"

        try:
            with self._session() as conn:
                cur = conn.cursor()
                cur.execute(query, params)
                return [dict(row) for row in cur.fetchall()]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Train search failed: {exc}") from exc

    def add_train(
        self,
        train_number: str,
        train_name: str,
        source: str,
        destination: str,
        departure_time: str,
        arrival_time: str,
        available_seats: int,
        fare: float,
    ) -> int:
        """Add a new train to the database."""
        try:
            with self._session() as conn:
                cur = conn.cursor()
                cur.execute(
                    """
                    INSERT INTO Trains (
                        train_number, train_name, source, destination,
                        departure_time, arrival_time, available_seats, fare
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        train_number.strip(),
                        train_name.strip(),
                        source.strip(),
                        destination.strip(),
                        departure_time.strip(),
                        arrival_time.strip(),
                        int(available_seats),
                        round(float(fare), 2),
                    ),
                )
                conn.commit()
                return cur.lastrowid
        except sqlite3.IntegrityError as exc:
            raise DatabaseError(f"Train number '{train_number}' already exists or violates constraints.") from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to add train: {exc}") from exc

    def update_train(
        self,
        train_id: int,
        train_number: str,
        train_name: str,
        source: str,
        destination: str,
        departure_time: str,
        arrival_time: str,
        available_seats: int,
        fare: float,
    ) -> None:
        """Update an existing train record."""
        try:
            with self._session() as conn:
                cur = conn.cursor()
                cur.execute(
                    """
                    UPDATE Trains
                    SET train_number = ?, train_name = ?, source = ?, destination = ?,
                        departure_time = ?, arrival_time = ?, available_seats = ?, fare = ?
                    WHERE train_id = ?;
                    """,
                    (
                        train_number.strip(),
                        train_name.strip(),
                        source.strip(),
                        destination.strip(),
                        departure_time.strip(),
                        arrival_time.strip(),
                        int(available_seats),
                        round(float(fare), 2),
                        int(train_id),
                    ),
                )
                if cur.rowcount == 0:
                    raise DatabaseError("Selected train record was not found.")
                conn.commit()
        except sqlite3.IntegrityError as exc:
            raise DatabaseError(f"Could not update train (duplicate train number or invalid values): {exc}") from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to update train: {exc}") from exc

    def delete_train(self, train_id: int) -> None:
        """Delete a train if no bookings reference it."""
        try:
            with self._session() as conn:
                cur = conn.cursor()
                cur.execute("SELECT COUNT(*) AS cnt FROM Bookings WHERE train_id = ?;", (train_id,))
                if cur.fetchone()["cnt"] > 0:
                    raise DatabaseError(
                        "Cannot delete this train because it has existing booking records."
                    )
                cur.execute("DELETE FROM Trains WHERE train_id = ?;", (train_id,))
                if cur.rowcount == 0:
                    raise DatabaseError("Selected train record was not found.")
                conn.commit()
        except sqlite3.IntegrityError as exc:
            raise DatabaseError("Cannot delete train because it is referenced by existing bookings.") from exc
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to delete train: {exc}") from exc

    # ------------------------------------------------------------------
    # Transactional Ticket Booking & Cancellation
    # ------------------------------------------------------------------
    def book_ticket(
        self,
        name: str,
        age: int,
        gender: str,
        phone: str,
        train_id: int,
        journey_date: str,
        travel_class: str,
    ) -> dict:
        """
        Book a ticket inside a single SQLite transaction:
        1. Validate journey date and inputs.
        2. Prevent duplicate Confirmed booking for same passenger phone/name, train, and date.
        3. Verify seat availability and decrement Trains.available_seats atomically.
        4. Reuse or insert Passenger record and create Bookings row with unique PNR.
        """
        clean_name = name.strip()
        clean_gender = gender.strip()
        clean_phone = phone.strip()
        valid_date = self.validate_journey_date(journey_date)

        if travel_class not in ("Sleeper", "AC"):
            raise DatabaseError("Travel class must be either 'Sleeper' or 'AC'.")

        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            cur = conn.cursor()

            # Check train and available seats
            cur.execute("SELECT * FROM Trains WHERE train_id = ?;", (train_id,))
            train = cur.fetchone()
            if train is None:
                raise DatabaseError("Selected train does not exist.")
            if train["available_seats"] <= 0:
                raise DatabaseError(
                    f"No seats available on {train['train_number']} - {train['train_name']}."
                )

            # Prevent duplicate active booking for same passenger on same train & date
            cur.execute(
                """
                SELECT b.pnr
                FROM Bookings b
                JOIN Passengers p ON b.passenger_id = p.passenger_id
                WHERE LOWER(p.name) = LOWER(?)
                  AND p.phone = ?
                  AND b.train_id = ?
                  AND b.journey_date = ?
                  AND b.status = 'Confirmed';
                """,
                (clean_name, clean_phone, train_id, valid_date),
            )
            existing = cur.fetchone()
            if existing is not None:
                raise DatabaseError(
                    f"Duplicate booking detected: {clean_name} already has a confirmed ticket "
                    f"({existing['pnr']}) on this train for {valid_date}."
                )

            # Reuse matching passenger or insert a new one
            cur.execute(
                """
                SELECT passenger_id FROM Passengers
                WHERE LOWER(name) = LOWER(?) AND age = ? AND LOWER(gender) = LOWER(?) AND phone = ?;
                """,
                (clean_name, int(age), clean_gender, clean_phone),
            )
            pax_row = cur.fetchone()
            if pax_row is not None:
                passenger_id = pax_row["passenger_id"]
            else:
                cur.execute(
                    "INSERT INTO Passengers (name, age, gender, phone) VALUES (?, ?, ?, ?);",
                    (clean_name, int(age), clean_gender, clean_phone),
                )
                passenger_id = cur.lastrowid

            # Atomically decrement seat count
            cur.execute(
                """
                UPDATE Trains
                SET available_seats = available_seats - 1
                WHERE train_id = ? AND available_seats > 0;
                """,
                (train_id,),
            )
            if cur.rowcount != 1:
                raise DatabaseError("Seats became unavailable while processing your booking.")

            final_fare = self.calculate_fare(train["fare"], travel_class)
            pnr = self._generate_unique_pnr(cur)

            cur.execute(
                """
                INSERT INTO Bookings (
                    pnr, passenger_id, train_id, journey_date, travel_class, fare, status
                ) VALUES (?, ?, ?, ?, ?, ?, 'Confirmed');
                """,
                (pnr, passenger_id, train_id, valid_date, travel_class, final_fare),
            )
            booking_id = cur.lastrowid
            conn.commit()

            return {
                "booking_id": booking_id,
                "pnr": pnr,
                "passenger_id": passenger_id,
                "passenger_name": clean_name,
                "train_number": train["train_number"],
                "train_name": train["train_name"],
                "source": train["source"],
                "destination": train["destination"],
                "journey_date": valid_date,
                "travel_class": travel_class,
                "fare": final_fare,
                "status": "Confirmed",
            }
        except DatabaseError:
            conn.rollback()
            raise
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError(f"Booking transaction failed: {exc}") from exc
        finally:
            conn.close()

    def get_booking_by_pnr(self, pnr: str) -> dict | None:
        """Fetch full booking, passenger, and train details by PNR."""
        clean_pnr = pnr.strip().upper()
        if not clean_pnr:
            return None
        try:
            with self._session() as conn:
                cur = conn.cursor()
                cur.execute(
                    """
                    SELECT
                        b.booking_id, b.pnr, b.journey_date, b.travel_class, b.fare, b.status,
                        p.passenger_id, p.name AS passenger_name, p.age, p.gender, p.phone,
                        t.train_id, t.train_number, t.train_name, t.source, t.destination,
                        t.departure_time, t.arrival_time, t.available_seats
                    FROM Bookings b
                    JOIN Passengers p ON b.passenger_id = p.passenger_id
                    JOIN Trains t ON b.train_id = t.train_id
                    WHERE UPPER(b.pnr) = ?;
                    """,
                    (clean_pnr,),
                )
                row = cur.fetchone()
                return dict(row) if row else None
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to look up PNR: {exc}") from exc

    def cancel_ticket(self, pnr: str) -> dict:
        """
        Cancel a confirmed ticket inside a SQLite transaction:
        1. Verify PNR exists and is currently 'Confirmed'.
        2. Mark Bookings.status = 'Cancelled'.
        3. Increment Trains.available_seats by 1.
        """
        clean_pnr = pnr.strip().upper()
        if not clean_pnr:
            raise DatabaseError("Please enter a valid PNR number.")

        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            cur = conn.cursor()

            cur.execute(
                """
                SELECT b.booking_id, b.pnr, b.train_id, b.status, p.name AS passenger_name,
                       t.train_number, t.train_name
                FROM Bookings b
                JOIN Passengers p ON b.passenger_id = p.passenger_id
                JOIN Trains t ON b.train_id = t.train_id
                WHERE UPPER(b.pnr) = ?;
                """,
                (clean_pnr,),
            )
            booking = cur.fetchone()
            if booking is None:
                raise DatabaseError(f"No booking found with PNR '{clean_pnr}'.")
            if booking["status"] == "Cancelled":
                raise DatabaseError(f"Ticket '{booking['pnr']}' is already cancelled.")

            cur.execute(
                """
                UPDATE Bookings
                SET status = 'Cancelled'
                WHERE booking_id = ? AND status = 'Confirmed';
                """,
                (booking["booking_id"],),
            )
            if cur.rowcount != 1:
                raise DatabaseError("Ticket could not be cancelled because it is not confirmed.")

            cur.execute(
                """
                UPDATE Trains
                SET available_seats = available_seats + 1
                WHERE train_id = ?;
                """,
                (booking["train_id"],),
            )

            conn.commit()
            return dict(booking)
        except DatabaseError:
            conn.rollback()
            raise
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError(f"Cancellation transaction failed: {exc}") from exc
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Passenger & Booking History Queries
    # ------------------------------------------------------------------
    def search_passengers(self, query_text: str = "") -> list[dict]:
        """Search passengers by passenger name or PNR number, including booking count."""
        cleaned = query_text.strip().lower()
        try:
            with self._session() as conn:
                cur = conn.cursor()
                if cleaned:
                    like_term = f"%{cleaned}%"
                    cur.execute(
                        """
                        SELECT
                            p.passenger_id, p.name, p.age, p.gender, p.phone,
                            COUNT(b.booking_id) AS total_bookings
                        FROM Passengers p
                        LEFT JOIN Bookings b ON p.passenger_id = b.passenger_id
                        WHERE LOWER(p.name) LIKE ? OR LOWER(b.pnr) LIKE ?
                        GROUP BY p.passenger_id
                        ORDER BY p.passenger_id DESC;
                        """,
                        (like_term, like_term),
                    )
                else:
                    cur.execute(
                        """
                        SELECT
                            p.passenger_id, p.name, p.age, p.gender, p.phone,
                            COUNT(b.booking_id) AS total_bookings
                        FROM Passengers p
                        LEFT JOIN Bookings b ON p.passenger_id = b.passenger_id
                        GROUP BY p.passenger_id
                        ORDER BY p.passenger_id DESC;
                        """
                    )
                return [dict(row) for row in cur.fetchall()]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to search passengers: {exc}") from exc

    def get_passenger_bookings(self, passenger_id: int) -> list[dict]:
        """Return all bookings made by a specific passenger."""
        try:
            with self._session() as conn:
                cur = conn.cursor()
                cur.execute(
                    """
                    SELECT
                        b.booking_id, b.pnr, b.journey_date, b.travel_class, b.fare, b.status,
                        t.train_number, t.train_name, t.source, t.destination
                    FROM Bookings b
                    JOIN Trains t ON b.train_id = t.train_id
                    WHERE b.passenger_id = ?
                    ORDER BY b.booking_id DESC;
                    """,
                    (passenger_id,),
                )
                return [dict(row) for row in cur.fetchall()]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to fetch passenger booking history: {exc}") from exc

    def get_all_bookings(self, search_text: str = "", status_filter: str = "All") -> list[dict]:
        """Return all bookings with optional search text and status filter."""
        conditions = []
        params = []

        if search_text.strip():
            term = f"%{search_text.strip().lower()}%"
            conditions.append(
                "(LOWER(b.pnr) LIKE ? OR LOWER(p.name) LIKE ? OR LOWER(t.train_number) LIKE ? OR LOWER(t.train_name) LIKE ?)"
            )
            params.extend([term, term, term, term])

        if status_filter in ("Confirmed", "Cancelled"):
            conditions.append("b.status = ?")
            params.append(status_filter)

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        query = f"""
            SELECT
                b.booking_id, b.pnr, b.journey_date, b.travel_class, b.fare, b.status,
                p.passenger_id, p.name AS passenger_name, p.age, p.gender, p.phone,
                t.train_id, t.train_number, t.train_name, t.source, t.destination
            FROM Bookings b
            JOIN Passengers p ON b.passenger_id = p.passenger_id
            JOIN Trains t ON b.train_id = t.train_id
            {where_clause}
            ORDER BY b.booking_id DESC;
        """
        try:
            with self._session() as conn:
                cur = conn.cursor()
                cur.execute(query, params)
                return [dict(row) for row in cur.fetchall()]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to fetch booking history: {exc}") from exc

    @staticmethod
    def verify_admin(username: str, password: str) -> bool:
        """Validate admin credentials."""
        return ADMIN_CREDENTIALS.get(username.strip()) == password
