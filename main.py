"""
main.py
Tkinter desktop application for the Railway Reservation System.
Provides a modern sidebar-driven interface covering:
- Dashboard
- Train Search
- Ticket Booking
- Passenger Management
- Ticket Cancellation
- Booking History
- Admin Panel (Train CRUD, All Bookings, Passenger Records)
"""

from datetime import date, datetime
import tkinter as tk
from tkinter import messagebox, ttk

from database import DatabaseError, RailwayDatabase


# Color Palette
COLORS = {
    "sidebar_bg": "#0F172A",
    "sidebar_hover": "#1E293B",
    "sidebar_active": "#2563EB",
    "sidebar_text": "#E2E8F0",
    "sidebar_muted": "#94A3B8",
    "bg": "#F1F5F9",
    "card": "#FFFFFF",
    "border": "#CBD5E1",
    "text": "#0F172A",
    "muted": "#475569",
    "primary": "#2563EB",
    "primary_dark": "#1D4ED8",
    "success": "#059669",
    "danger": "#DC2626",
    "warning": "#D97706",
    "secondary": "#475569",
    "row_even": "#FFFFFF",
    "row_odd": "#F8FAFC",
}

FONTS = {
    "brand": ("Segoe UI", 15, "bold"),
    "brand_sub": ("Segoe UI", 9),
    "header": ("Segoe UI", 18, "bold"),
    "subheader": ("Segoe UI", 11, "bold"),
    "kpi_value": ("Segoe UI", 22, "bold"),
    "kpi_label": ("Segoe UI", 10),
    "body": ("Segoe UI", 10),
    "body_bold": ("Segoe UI", 10, "bold"),
    "small": ("Segoe UI", 9),
    "nav": ("Segoe UI", 10, "bold"),
}


class RailwayReservationApp:
    """Main Tkinter desktop application controller."""

    def __init__(self, root: tk.Tk, db: RailwayDatabase | None = None):
        self.root = root
        self.db = db if db is not None else RailwayDatabase()

        self.root.title("Railway Reservation System")
        self.root.geometry("1220x740")
        self.root.minsize(1040, 660)
        self.root.configure(bg=COLORS["bg"])
        self._center_window(1220, 740)

        self.admin_logged_in = False
        self.selected_admin_train_id: int | None = None
        self.train_map: dict[str, dict] = {}
        self.nav_buttons: dict[str, tk.Button] = {}
        self.views: dict[str, tk.Frame] = {}
        self.current_view_key: str = "dashboard"

        self._configure_styles()
        self._build_layout()
        self.show_view("dashboard")

    # ------------------------------------------------------------------
    # Window & Style Setup
    # ------------------------------------------------------------------
    def _center_window(self, width: int, height: int) -> None:
        self.root.update_idletasks()
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = max((screen_w - width) // 2, 0)
        y = max((screen_h - height) // 2, 0)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure(
            "Treeview",
            background=COLORS["card"],
            foreground=COLORS["text"],
            fieldbackground=COLORS["card"],
            rowheight=28,
            font=FONTS["body"],
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            background="#E2E8F0",
            foreground=COLORS["text"],
            font=FONTS["body_bold"],
            relief="flat",
            padding=(8, 6),
        )
        style.map(
            "Treeview",
            background=[("selected", "#DBEAFE")],
            foreground=[("selected", COLORS["text"])],
        )

        style.configure("TCombobox", padding=5, font=FONTS["body"])
        style.configure("TNotebook", background=COLORS["bg"], borderwidth=0)
        style.configure("TNotebook.Tab", font=FONTS["body_bold"], padding=(14, 8))

    def _build_layout(self) -> None:
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(1, weight=1)

        # Left Navigation Sidebar
        self.sidebar = tk.Frame(self.root, bg=COLORS["sidebar_bg"], width=235)
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.sidebar.grid_propagate(False)

        brand_frame = tk.Frame(self.sidebar, bg=COLORS["sidebar_bg"], padx=18, pady=22)
        brand_frame.pack(fill="x")
        tk.Label(
            brand_frame,
            text="Indian Railways",
            bg=COLORS["sidebar_bg"],
            fg="#FFFFFF",
            font=FONTS["brand"],
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            brand_frame,
            text="Reservation Portal",
            bg=COLORS["sidebar_bg"],
            fg=COLORS["sidebar_muted"],
            font=FONTS["brand_sub"],
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        tk.Frame(self.sidebar, bg="#1E293B", height=1).pack(fill="x", padx=16, pady=(0, 14))

        nav_items = [
            ("dashboard", "Dashboard"),
            ("search", "Search Trains"),
            ("book", "Book Ticket"),
            ("passengers", "Passengers"),
            ("cancel", "Cancel Ticket"),
            ("history", "Booking History"),
            ("admin", "Admin Panel"),
        ]
        for key, label in nav_items:
            btn = tk.Button(
                self.sidebar,
                text=f"   {label}",
                bg=COLORS["sidebar_bg"],
                fg=COLORS["sidebar_text"],
                activebackground=COLORS["sidebar_active"],
                activeforeground="#FFFFFF",
                font=FONTS["nav"],
                bd=0,
                relief="flat",
                anchor="w",
                padx=14,
                pady=11,
                cursor="hand2",
                command=lambda k=key: self.show_view(k),
            )
            btn.pack(fill="x", padx=12, pady=3)
            self.nav_buttons[key] = btn

        # Footer info inside sidebar
        footer = tk.Frame(self.sidebar, bg=COLORS["sidebar_bg"], padx=18, pady=16)
        footer.pack(side="bottom", fill="x")
        tk.Label(
            footer,
            text=f"Today: {date.today().strftime('%d %b %Y')}",
            bg=COLORS["sidebar_bg"],
            fg=COLORS["sidebar_muted"],
            font=FONTS["small"],
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            footer,
            text="SQLite Local Storage",
            bg=COLORS["sidebar_bg"],
            fg="#64748B",
            font=FONTS["small"],
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        # Main Content Container
        self.content_area = tk.Frame(self.root, bg=COLORS["bg"], padx=24, pady=20)
        self.content_area.grid(row=0, column=1, sticky="nsew")
        self.content_area.grid_rowconfigure(0, weight=1)
        self.content_area.grid_columnconfigure(0, weight=1)

        self.views["dashboard"] = self._build_dashboard_view()
        self.views["search"] = self._build_search_view()
        self.views["book"] = self._build_booking_view()
        self.views["passengers"] = self._build_passengers_view()
        self.views["cancel"] = self._build_cancel_view()
        self.views["history"] = self._build_history_view()
        self.views["admin"] = self._build_admin_view()

        for frame in self.views.values():
            frame.grid(row=0, column=0, sticky="nsew")

    def show_view(self, key: str) -> None:
        """Switch active content frame and refresh its data from SQLite."""
        self.current_view_key = key
        for nav_key, btn in self.nav_buttons.items():
            if nav_key == key:
                btn.configure(bg=COLORS["sidebar_active"], fg="#FFFFFF")
            else:
                btn.configure(bg=COLORS["sidebar_bg"], fg=COLORS["sidebar_text"])

        self.views[key].tkraise()
        self.refresh_view(key)

    def refresh_view(self, key: str) -> None:
        """Reload live database state for the active view."""
        refreshers = {
            "dashboard": self._refresh_dashboard,
            "search": self._refresh_search_view,
            "book": self._refresh_booking_trains,
            "passengers": self._refresh_passengers,
            "history": self._refresh_history,
            "admin": self._refresh_admin_data,
        }
        if key in refreshers:
            refreshers[key]()

    # ------------------------------------------------------------------
    # Reusable UI Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _make_card(parent: tk.Widget, padx: int = 18, pady: int = 16) -> tk.Frame:
        return tk.Frame(
            parent,
            bg=COLORS["card"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=padx,
            pady=pady,
        )

    @staticmethod
    def _make_button(
        parent: tk.Widget,
        text: str,
        command,
        color: str = COLORS["primary"],
        padx: int = 16,
        pady: int = 7,
    ) -> tk.Button:
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=color,
            fg="#FFFFFF",
            activebackground=color,
            activeforeground="#FFFFFF",
            font=FONTS["body_bold"],
            bd=0,
            relief="flat",
            padx=padx,
            pady=pady,
            cursor="hand2",
        )

    @staticmethod
    def _make_header(parent: tk.Widget, title: str, subtitle: str) -> tk.Frame:
        header = tk.Frame(parent, bg=COLORS["bg"])
        header.pack(fill="x", pady=(0, 16))
        tk.Label(
            header, text=title, bg=COLORS["bg"], fg=COLORS["text"], font=FONTS["header"], anchor="w"
        ).pack(fill="x")
        tk.Label(
            header, text=subtitle, bg=COLORS["bg"], fg=COLORS["muted"], font=FONTS["body"], anchor="w"
        ).pack(fill="x", pady=(2, 0))
        return header

    @staticmethod
    def _create_treeview(
        parent: tk.Widget, columns: list[tuple[str, str, int, str]], height: int = 10
    ) -> ttk.Treeview:
        """Create a Treeview with vertical/horizontal scrollbars and alternating row tags."""
        container = tk.Frame(parent, bg=COLORS["card"])
        container.pack(fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        col_ids = [col[0] for col in columns]
        tree = ttk.Treeview(container, columns=col_ids, show="headings", height=height, selectmode="browse")

        for col_id, heading, width, anchor in columns:
            tree.heading(col_id, text=heading, anchor=anchor)
            tree.column(col_id, width=width, minwidth=max(60, width // 2), anchor=anchor)

        y_scroll = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        x_scroll = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

        tree.tag_configure("even", background=COLORS["row_even"])
        tree.tag_configure("odd", background=COLORS["row_odd"])
        tree.tag_configure("confirmed", foreground=COLORS["success"])
        tree.tag_configure("cancelled", foreground=COLORS["danger"])
        return tree

    @staticmethod
    def _clear_tree(tree: ttk.Treeview) -> None:
        for item in tree.get_children():
            tree.delete(item)

    @staticmethod
    def _format_currency(amount: float) -> str:
        return f"Rs. {float(amount):,.2f}"

    # ------------------------------------------------------------------
    # View A: Dashboard
    # ------------------------------------------------------------------
    def _build_dashboard_view(self) -> tk.Frame:
        frame = tk.Frame(self.content_area, bg=COLORS["bg"])
        self._make_header(
            frame,
            "Dashboard",
            "Overview of trains, seat availability, reservations, and recent activity",
        )

        # KPI Cards Row
        kpi_row = tk.Frame(frame, bg=COLORS["bg"])
        kpi_row.pack(fill="x", pady=(0, 18))
        for i in range(4):
            kpi_row.grid_columnconfigure(i, weight=1, uniform="kpi")

        self.kpi_vars = {
            "total_trains": tk.StringVar(value="0"),
            "total_bookings": tk.StringVar(value="0"),
            "available_seats": tk.StringVar(value="0"),
            "cancelled_tickets": tk.StringVar(value="0"),
        }
        kpi_specs = [
            ("total_trains", "Total Trains", COLORS["primary"]),
            ("total_bookings", "Total Bookings", "#7C3AED"),
            ("available_seats", "Available Seats", COLORS["success"]),
            ("cancelled_tickets", "Cancelled Tickets", COLORS["danger"]),
        ]
        for idx, (var_key, label, accent) in enumerate(kpi_specs):
            card = self._make_card(kpi_row, padx=16, pady=14)
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 8, 0 if idx == 3 else 8))
            tk.Frame(card, bg=accent, height=4).pack(fill="x", pady=(0, 10))
            tk.Label(
                card, textvariable=self.kpi_vars[var_key], bg=COLORS["card"], fg=COLORS["text"], font=FONTS["kpi_value"]
            ).pack(anchor="w")
            tk.Label(
                card, text=label, bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["kpi_label"]
            ).pack(anchor="w", pady=(2, 0))

        # Recent Bookings Section
        table_card = self._make_card(frame)
        table_card.pack(fill="both", expand=True)

        top_bar = tk.Frame(table_card, bg=COLORS["card"])
        top_bar.pack(fill="x", pady=(0, 10))
        tk.Label(
            top_bar, text="Recent Bookings", bg=COLORS["card"], fg=COLORS["text"], font=FONTS["subheader"]
        ).pack(side="left")

        btn_group = tk.Frame(top_bar, bg=COLORS["card"])
        btn_group.pack(side="right")
        self._make_button(
            btn_group, "Search Trains", lambda: self.show_view("search"), COLORS["secondary"], padx=12, pady=5
        ).pack(side="left", padx=(0, 8))
        self._make_button(
            btn_group, "Book Ticket", lambda: self.show_view("book"), COLORS["primary"], padx=12, pady=5
        ).pack(side="left", padx=(0, 8))
        self._make_button(
            btn_group, "Refresh", self._refresh_dashboard, COLORS["success"], padx=12, pady=5
        ).pack(side="left")

        columns = [
            ("pnr", "PNR Number", 120, "center"),
            ("passenger", "Passenger Name", 170, "w"),
            ("train", "Train", 220, "w"),
            ("date", "Journey Date", 110, "center"),
            ("class", "Class", 90, "center"),
            ("fare", "Fare", 110, "e"),
            ("status", "Status", 100, "center"),
        ]
        self.dashboard_tree = self._create_treeview(table_card, columns, height=12)
        return frame

    def _refresh_dashboard(self) -> None:
        try:
            stats = self.db.get_dashboard_stats()
            self.kpi_vars["total_trains"].set(str(stats["total_trains"]))
            self.kpi_vars["total_bookings"].set(str(stats["total_bookings"]))
            self.kpi_vars["available_seats"].set(str(stats["available_seats"]))
            self.kpi_vars["cancelled_tickets"].set(str(stats["cancelled_tickets"]))

            self._clear_tree(self.dashboard_tree)
            for idx, row in enumerate(self.db.get_recent_bookings(limit=12)):
                row_tag = "even" if idx % 2 == 0 else "odd"
                status_tag = "confirmed" if row["status"] == "Confirmed" else "cancelled"
                self.dashboard_tree.insert(
                    "",
                    "end",
                    values=(
                        row["pnr"],
                        row["passenger_name"],
                        f"{row['train_number']} - {row['train_name']}",
                        row["journey_date"],
                        row["travel_class"],
                        self._format_currency(row["fare"]),
                        row["status"],
                    ),
                    tags=(row_tag, status_tag),
                )
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc))

    # ------------------------------------------------------------------
    # View B: Train Search
    # ------------------------------------------------------------------
    def _build_search_view(self) -> tk.Frame:
        frame = tk.Frame(self.content_area, bg=COLORS["bg"])
        self._make_header(
            frame,
            "Train Search",
            "Find available trains by source, destination, and journey date",
        )

        search_card = self._make_card(frame)
        search_card.pack(fill="x", pady=(0, 14))
        for col in range(4):
            search_card.grid_columnconfigure(col, weight=1)

        self.search_source_var = tk.StringVar()
        self.search_dest_var = tk.StringVar()
        self.search_date_var = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))

        tk.Label(search_card, text="Source Station", bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]).grid(
            row=0, column=0, sticky="w", padx=(0, 10)
        )
        tk.Label(search_card, text="Destination Station", bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]).grid(
            row=0, column=1, sticky="w", padx=(0, 10)
        )
        tk.Label(search_card, text="Journey Date (YYYY-MM-DD)", bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]).grid(
            row=0, column=2, sticky="w", padx=(0, 10)
        )

        self.search_source_cb = ttk.Combobox(search_card, textvariable=self.search_source_var, font=FONTS["body"])
        self.search_source_cb.grid(row=1, column=0, sticky="ew", padx=(0, 10), pady=(4, 0))

        self.search_dest_cb = ttk.Combobox(search_card, textvariable=self.search_dest_var, font=FONTS["body"])
        self.search_dest_cb.grid(row=1, column=1, sticky="ew", padx=(0, 10), pady=(4, 0))

        self.search_date_entry = ttk.Entry(search_card, textvariable=self.search_date_var, font=FONTS["body"])
        self.search_date_entry.grid(row=1, column=2, sticky="ew", padx=(0, 10), pady=(4, 0))

        actions = tk.Frame(search_card, bg=COLORS["card"])
        actions.grid(row=1, column=3, sticky="e", pady=(4, 0))
        self._make_button(actions, "Search", self._perform_train_search, COLORS["primary"], padx=14, pady=5).pack(
            side="left", padx=(0, 6)
        )
        self._make_button(actions, "Swap", self._swap_search_stations, COLORS["secondary"], padx=10, pady=5).pack(
            side="left", padx=(0, 6)
        )
        self._make_button(actions, "Show All", self._reset_train_search, COLORS["success"], padx=12, pady=5).pack(
            side="left"
        )

        # Results Table Card
        table_card = self._make_card(frame)
        table_card.pack(fill="both", expand=True)

        top_bar = tk.Frame(table_card, bg=COLORS["card"])
        top_bar.pack(fill="x", pady=(0, 10))
        tk.Label(
            top_bar, text="Available Trains (Sleeper Base Fare Shown)", bg=COLORS["card"], fg=COLORS["text"], font=FONTS["subheader"]
        ).pack(side="left")
        self._make_button(
            top_bar, "Book Selected Train", self._book_selected_search_train, COLORS["primary"], padx=14, pady=5
        ).pack(side="right")

        columns = [
            ("train_number", "Train No.", 90, "center"),
            ("train_name", "Train Name", 210, "w"),
            ("source", "Source", 145, "w"),
            ("destination", "Destination", 145, "w"),
            ("departure", "Departure", 90, "center"),
            ("arrival", "Arrival", 90, "center"),
            ("seats", "Avail. Seats", 95, "center"),
            ("fare", "Fare (Sleeper)", 110, "e"),
        ]
        self.search_tree = self._create_treeview(table_card, columns, height=13)
        self.search_tree.bind("<Double-1>", lambda _e: self._book_selected_search_train())
        return frame

    def _refresh_search_view(self) -> None:
        try:
            stations = self.db.get_station_names()
            self.search_source_cb["values"] = stations
            self.search_dest_cb["values"] = stations
            self._populate_search_results(
                self.db.search_trains(
                    self.search_source_var.get(),
                    self.search_dest_var.get(),
                    "",
                )
            )
        except DatabaseError as exc:
            messagebox.showerror("Error", str(exc))

    def _perform_train_search(self) -> None:
        try:
            trains = self.db.search_trains(
                self.search_source_var.get(),
                self.search_dest_var.get(),
                self.search_date_var.get(),
            )
            self._populate_search_results(trains)
            if not trains:
                messagebox.showinfo("No Trains Found", "No trains matched your search criteria.")
        except DatabaseError as exc:
            messagebox.showwarning("Invalid Search", str(exc))

    def _swap_search_stations(self) -> None:
        src = self.search_source_var.get()
        dst = self.search_dest_var.get()
        self.search_source_var.set(dst)
        self.search_dest_var.set(src)

    def _reset_train_search(self) -> None:
        self.search_source_var.set("")
        self.search_dest_var.set("")
        self.search_date_var.set(date.today().strftime("%Y-%m-%d"))
        self._refresh_search_view()

    def _populate_search_results(self, trains: list[dict]) -> None:
        self._clear_tree(self.search_tree)
        for idx, train in enumerate(trains):
            tag = "even" if idx % 2 == 0 else "odd"
            self.search_tree.insert(
                "",
                "end",
                iid=str(train["train_id"]),
                values=(
                    train["train_number"],
                    train["train_name"],
                    train["source"],
                    train["destination"],
                    train["departure_time"],
                    train["arrival_time"],
                    train["available_seats"],
                    self._format_currency(train["fare"]),
                ),
                tags=(tag,),
            )

    def _book_selected_search_train(self) -> None:
        selected = self.search_tree.selection()
        if not selected:
            messagebox.showwarning("Select Train", "Please select a train from the table to book.")
            return
        train_id = int(selected[0])
        journey_date = self.search_date_var.get().strip() or date.today().strftime("%Y-%m-%d")
        self.show_view("book")
        self.book_date_var.set(journey_date)
        for label, train in self.train_map.items():
            if train["train_id"] == train_id:
                self.book_train_var.set(label)
                self._update_booking_summary()
                break

    # ------------------------------------------------------------------
    # View C: Ticket Booking
    # ------------------------------------------------------------------
    def _build_booking_view(self) -> tk.Frame:
        frame = tk.Frame(self.content_area, bg=COLORS["bg"])
        self._make_header(
            frame,
            "Book Ticket",
            "Enter passenger details, select train & class, and generate a confirmed PNR",
        )

        body = tk.Frame(frame, bg=COLORS["bg"])
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=2)
        body.grid_rowconfigure(0, weight=1)

        # Left Form Card
        form_card = self._make_card(body, padx=22, pady=20)
        form_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        form_card.grid_columnconfigure(1, weight=1)

        tk.Label(
            form_card, text="Passenger & Journey Details", bg=COLORS["card"], fg=COLORS["text"], font=FONTS["subheader"]
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 14))

        self.book_name_var = tk.StringVar()
        self.book_age_var = tk.StringVar()
        self.book_gender_var = tk.StringVar(value="Male")
        self.book_phone_var = tk.StringVar()
        self.book_train_var = tk.StringVar()
        self.book_date_var = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        self.book_class_var = tk.StringVar(value="Sleeper")

        fields = [
            ("Passenger Name *", ttk.Entry(form_card, textvariable=self.book_name_var, font=FONTS["body"])),
            ("Age *", ttk.Entry(form_card, textvariable=self.book_age_var, font=FONTS["body"])),
            (
                "Gender *",
                ttk.Combobox(
                    form_card,
                    textvariable=self.book_gender_var,
                    values=("Male", "Female", "Other"),
                    state="readonly",
                    font=FONTS["body"],
                ),
            ),
            ("Phone (10 digits) *", ttk.Entry(form_card, textvariable=self.book_phone_var, font=FONTS["body"])),
        ]

        for row_idx, (label, widget) in enumerate(fields, start=1):
            tk.Label(
                form_card, text=label, bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]
            ).grid(row=row_idx, column=0, sticky="w", pady=7, padx=(0, 16))
            widget.grid(row=row_idx, column=1, sticky="ew", pady=7)

        tk.Label(
            form_card, text="Select Train *", bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]
        ).grid(row=5, column=0, sticky="w", pady=7, padx=(0, 16))
        self.book_train_cb = ttk.Combobox(
            form_card, textvariable=self.book_train_var, state="readonly", font=FONTS["body"]
        )
        self.book_train_cb.grid(row=5, column=1, sticky="ew", pady=7)
        self.book_train_cb.bind("<<ComboboxSelected>>", lambda _e: self._update_booking_summary())

        tk.Label(
            form_card, text="Journey Date *", bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]
        ).grid(row=6, column=0, sticky="w", pady=7, padx=(0, 16))
        ttk.Entry(form_card, textvariable=self.book_date_var, font=FONTS["body"]).grid(
            row=6, column=1, sticky="ew", pady=7
        )

        tk.Label(
            form_card, text="Travel Class *", bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]
        ).grid(row=7, column=0, sticky="w", pady=7, padx=(0, 16))

        class_frame = tk.Frame(form_card, bg=COLORS["card"])
        class_frame.grid(row=7, column=1, sticky="w", pady=7)
        for cls_name in ("Sleeper", "AC"):
            tk.Radiobutton(
                class_frame,
                text=cls_name,
                variable=self.book_class_var,
                value=cls_name,
                bg=COLORS["card"],
                fg=COLORS["text"],
                font=FONTS["body"],
                activebackground=COLORS["card"],
                command=self._update_booking_summary,
            ).pack(side="left", padx=(0, 18))

        btn_row = tk.Frame(form_card, bg=COLORS["card"])
        btn_row.grid(row=8, column=0, columnspan=2, sticky="w", pady=(18, 0))
        self._make_button(btn_row, "Confirm Booking", self._submit_booking, COLORS["success"], padx=18, pady=9).pack(
            side="left", padx=(0, 10)
        )
        self._make_button(btn_row, "Clear Form", self._clear_booking_form, COLORS["secondary"], padx=14, pady=9).pack(
            side="left"
        )

        # Right Summary Card
        summary_card = self._make_card(body, padx=22, pady=20)
        summary_card.grid(row=0, column=1, sticky="nsew")

        tk.Label(
            summary_card, text="Selected Train & Fare Summary", bg=COLORS["card"], fg=COLORS["text"], font=FONTS["subheader"]
        ).pack(anchor="w", pady=(0, 14))

        self.summary_vars = {
            "train": tk.StringVar(value="-"),
            "route": tk.StringVar(value="-"),
            "timing": tk.StringVar(value="-"),
            "seats": tk.StringVar(value="-"),
            "class_name": tk.StringVar(value="Sleeper"),
            "fare": tk.StringVar(value="Rs. 0.00"),
        }

        summary_items = [
            ("Train", "train"),
            ("Route", "route"),
            ("Timings", "timing"),
            ("Available Seats", "seats"),
            ("Travel Class", "class_name"),
            ("Total Ticket Fare", "fare"),
        ]
        for label, key in summary_items:
            row = tk.Frame(summary_card, bg=COLORS["card"], pady=7)
            row.pack(fill="x")
            tk.Label(row, text=label, bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body"]).pack(side="left")
            tk.Label(
                row,
                textvariable=self.summary_vars[key],
                bg=COLORS["card"],
                fg=COLORS["primary"] if key == "fare" else COLORS["text"],
                font=FONTS["body_bold"],
            ).pack(side="right")
            tk.Frame(summary_card, bg="#E2E8F0", height=1).pack(fill="x")

        tk.Label(
            summary_card,
            text="Note: AC class fare is calculated at 1.6x of the base Sleeper fare. "
            "Journey date must be today or in the future (YYYY-MM-DD).",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=FONTS["small"],
            wraplength=310,
            justify="left",
        ).pack(anchor="w", pady=(16, 0))

        return frame

    def _refresh_booking_trains(self) -> None:
        try:
            trains = self.db.get_all_trains()
            self.train_map = {}
            labels = []
            for t in trains:
                label = f"{t['train_number']} - {t['train_name']} ({t['source']} -> {t['destination']})"
                self.train_map[label] = t
                labels.append(label)
            self.book_train_cb["values"] = labels
            if labels and self.book_train_var.get() not in self.train_map:
                self.book_train_var.set(labels[0])
            self._update_booking_summary()
        except DatabaseError as exc:
            messagebox.showerror("Error", str(exc))

    def _update_booking_summary(self) -> None:
        label = self.book_train_var.get()
        train = self.train_map.get(label)
        travel_class = self.book_class_var.get()
        self.summary_vars["class_name"].set(travel_class)

        if not train:
            for key in ("train", "route", "timing", "seats"):
                self.summary_vars[key].set("-")
            self.summary_vars["fare"].set("Rs. 0.00")
            return

        fare = self.db.calculate_fare(train["fare"], travel_class)
        self.summary_vars["train"].set(f"{train['train_number']} - {train['train_name']}")
        self.summary_vars["route"].set(f"{train['source']} -> {train['destination']}")
        self.summary_vars["timing"].set(f"{train['departure_time']} to {train['arrival_time']}")
        self.summary_vars["seats"].set(str(train["available_seats"]))
        self.summary_vars["fare"].set(self._format_currency(fare))

    def _clear_booking_form(self) -> None:
        self.book_name_var.set("")
        self.book_age_var.set("")
        self.book_gender_var.set("Male")
        self.book_phone_var.set("")
        self.book_date_var.set(date.today().strftime("%Y-%m-%d"))
        self.book_class_var.set("Sleeper")
        self._update_booking_summary()

    def _submit_booking(self) -> None:
        name = self.book_name_var.get().strip()
        age_str = self.book_age_var.get().strip()
        gender = self.book_gender_var.get().strip()
        phone = self.book_phone_var.get().strip()
        train_label = self.book_train_var.get()
        journey_date = self.book_date_var.get().strip()
        travel_class = self.book_class_var.get()

        if not name or not age_str or not gender or not phone or not train_label or not journey_date:
            messagebox.showwarning("Validation Error", "Please fill in all required booking fields.")
            return

        if not age_str.isdigit() or not (1 <= int(age_str) <= 120):
            messagebox.showwarning("Validation Error", "Age must be a valid number between 1 and 120.")
            return

        if not (phone.isdigit() and len(phone) == 10):
            messagebox.showwarning("Validation Error", "Phone number must be exactly 10 digits.")
            return

        train = self.train_map.get(train_label)
        if not train:
            messagebox.showwarning("Validation Error", "Please select a valid train.")
            return

        try:
            receipt = self.db.book_ticket(
                name=name,
                age=int(age_str),
                gender=gender,
                phone=phone,
                train_id=train["train_id"],
                journey_date=journey_date,
                travel_class=travel_class,
            )
            self._refresh_booking_trains()
            self._clear_booking_form()
            messagebox.showinfo(
                "Booking Confirmed",
                f"Ticket booked successfully!\n\n"
                f"PNR Number: {receipt['pnr']}\n"
                f"Passenger: {receipt['passenger_name']}\n"
                f"Train: {receipt['train_number']} - {receipt['train_name']}\n"
                f"Route: {receipt['source']} -> {receipt['destination']}\n"
                f"Date: {receipt['journey_date']} | Class: {receipt['travel_class']}\n"
                f"Fare Paid: {self._format_currency(receipt['fare'])}",
            )
        except DatabaseError as exc:
            messagebox.showerror("Booking Failed", str(exc))

    # ------------------------------------------------------------------
    # View D: Passenger Management
    # ------------------------------------------------------------------
    def _build_passengers_view(self) -> tk.Frame:
        frame = tk.Frame(self.content_area, bg=COLORS["bg"])
        self._make_header(
            frame,
            "Passenger Management",
            "Search passengers by name or PNR and view their complete booking history",
        )

        search_card = self._make_card(frame, pady=12)
        search_card.pack(fill="x", pady=(0, 14))

        self.pax_search_var = tk.StringVar()
        tk.Label(
            search_card, text="Search by Name or PNR:", bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]
        ).pack(side="left", padx=(0, 10))
        entry = ttk.Entry(search_card, textvariable=self.pax_search_var, width=34, font=FONTS["body"])
        entry.pack(side="left", padx=(0, 10))
        entry.bind("<Return>", lambda _e: self._refresh_passengers())
        self._make_button(search_card, "Search", self._refresh_passengers, COLORS["primary"], padx=14, pady=5).pack(
            side="left", padx=(0, 8)
        )
        self._make_button(search_card, "Show All", self._reset_passenger_search, COLORS["secondary"], padx=12, pady=5).pack(
            side="left"
        )

        split = tk.Frame(frame, bg=COLORS["bg"])
        split.pack(fill="both", expand=True)
        split.grid_rowconfigure(0, weight=1)
        split.grid_rowconfigure(1, weight=1)
        split.grid_columnconfigure(0, weight=1)

        pax_card = self._make_card(split)
        pax_card.grid(row=0, column=0, sticky="nsew", pady=(0, 12))
        tk.Label(
            pax_card,
            text="Registered Passengers (Click a passenger to view bookings)",
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=FONTS["subheader"],
        ).pack(anchor="w", pady=(0, 8))
        pax_cols = [
            ("id", "Passenger ID", 95, "center"),
            ("name", "Full Name", 210, "w"),
            ("age", "Age", 70, "center"),
            ("gender", "Gender", 100, "center"),
            ("phone", "Phone Number", 140, "center"),
            ("bookings", "Total Bookings", 115, "center"),
        ]
        self.passengers_tree = self._create_treeview(pax_card, pax_cols, height=7)
        self.passengers_tree.bind("<<TreeviewSelect>>", self._on_passenger_selected)

        hist_card = self._make_card(split)
        hist_card.grid(row=1, column=0, sticky="nsew")
        self.pax_history_title = tk.StringVar(value="Selected Passenger Booking History")
        tk.Label(
            hist_card, textvariable=self.pax_history_title, bg=COLORS["card"], fg=COLORS["text"], font=FONTS["subheader"]
        ).pack(anchor="w", pady=(0, 8))
        hist_cols = [
            ("pnr", "PNR Number", 120, "center"),
            ("train", "Train", 210, "w"),
            ("route", "Route", 210, "w"),
            ("date", "Journey Date", 110, "center"),
            ("class", "Class", 90, "center"),
            ("fare", "Fare", 100, "e"),
            ("status", "Status", 100, "center"),
        ]
        self.pax_history_tree = self._create_treeview(hist_card, hist_cols, height=7)
        return frame

    def _reset_passenger_search(self) -> None:
        self.pax_search_var.set("")
        self._refresh_passengers()

    def _refresh_passengers(self) -> None:
        try:
            passengers = self.db.search_passengers(self.pax_search_var.get())
            self._clear_tree(self.passengers_tree)
            self._clear_tree(self.pax_history_tree)
            self.pax_history_title.set("Selected Passenger Booking History")

            for idx, pax in enumerate(passengers):
                tag = "even" if idx % 2 == 0 else "odd"
                self.passengers_tree.insert(
                    "",
                    "end",
                    iid=str(pax["passenger_id"]),
                    values=(
                        pax["passenger_id"],
                        pax["name"],
                        pax["age"],
                        pax["gender"],
                        pax["phone"],
                        pax["total_bookings"],
                    ),
                    tags=(tag,),
                )
            if passengers:
                first_id = str(passengers[0]["passenger_id"])
                self.passengers_tree.selection_set(first_id)
                self._load_selected_passenger_history(int(first_id), passengers[0]["name"])
        except DatabaseError as exc:
            messagebox.showerror("Error", str(exc))

    def _on_passenger_selected(self, _event) -> None:
        selected = self.passengers_tree.selection()
        if not selected:
            return
        pax_id = int(selected[0])
        values = self.passengers_tree.item(selected[0], "values")
        self._load_selected_passenger_history(pax_id, values[1])

    def _load_selected_passenger_history(self, passenger_id: int, passenger_name: str) -> None:
        try:
            self.pax_history_title.set(f"Booking History for {passenger_name}")
            bookings = self.db.get_passenger_bookings(passenger_id)
            self._clear_tree(self.pax_history_tree)
            for idx, row in enumerate(bookings):
                row_tag = "even" if idx % 2 == 0 else "odd"
                status_tag = "confirmed" if row["status"] == "Confirmed" else "cancelled"
                self.pax_history_tree.insert(
                    "",
                    "end",
                    values=(
                        row["pnr"],
                        f"{row['train_number']} - {row['train_name']}",
                        f"{row['source']} -> {row['destination']}",
                        row["journey_date"],
                        row["travel_class"],
                        self._format_currency(row["fare"]),
                        row["status"],
                    ),
                    tags=(row_tag, status_tag),
                )
        except DatabaseError as exc:
            messagebox.showerror("Error", str(exc))

    # ------------------------------------------------------------------
    # View E: Ticket Cancellation
    # ------------------------------------------------------------------
    def _build_cancel_view(self) -> tk.Frame:
        frame = tk.Frame(self.content_area, bg=COLORS["bg"])
        self._make_header(
            frame,
            "Ticket Cancellation",
            "Look up a ticket by PNR number and cancel confirmed reservations",
        )

        lookup_card = self._make_card(frame, pady=14)
        lookup_card.pack(fill="x", pady=(0, 16))

        self.cancel_pnr_var = tk.StringVar()
        tk.Label(
            lookup_card, text="Enter PNR Number:", bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]
        ).pack(side="left", padx=(0, 10))
        pnr_entry = ttk.Entry(lookup_card, textvariable=self.cancel_pnr_var, width=28, font=FONTS["body"])
        pnr_entry.pack(side="left", padx=(0, 10))
        pnr_entry.bind("<Return>", lambda _e: self._lookup_pnr_for_cancel())
        self._make_button(lookup_card, "Find Ticket", self._lookup_pnr_for_cancel, COLORS["primary"], padx=16, pady=6).pack(
            side="left", padx=(0, 8)
        )
        self._make_button(lookup_card, "Clear", self._clear_cancel_details, COLORS["secondary"], padx=14, pady=6).pack(
            side="left"
        )

        # Details Card
        details_card = self._make_card(frame, padx=24, pady=22)
        details_card.pack(fill="both", expand=True)
        details_card.grid_columnconfigure(1, weight=1)
        details_card.grid_columnconfigure(3, weight=1)

        tk.Label(
            details_card, text="Ticket Details", bg=COLORS["card"], fg=COLORS["text"], font=FONTS["subheader"]
        ).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 14))

        self.cancel_vars = {
            "pnr": tk.StringVar(value="-"),
            "status": tk.StringVar(value="-"),
            "passenger": tk.StringVar(value="-"),
            "age_gender": tk.StringVar(value="-"),
            "phone": tk.StringVar(value="-"),
            "train": tk.StringVar(value="-"),
            "route": tk.StringVar(value="-"),
            "timing": tk.StringVar(value="-"),
            "date": tk.StringVar(value="-"),
            "class_fare": tk.StringVar(value="-"),
        }

        detail_pairs = [
            ("PNR Number:", "pnr", "Booking Status:", "status"),
            ("Passenger Name:", "passenger", "Age / Gender:", "age_gender"),
            ("Phone Number:", "phone", "Journey Date:", "date"),
            ("Train Details:", "train", "Route:", "route"),
            ("Timings:", "timing", "Class & Fare:", "class_fare"),
        ]
        for row_idx, (l1, k1, l2, k2) in enumerate(detail_pairs, start=1):
            tk.Label(details_card, text=l1, bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]).grid(
                row=row_idx, column=0, sticky="w", pady=8, padx=(0, 10)
            )
            tk.Label(details_card, textvariable=self.cancel_vars[k1], bg=COLORS["card"], fg=COLORS["text"], font=FONTS["body"]).grid(
                row=row_idx, column=1, sticky="w", pady=8, padx=(0, 24)
            )
            tk.Label(details_card, text=l2, bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]).grid(
                row=row_idx, column=2, sticky="w", pady=8, padx=(0, 10)
            )
            lbl = tk.Label(
                details_card, textvariable=self.cancel_vars[k2], bg=COLORS["card"], fg=COLORS["text"], font=FONTS["body_bold"] if k2 == "status" else FONTS["body"]
            )
            lbl.grid(row=row_idx, column=3, sticky="w", pady=8)
            if k2 == "status":
                self.cancel_status_label = lbl

        self.cancel_action_btn = self._make_button(
            details_card, "Cancel This Ticket", self._confirm_cancel_ticket, COLORS["danger"], padx=20, pady=10
        )
        self.cancel_action_btn.grid(row=7, column=0, columnspan=4, sticky="w", pady=(22, 0))
        self.cancel_action_btn.configure(state="disabled")
        self.loaded_cancel_pnr: str | None = None
        return frame

    def _clear_cancel_details(self) -> None:
        self.cancel_pnr_var.set("")
        self.loaded_cancel_pnr = None
        for var in self.cancel_vars.values():
            var.set("-")
        self.cancel_status_label.configure(fg=COLORS["text"])
        self.cancel_action_btn.configure(state="disabled")

    def _lookup_pnr_for_cancel(self) -> None:
        pnr = self.cancel_pnr_var.get().strip().upper()
        if not pnr:
            messagebox.showwarning("Input Required", "Please enter a PNR number to search.")
            return
        try:
            booking = self.db.get_booking_by_pnr(pnr)
            if not booking:
                self._clear_cancel_details()
                self.cancel_pnr_var.set(pnr)
                messagebox.showinfo("Not Found", f"No booking found for PNR '{pnr}'.")
                return

            self.loaded_cancel_pnr = booking["pnr"]
            self.cancel_vars["pnr"].set(booking["pnr"])
            self.cancel_vars["status"].set(booking["status"])
            self.cancel_vars["passenger"].set(booking["passenger_name"])
            self.cancel_vars["age_gender"].set(f"{booking['age']} yrs / {booking['gender']}")
            self.cancel_vars["phone"].set(booking["phone"])
            self.cancel_vars["train"].set(f"{booking['train_number']} - {booking['train_name']}")
            self.cancel_vars["route"].set(f"{booking['source']} -> {booking['destination']}")
            self.cancel_vars["timing"].set(f"{booking['departure_time']} to {booking['arrival_time']}")
            self.cancel_vars["date"].set(booking["journey_date"])
            self.cancel_vars["class_fare"].set(f"{booking['travel_class']} | {self._format_currency(booking['fare'])}")

            if booking["status"] == "Confirmed":
                self.cancel_status_label.configure(fg=COLORS["success"])
                self.cancel_action_btn.configure(state="normal")
            else:
                self.cancel_status_label.configure(fg=COLORS["danger"])
                self.cancel_action_btn.configure(state="disabled")
        except DatabaseError as exc:
            messagebox.showerror("Error", str(exc))

    def _confirm_cancel_ticket(self) -> None:
        if not self.loaded_cancel_pnr:
            return
        if not messagebox.askyesno(
            "Confirm Cancellation",
            f"Are you sure you want to cancel ticket {self.loaded_cancel_pnr}?\n"
            "This action cannot be undone.",
        ):
            return
        try:
            result = self.db.cancel_ticket(self.loaded_cancel_pnr)
            self._lookup_pnr_for_cancel()
            messagebox.showinfo(
                "Ticket Cancelled",
                f"Ticket {result['pnr']} for {result['passenger_name']} has been cancelled.\n"
                f"1 seat has been restored to {result['train_number']} - {result['train_name']}.",
            )
        except DatabaseError as exc:
            messagebox.showerror("Cancellation Failed", str(exc))

    # ------------------------------------------------------------------
    # View F: Booking History
    # ------------------------------------------------------------------
    def _build_history_view(self) -> tk.Frame:
        frame = tk.Frame(self.content_area, bg=COLORS["bg"])
        self._make_header(
            frame,
            "Booking History",
            "Complete log of confirmed and cancelled railway reservations",
        )

        filter_card = self._make_card(frame, pady=12)
        filter_card.pack(fill="x", pady=(0, 14))

        self.history_search_var = tk.StringVar()
        self.history_status_var = tk.StringVar(value="All")

        tk.Label(
            filter_card, text="Search (PNR / Name / Train):", bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]
        ).pack(side="left", padx=(0, 8))
        entry = ttk.Entry(filter_card, textvariable=self.history_search_var, width=28, font=FONTS["body"])
        entry.pack(side="left", padx=(0, 12))
        entry.bind("<Return>", lambda _e: self._refresh_history())

        tk.Label(
            filter_card, text="Status:", bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]
        ).pack(side="left", padx=(0, 8))
        status_cb = ttk.Combobox(
            filter_card,
            textvariable=self.history_status_var,
            values=("All", "Confirmed", "Cancelled"),
            state="readonly",
            width=12,
            font=FONTS["body"],
        )
        status_cb.pack(side="left", padx=(0, 12))
        status_cb.bind("<<ComboboxSelected>>", lambda _e: self._refresh_history())

        self._make_button(filter_card, "Filter", self._refresh_history, COLORS["primary"], padx=14, pady=5).pack(
            side="left", padx=(0, 8)
        )
        self._make_button(filter_card, "Reset", self._reset_history_filter, COLORS["secondary"], padx=12, pady=5).pack(
            side="left"
        )

        table_card = self._make_card(frame)
        table_card.pack(fill="both", expand=True)
        cols = [
            ("pnr", "PNR Number", 120, "center"),
            ("passenger", "Passenger Name", 170, "w"),
            ("train", "Train Details", 250, "w"),
            ("date", "Journey Date", 110, "center"),
            ("class", "Class", 90, "center"),
            ("status", "Booking Status", 115, "center"),
            ("fare", "Ticket Fare", 115, "e"),
        ]
        self.history_tree = self._create_treeview(table_card, cols, height=15)
        return frame

    def _reset_history_filter(self) -> None:
        self.history_search_var.set("")
        self.history_status_var.set("All")
        self._refresh_history()

    def _refresh_history(self) -> None:
        try:
            rows = self.db.get_all_bookings(
                self.history_search_var.get(),
                self.history_status_var.get(),
            )
            self._clear_tree(self.history_tree)
            for idx, row in enumerate(rows):
                row_tag = "even" if idx % 2 == 0 else "odd"
                status_tag = "confirmed" if row["status"] == "Confirmed" else "cancelled"
                self.history_tree.insert(
                    "",
                    "end",
                    values=(
                        row["pnr"],
                        row["passenger_name"],
                        f"{row['train_number']} - {row['train_name']} ({row['source']} -> {row['destination']})",
                        row["journey_date"],
                        row["travel_class"],
                        row["status"],
                        self._format_currency(row["fare"]),
                    ),
                    tags=(row_tag, status_tag),
                )
        except DatabaseError as exc:
            messagebox.showerror("Error", str(exc))

    # ------------------------------------------------------------------
    # View G: Admin Section
    # ------------------------------------------------------------------
    def _build_admin_view(self) -> tk.Frame:
        frame = tk.Frame(self.content_area, bg=COLORS["bg"])
        self.admin_container = frame
        self._build_admin_login_panel(frame)
        self._build_admin_dashboard_panel(frame)
        self.admin_login_frame.tkraise()
        return frame

    def _build_admin_login_panel(self, parent: tk.Frame) -> None:
        self.admin_login_frame = tk.Frame(parent, bg=COLORS["bg"])
        self.admin_login_frame.place(relx=0, rely=0, relwidth=1, relheight=1)

        card = self._make_card(self.admin_login_frame, padx=32, pady=28)
        card.place(relx=0.5, rely=0.45, anchor="center", width=400)

        tk.Label(card, text="Admin Login", bg=COLORS["card"], fg=COLORS["text"], font=FONTS["header"]).pack(
            anchor="w"
        )
        tk.Label(
            card,
            text="Sign in to add, update, or delete trains and audit records",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=FONTS["body"],
            wraplength=330,
            justify="left",
        ).pack(anchor="w", pady=(4, 18))

        self.admin_user_var = tk.StringVar()
        self.admin_pass_var = tk.StringVar()

        tk.Label(card, text="Username", bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]).pack(anchor="w")
        ttk.Entry(card, textvariable=self.admin_user_var, font=FONTS["body"]).pack(fill="x", pady=(4, 12))

        tk.Label(card, text="Password", bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["body_bold"]).pack(anchor="w")
        pass_entry = ttk.Entry(card, textvariable=self.admin_pass_var, show="*", font=FONTS["body"])
        pass_entry.pack(fill="x", pady=(4, 16))
        pass_entry.bind("<Return>", lambda _e: self._handle_admin_login())

        self._make_button(card, "Login to Admin Panel", self._handle_admin_login, COLORS["primary"], pady=9).pack(
            fill="x"
        )
        tk.Label(
            card,
            text="Default Demo Credentials: admin / admin123",
            bg=COLORS["card"],
            fg="#64748B",
            font=FONTS["small"],
        ).pack(anchor="w", pady=(12, 0))

    def _build_admin_dashboard_panel(self, parent: tk.Frame) -> None:
        self.admin_panel_frame = tk.Frame(parent, bg=COLORS["bg"])
        self.admin_panel_frame.place(relx=0, rely=0, relwidth=1, relheight=1)

        top_bar = tk.Frame(self.admin_panel_frame, bg=COLORS["bg"])
        top_bar.pack(fill="x", pady=(0, 12))
        tk.Label(
            top_bar, text="Admin Management Console", bg=COLORS["bg"], fg=COLORS["text"], font=FONTS["header"]
        ).pack(side="left")
        self._make_button(top_bar, "Logout", self._handle_admin_logout, COLORS["danger"], padx=14, pady=6).pack(
            side="right"
        )

        notebook = ttk.Notebook(self.admin_panel_frame)
        notebook.pack(fill="both", expand=True)

        # Tab 1: Manage Trains
        trains_tab = tk.Frame(notebook, bg=COLORS["bg"], padx=6, pady=10)
        notebook.add(trains_tab, text="Manage Trains")

        form_card = self._make_card(trains_tab, padx=16, pady=14)
        form_card.pack(fill="x", pady=(0, 12))
        for c in range(4):
            form_card.grid_columnconfigure(c, weight=1)

        self.adm_num_var = tk.StringVar()
        self.adm_name_var = tk.StringVar()
        self.adm_src_var = tk.StringVar()
        self.adm_dst_var = tk.StringVar()
        self.adm_dep_var = tk.StringVar()
        self.adm_arr_var = tk.StringVar()
        self.adm_seats_var = tk.StringVar()
        self.adm_fare_var = tk.StringVar()

        admin_fields = [
            ("Train Number *", self.adm_num_var, 0, 0),
            ("Train Name *", self.adm_name_var, 0, 1),
            ("Source Station *", self.adm_src_var, 0, 2),
            ("Destination Station *", self.adm_dst_var, 0, 3),
            ("Departure (HH:MM) *", self.adm_dep_var, 2, 0),
            ("Arrival (HH:MM) *", self.adm_arr_var, 2, 1),
            ("Available Seats *", self.adm_seats_var, 2, 2),
            ("Base Fare (Rs.) *", self.adm_fare_var, 2, 3),
        ]
        for label, var, row_i, col_i in admin_fields:
            tk.Label(form_card, text=label, bg=COLORS["card"], fg=COLORS["muted"], font=FONTS["small"]).grid(
                row=row_i, column=col_i, sticky="w", padx=6
            )
            ttk.Entry(form_card, textvariable=var, font=FONTS["body"]).grid(
                row=row_i + 1, column=col_i, sticky="ew", padx=6, pady=(2, 10)
            )

        btn_bar = tk.Frame(form_card, bg=COLORS["card"])
        btn_bar.grid(row=4, column=0, columnspan=4, sticky="w", padx=6, pady=(4, 0))
        self._make_button(btn_bar, "Add Train", self._admin_add_train, COLORS["success"], padx=14, pady=6).pack(
            side="left", padx=(0, 8)
        )
        self._make_button(btn_bar, "Update Train", self._admin_update_train, COLORS["warning"], padx=14, pady=6).pack(
            side="left", padx=(0, 8)
        )
        self._make_button(btn_bar, "Delete Train", self._admin_delete_train, COLORS["danger"], padx=14, pady=6).pack(
            side="left", padx=(0, 8)
        )
        self._make_button(btn_bar, "Clear Fields", self._admin_clear_train_form, COLORS["secondary"], padx=14, pady=6).pack(
            side="left"
        )

        train_table_card = self._make_card(trains_tab)
        train_table_card.pack(fill="both", expand=True)
        train_cols = [
            ("id", "ID", 55, "center"),
            ("number", "Train No.", 85, "center"),
            ("name", "Train Name", 190, "w"),
            ("source", "Source", 130, "w"),
            ("destination", "Destination", 130, "w"),
            ("dep", "Dep.", 75, "center"),
            ("arr", "Arr.", 75, "center"),
            ("seats", "Seats", 75, "center"),
            ("fare", "Base Fare", 100, "e"),
        ]
        self.admin_trains_tree = self._create_treeview(train_table_card, train_cols, height=10)
        self.admin_trains_tree.bind("<<TreeviewSelect>>", self._on_admin_train_selected)

        # Tab 2: All Bookings
        bookings_tab = tk.Frame(notebook, bg=COLORS["bg"], padx=6, pady=10)
        notebook.add(bookings_tab, text="All Bookings")
        bk_card = self._make_card(bookings_tab)
        bk_card.pack(fill="both", expand=True)
        bk_cols = [
            ("pnr", "PNR", 115, "center"),
            ("passenger", "Passenger", 160, "w"),
            ("phone", "Phone", 110, "center"),
            ("train", "Train", 200, "w"),
            ("date", "Date", 100, "center"),
            ("class", "Class", 80, "center"),
            ("fare", "Fare", 100, "e"),
            ("status", "Status", 95, "center"),
        ]
        self.admin_bookings_tree = self._create_treeview(bk_card, bk_cols, height=14)

        # Tab 3: Passenger Records
        pax_tab = tk.Frame(notebook, bg=COLORS["bg"], padx=6, pady=10)
        notebook.add(pax_tab, text="Passenger Records")
        px_card = self._make_card(pax_tab)
        px_card.pack(fill="both", expand=True)
        px_cols = [
            ("id", "Passenger ID", 100, "center"),
            ("name", "Full Name", 220, "w"),
            ("age", "Age", 80, "center"),
            ("gender", "Gender", 110, "center"),
            ("phone", "Phone Number", 150, "center"),
            ("bookings", "Total Bookings", 130, "center"),
        ]
        self.admin_passengers_tree = self._create_treeview(px_card, px_cols, height=14)

    def _handle_admin_login(self) -> None:
        user = self.admin_user_var.get()
        pwd = self.admin_pass_var.get()
        if self.db.verify_admin(user, pwd):
            self.admin_logged_in = True
            self.admin_pass_var.set("")
            self.admin_panel_frame.tkraise()
            self._refresh_admin_data()
        else:
            messagebox.showerror("Authentication Failed", "Invalid admin username or password.")

    def _handle_admin_logout(self) -> None:
        self.admin_logged_in = False
        self.admin_user_var.set("")
        self.admin_pass_var.set("")
        self._admin_clear_train_form()
        self.admin_login_frame.tkraise()

    def _refresh_admin_data(self) -> None:
        if not self.admin_logged_in:
            self.admin_login_frame.tkraise()
            return
        self.admin_panel_frame.tkraise()
        try:
            self._clear_tree(self.admin_trains_tree)
            for idx, t in enumerate(self.db.get_all_trains()):
                tag = "even" if idx % 2 == 0 else "odd"
                self.admin_trains_tree.insert(
                    "",
                    "end",
                    iid=str(t["train_id"]),
                    values=(
                        t["train_id"],
                        t["train_number"],
                        t["train_name"],
                        t["source"],
                        t["destination"],
                        t["departure_time"],
                        t["arrival_time"],
                        t["available_seats"],
                        self._format_currency(t["fare"]),
                    ),
                    tags=(tag,),
                )

            self._clear_tree(self.admin_bookings_tree)
            for idx, b in enumerate(self.db.get_all_bookings()):
                row_tag = "even" if idx % 2 == 0 else "odd"
                status_tag = "confirmed" if b["status"] == "Confirmed" else "cancelled"
                self.admin_bookings_tree.insert(
                    "",
                    "end",
                    values=(
                        b["pnr"],
                        b["passenger_name"],
                        b["phone"],
                        f"{b['train_number']} - {b['train_name']}",
                        b["journey_date"],
                        b["travel_class"],
                        self._format_currency(b["fare"]),
                        b["status"],
                    ),
                    tags=(row_tag, status_tag),
                )

            self._clear_tree(self.admin_passengers_tree)
            for idx, p in enumerate(self.db.search_passengers("")):
                tag = "even" if idx % 2 == 0 else "odd"
                self.admin_passengers_tree.insert(
                    "",
                    "end",
                    values=(
                        p["passenger_id"],
                        p["name"],
                        p["age"],
                        p["gender"],
                        p["phone"],
                        p["total_bookings"],
                    ),
                    tags=(tag,),
                )
        except DatabaseError as exc:
            messagebox.showerror("Error", str(exc))

    def _on_admin_train_selected(self, _event) -> None:
        selected = self.admin_trains_tree.selection()
        if not selected:
            return
        train_id = int(selected[0])
        train = self.db.get_train_by_id(train_id)
        if not train:
            return
        self.selected_admin_train_id = train_id
        self.adm_num_var.set(train["train_number"])
        self.adm_name_var.set(train["train_name"])
        self.adm_src_var.set(train["source"])
        self.adm_dst_var.set(train["destination"])
        self.adm_dep_var.set(train["departure_time"])
        self.adm_arr_var.set(train["arrival_time"])
        self.adm_seats_var.set(str(train["available_seats"]))
        self.adm_fare_var.set(str(train["fare"]))

    def _admin_clear_train_form(self) -> None:
        self.selected_admin_train_id = None
        for var in (
            self.adm_num_var,
            self.adm_name_var,
            self.adm_src_var,
            self.adm_dst_var,
            self.adm_dep_var,
            self.adm_arr_var,
            self.adm_seats_var,
            self.adm_fare_var,
        ):
            var.set("")
        for item in self.admin_trains_tree.selection():
            self.admin_trains_tree.selection_remove(item)

    def _validate_admin_train_inputs(self) -> tuple[str, str, str, str, str, str, int, float] | None:
        num = self.adm_num_var.get().strip()
        name = self.adm_name_var.get().strip()
        src = self.adm_src_var.get().strip()
        dst = self.adm_dst_var.get().strip()
        dep = self.adm_dep_var.get().strip()
        arr = self.adm_arr_var.get().strip()
        seats_str = self.adm_seats_var.get().strip()
        fare_str = self.adm_fare_var.get().strip()

        if not all([num, name, src, dst, dep, arr, seats_str, fare_str]):
            messagebox.showwarning("Validation Error", "Please fill in all train fields.")
            return None

        if src.lower() == dst.lower():
            messagebox.showwarning("Validation Error", "Source and destination stations must differ.")
            return None

        for label, time_val in (("Departure", dep), ("Arrival", arr)):
            try:
                datetime.strptime(time_val, "%H:%M")
            except ValueError:
                messagebox.showwarning("Validation Error", f"{label} time must be in HH:MM 24-hour format.")
                return None

        if not seats_str.isdigit():
            messagebox.showwarning("Validation Error", "Available seats must be a non-negative integer.")
            return None

        try:
            fare = float(fare_str)
            if fare <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Validation Error", "Base fare must be a positive number.")
            return None

        return num, name, src, dst, dep, arr, int(seats_str), fare

    def _admin_add_train(self) -> None:
        parsed = self._validate_admin_train_inputs()
        if not parsed:
            return
        try:
            self.db.add_train(*parsed)
            self._admin_clear_train_form()
            self._refresh_admin_data()
            messagebox.showinfo("Success", "New train added successfully.")
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc))

    def _admin_update_train(self) -> None:
        if self.selected_admin_train_id is None:
            messagebox.showwarning("Select Train", "Please select a train from the table to update.")
            return
        parsed = self._validate_admin_train_inputs()
        if not parsed:
            return
        try:
            self.db.update_train(self.selected_admin_train_id, *parsed)
            self._admin_clear_train_form()
            self._refresh_admin_data()
            messagebox.showinfo("Success", "Train information updated successfully.")
        except DatabaseError as exc:
            messagebox.showerror("Database Error", str(exc))

    def _admin_delete_train(self) -> None:
        if self.selected_admin_train_id is None:
            messagebox.showwarning("Select Train", "Please select a train from the table to delete.")
            return
        if not messagebox.askyesno(
            "Confirm Deletion",
            "Are you sure you want to delete the selected train?",
        ):
            return
        try:
            self.db.delete_train(self.selected_admin_train_id)
            self._admin_clear_train_form()
            self._refresh_admin_data()
            messagebox.showinfo("Deleted", "Train record deleted successfully.")
        except DatabaseError as exc:
            messagebox.showerror("Cannot Delete Train", str(exc))


def main() -> None:
    root = tk.Tk()
    RailwayReservationApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
