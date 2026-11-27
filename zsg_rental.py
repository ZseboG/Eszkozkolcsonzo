import os
import re
import sqlite3
from datetime import datetime
import tkinter as tk
from tkinter import ttk


DATABASE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "devices.db")
HISTORY_LIMIT = 10


def zsg_validate_name(name, role):
    if not re.search(r"\S", name):
        raise ValueError(f"Add meg a {role} nevét.")
    if not any(character.isalpha() for character in name):
        raise ValueError(f"A {role} nevében legyen legalább egy betű.")
    return re.sub(r"\s+", " ", name).strip()


class ZsGDatabase:
    def __init__(self, db_path):
        self.connection = sqlite3.connect(db_path)
        try:
            self.connection.executescript("""
                PRAGMA foreign_keys = ON;
                CREATE TABLE IF NOT EXISTS eszkozok (
                    azonosito TEXT PRIMARY KEY NOT NULL,
                    megnevezes TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS kolcsonzesek (
                    id INTEGER PRIMARY KEY,
                    eszkoz_azonosito TEXT NOT NULL REFERENCES eszkozok(azonosito),
                    kolcsonvevo TEXT NOT NULL,
                    kiadas TEXT NOT NULL,
                    visszavevo TEXT,
                    visszavetel TEXT
                );
                CREATE UNIQUE INDEX IF NOT EXISTS nyitott_kolcsonzes
                    ON kolcsonzesek(eszkoz_azonosito) WHERE visszavetel IS NULL;
            """)
        except sqlite3.Error:
            self.close()
            raise

    def add_device(self, device_id, device_name):
        device_id = device_id.strip()
        device_name = device_name.strip()
        if not re.fullmatch(r"\S+", device_id):
            raise ValueError("Adj meg egy szóköz nélküli eszközazonosítót.")
        if not device_name:
            raise ValueError("Add meg az eszköz megnevezését.")
        try:
            with self.connection:
                self.connection.execute(
                    "INSERT INTO eszkozok VALUES (?, ?)", (device_id, device_name)
                )
        except sqlite3.IntegrityError:
            raise ValueError("Ez az eszközazonosító már szerepel.") from None

    def check_out(self, device_id, borrower):
        borrower = zsg_validate_name(borrower, "kölcsönvevő")
        checkout_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with self.connection:
                self.connection.execute("""
                    INSERT INTO kolcsonzesek (eszkoz_azonosito, kolcsonvevo, kiadas)
                    VALUES (?, ?, ?)
                """, (device_id, borrower, checkout_time))
        except sqlite3.IntegrityError:
            raise ValueError("A kiválasztott eszköz már nem adható ki.") from None

    def check_in(self, loan_id, received_by):
        received_by = zsg_validate_name(received_by, "visszavevő")
        return_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.connection:
            result = self.connection.execute("""
                UPDATE kolcsonzesek SET visszavevo = ?, visszavetel = ?
                WHERE id = ? AND visszavetel IS NULL
            """, (received_by, return_time, loan_id))
            if result.rowcount != 1:
                raise ValueError("A kiválasztott kölcsönzés már nem aktív.")

    def list_in_stock(self):
        return self.connection.execute("""
            SELECT e.azonosito, e.megnevezes
            FROM eszkozok AS e
            LEFT JOIN kolcsonzesek AS k
                ON k.eszkoz_azonosito = e.azonosito AND k.visszavetel IS NULL
            WHERE k.id IS NULL
            ORDER BY e.azonosito
        """).fetchall()

    def list_on_loan(self):
        return self.connection.execute("""
            SELECT e.azonosito, e.megnevezes, k.id, k.kolcsonvevo, k.kiadas
            FROM kolcsonzesek AS k
            JOIN eszkozok AS e ON e.azonosito = k.eszkoz_azonosito
            WHERE k.visszavetel IS NULL
            ORDER BY k.kiadas ASC, k.id ASC
        """).fetchall()

    def recent_loans(self):
        return self.connection.execute("""
            SELECT e.azonosito, e.megnevezes, k.kolcsonvevo, k.kiadas,
                   k.visszavevo, k.visszavetel
            FROM kolcsonzesek AS k
            JOIN eszkozok AS e ON e.azonosito = k.eszkoz_azonosito
            ORDER BY k.kiadas DESC, k.id DESC
            LIMIT ?
        """, (HISTORY_LIMIT,)).fetchall()

    def close(self):
        self.connection.close()


class ZsGRentalApp:
    def __init__(self, root, db_path=DATABASE_PATH):
        self.root = root
        self.database = ZsGDatabase(db_path)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        content = ttk.Frame(root, padding=12)
        content.grid(sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(3, weight=1)

        registration_panel = ttk.LabelFrame(content, text="Új eszköz felvétele", padding=8)
        registration_panel.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        registration_panel.columnconfigure(1, weight=1)
        registration_panel.columnconfigure(3, weight=2)
        ttk.Label(registration_panel, text="Azonosító").grid(row=0, column=0, sticky="w")
        self.device_id = ttk.Entry(registration_panel, width=15)
        self.device_id.grid(row=0, column=1, sticky="ew", padx=(6, 12))
        ttk.Label(registration_panel, text="Megnevezés").grid(row=0, column=2, sticky="w")
        self.device_name = ttk.Entry(registration_panel)
        self.device_name.grid(row=0, column=3, sticky="ew", padx=(6, 12))
        ttk.Button(registration_panel, text="Felvétel", command=self.register_device).grid(row=0, column=4)

        checkout_panel = ttk.LabelFrame(content, text="Kiadás", padding=8)
        checkout_panel.grid(row=1, column=0, sticky="ew", pady=(0, 6))
        checkout_panel.columnconfigure(0, weight=2)
        checkout_panel.columnconfigure(1, weight=1)
        ttk.Label(checkout_panel, text="Raktáron lévő eszköz").grid(row=0, column=0, sticky="w")
        ttk.Label(checkout_panel, text="Kölcsönvevő neve (kötelező)").grid(row=0, column=1, sticky="w")
        self.checkout_device = ttk.Combobox(checkout_panel, state="readonly")
        self.checkout_device.grid(row=1, column=0, sticky="ew", padx=(0, 12))
        self.borrower = ttk.Entry(checkout_panel)
        self.borrower.grid(row=1, column=1, sticky="ew", padx=(0, 12))
        ttk.Button(checkout_panel, text="Kiadás", command=self.check_out).grid(row=1, column=2)

        return_panel = ttk.LabelFrame(content, text="Visszavétel", padding=8)
        return_panel.grid(row=2, column=0, sticky="ew", pady=(0, 6))
        for column in range(3):
            return_panel.columnconfigure(column, weight=1)
        ttk.Label(return_panel, text="Kölcsönben lévő eszköz").grid(row=0, column=0, sticky="w")
        ttk.Label(return_panel, text="Kölcsönvevő").grid(row=0, column=1, sticky="w")
        ttk.Label(return_panel, text="Visszavevő neve (kötelező)").grid(row=0, column=2, sticky="w")
        self.return_device = ttk.Combobox(return_panel, state="readonly")
        self.return_device.grid(row=1, column=0, sticky="ew", padx=(0, 12))
        self.active_borrower = ttk.Combobox(return_panel, state="readonly")
        self.active_borrower.grid(row=1, column=1, sticky="ew", padx=(0, 12))
        self.received_by = ttk.Entry(return_panel)
        self.received_by.grid(row=1, column=2, sticky="ew", padx=(0, 12))
        ttk.Button(return_panel, text="Visszavétel", command=self.check_in).grid(row=1, column=3)
        self.return_device.bind("<<ComboboxSelected>>", self.on_device_selected)
        self.active_borrower.bind("<<ComboboxSelected>>", self.on_borrower_selected)

        history_panel = ttk.Frame(content, padding=8)
        history_panel.grid(row=3, column=0, sticky="nsew", pady=(0, 6))
        history_panel.columnconfigure(0, weight=1)
        history_panel.rowconfigure(1, weight=1)
        history_header = ttk.Frame(history_panel)
        history_header.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        ttk.Label(history_header, text=f"Kölcsönzési előzmények (utolsó {HISTORY_LIMIT})").pack(side="left")
        ttk.Button(history_header, text="Kiadott eszközök", command=self.show_checked_out_devices).pack(side="right")

        history_body = ttk.Frame(history_panel)
        history_body.grid(row=1, column=0, sticky="nsew")
        self.history_table = self.create_table(
            history_body,
            (
                ("device", "Eszköz", 190),
                ("borrower", "Kölcsönvevő", 135),
                ("checkout_time", "Kiadás időpontja", 150),
                ("received_by", "Visszavevő", 135),
                ("status", "Állapot", 240),
            ),
            HISTORY_LIMIT,
        )

        self.status_label = ttk.Label(content)
        self.status_label.grid(row=4, column=0, sticky="w")
        self.refresh()
        self.root.update_idletasks()
        available_height = max(1, self.root.winfo_screenheight() - 100)
        if self.root.winfo_reqheight() > available_height:
            self.root.geometry(f"{self.root.winfo_reqwidth()}x{available_height}")

    def create_table(self, parent, columns, height):
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)
        column_ids = tuple(column[0] for column in columns)
        table = ttk.Treeview(parent, columns=column_ids, show="headings", height=height)
        for column, heading, width in columns:
            table.heading(column, text=heading)
            table.column(column, width=width)
        table.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=table.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        table.configure(yscrollcommand=scrollbar.set)
        return table

    def show_checked_out_devices(self):
        try:
            loans = self.database.list_on_loan()
        except sqlite3.Error:
            self.status_label.configure(text="A kiadott eszközök lekérdezése nem sikerült.")
            return

        window = tk.Toplevel(self.root)
        window.title("Kiadott eszközök")
        window.transient(self.root)
        window.columnconfigure(0, weight=1)
        window.rowconfigure(0, weight=1)
        content = ttk.Frame(window, padding=12)
        content.grid(sticky="nsew")
        table = self.create_table(
            content,
            (
                ("device", "Eszköz", 240),
                ("borrower", "Kölcsönvevő", 170),
                ("checkout_time", "Kiadás időpontja", 160),
            ),
            max(1, min(12, len(loans))),
        )
        for device_id, device_name, _, borrower, checkout_time in loans:
            table.insert("", "end", values=(f"{device_id} – {device_name}", borrower, checkout_time))

        footer = ttk.Frame(content)
        footer.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        summary = f"Kiadott eszközök száma: {len(loans)}" if loans else "Jelenleg nincs kiadott eszköz."
        ttk.Label(footer, text=summary).pack(side="left")
        ttk.Button(footer, text="Bezárás", command=window.destroy).pack(side="right")
        window.update_idletasks()
        window.grab_set()

    def refresh(self):
        self.available_devices = {
            f"{device_id} – {device_name}": device_id
            for device_id, device_name in self.database.list_in_stock()
        }
        self.active_loans = {
            f"{device_id} – {device_name}": (loan_id, borrower)
            for device_id, device_name, loan_id, borrower, _ in sorted(self.database.list_on_loan())
        }
        names = sorted({name for _, name in self.active_loans.values()}, key=str.casefold)
        self.checkout_device.configure(values=tuple(self.available_devices))
        self.return_device.configure(values=tuple(self.active_loans))
        self.active_borrower.configure(values=tuple(names))
        self.checkout_device.set("")
        self.return_device.set("")
        self.active_borrower.set("")

        for row in self.history_table.get_children():
            self.history_table.delete(row)
        for device_id, name, borrower, checkout_time, received_by, return_time in self.database.recent_loans():
            self.history_table.insert("", "end", values=(
                f"{device_id} – {name}", borrower, checkout_time, received_by or "—",
                f"Visszavéve · {return_time}" if return_time else "Kiadva"
            ))

    def on_device_selected(self, _event):
        _, borrower = self.active_loans[self.return_device.get()]
        self.active_borrower.set(borrower)

    def on_borrower_selected(self, _event):
        selected_name = self.active_borrower.get()
        devices = tuple(
            device for device, (_, name) in self.active_loans.items()
            if name == selected_name
        )
        self.return_device.configure(values=devices)
        self.return_device.set(devices[0] if len(devices) == 1 else "")

    def register_device(self):
        try:
            self.database.add_device(self.device_id.get(), self.device_name.get())
        except ValueError as error:
            self.status_label.configure(text=str(error))
        except sqlite3.Error:
            self.status_label.configure(text="Az eszköz felvétele nem sikerült.")
        else:
            self.device_id.delete(0, "end")
            self.device_name.delete(0, "end")
            self.refresh()
            self.status_label.configure(text="Az eszköz felvéve.")

    def check_out(self):
        device_id = self.available_devices.get(self.checkout_device.get())
        if device_id is None:
            self.status_label.configure(text="Válassz ki egy raktáron lévő eszközt.")
            return
        try:
            self.database.check_out(device_id, self.borrower.get())
        except ValueError as error:
            self.status_label.configure(text=str(error))
        except sqlite3.Error:
            self.status_label.configure(text="A kiadás mentése nem sikerült.")
        else:
            self.borrower.delete(0, "end")
            self.refresh()
            self.status_label.configure(text="A kiadás rögzítve.")

    def check_in(self):
        loan = self.active_loans.get(self.return_device.get())
        if loan is None:
            self.status_label.configure(text="Válassz ki egy kölcsönben lévő eszközt.")
            return
        try:
            self.database.check_in(loan[0], self.received_by.get())
        except ValueError as error:
            self.status_label.configure(text=str(error))
        except sqlite3.Error:
            self.status_label.configure(text="A visszavétel mentése nem sikerült.")
        else:
            self.received_by.delete(0, "end")
            self.refresh()
            self.status_label.configure(text="A visszavétel rögzítve.")

    def close(self):
        self.database.close()
        self.root.destroy()
