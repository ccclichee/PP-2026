import csv
import os
import sqlite3
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

DB_PATH = "autobaza.db"


class Database:
    def __init__(self, path: str = DB_PATH):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.init_schema()
        self.seed_data()

    def init_schema(self):
        cur = self.conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS vehicles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plate_number TEXT NOT NULL UNIQUE,
                model TEXT NOT NULL,
                vehicle_type TEXT NOT NULL, -- 'passenger' / 'cargo'
                capacity TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Исправен'
            );

            CREATE TABLE IF NOT EXISTS drivers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                license_category TEXT NOT NULL,
                experience_years INTEGER NOT NULL,
                phone TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                client_type TEXT NOT NULL, -- 'Физ. лицо' / 'Юр. лицо'
                phone TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS regular_trips (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trip_date TEXT NOT NULL,
                route_name TEXT NOT NULL,
                scope TEXT NOT NULL, -- 'Город' / 'Межгород'
                cargo_or_pax TEXT NOT NULL, -- 'Пассажиры' / 'Груз'
                volume INTEGER NOT NULL,
                amount REAL NOT NULL,
                paid_on_service INTEGER NOT NULL DEFAULT 1,
                vehicle_id INTEGER,
                driver_id INTEGER,
                FOREIGN KEY (vehicle_id) REFERENCES vehicles(id),
                FOREIGN KEY (driver_id) REFERENCES drivers(id)
            );

            CREATE TABLE IF NOT EXISTS requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                client_id INTEGER NOT NULL,
                service_type TEXT NOT NULL, -- 'Пассажирская' / 'Грузовая'
                scope TEXT NOT NULL, -- 'Город' / 'Межгород'
                origin TEXT NOT NULL,
                destination TEXT NOT NULL,
                volume INTEGER NOT NULL,
                amount REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'На рассмотрении', -- 'На рассмотрении' / 'Одобрена' / 'Отклонена'
                reject_reason TEXT DEFAULT '',
                FOREIGN KEY (client_id) REFERENCES clients(id)
            );

            CREATE TABLE IF NOT EXISTS intercity_routes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trip_date TEXT NOT NULL,
                origin TEXT NOT NULL,
                waypoints TEXT NOT NULL,
                destination TEXT NOT NULL,
                distance_km REAL NOT NULL,
                vehicle_id INTEGER,
                driver_id INTEGER,
                dispatcher_note TEXT DEFAULT '',
                FOREIGN KEY (vehicle_id) REFERENCES vehicles(id),
                FOREIGN KEY (driver_id) REFERENCES drivers(id)
            );
            """
        )
        self.conn.commit()

    def seed_data(self):
        cur = self.conn.cursor()
        if cur.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 0:
            cur.executemany(
                "INSERT INTO vehicles (plate_number, model, vehicle_type, capacity, status) VALUES (?, ?, ?, ?, ?)",
                [
                    ("А123ВС55", "ПАЗ-3205", "passenger", "28 мест", "Исправен"),
                    ("К456МН55", "КАМАЗ-65115", "cargo", "15 т", "Исправен"),
                    ("О789РТ55", "Газель Next", "passenger", "16 мест", "На ТО"),
                ],
            )

        if cur.execute("SELECT COUNT(*) FROM drivers").fetchone()[0] == 0:
            cur.executemany(
                "INSERT INTO drivers (full_name, license_category, experience_years, phone) VALUES (?, ?, ?, ?)",
                [
                    ("Иванов Сергей Петрович", "D", 9, "+7-900-111-22-33"),
                    ("Смирнов Алексей Викторович", "CE", 12, "+7-900-222-33-44"),
                    ("Кузнецов Дмитрий Олегович", "D, C", 5, "+7-900-333-44-55"),
                ],
            )

        if cur.execute("SELECT COUNT(*) FROM clients").fetchone()[0] == 0:
            cur.executemany(
                "INSERT INTO clients (name, client_type, phone) VALUES (?, ?, ?)",
                [
                    ("ООО «СибТрейд»", "Юр. лицо", "+7-3812-55-01-01"),
                    ("АО «ИртышСтрой»", "Юр. лицо", "+7-3812-55-02-02"),
                    ("Орлова Мария Ивановна", "Физ. лицо", "+7-908-444-55-66"),
                ],
            )

        if cur.execute("SELECT COUNT(*) FROM regular_trips").fetchone()[0] == 0:
            today = datetime.now().strftime("%Y-%m-%d")
            cur.executemany(
                """INSERT INTO regular_trips
                   (trip_date, route_name, scope, cargo_or_pax, volume, amount, paid_on_service, vehicle_id, driver_id)
                   VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)""",
                [
                    (today, "Омск — Калачинск (№501)", "Межгород", "Пассажиры", 24, 14400.0, 1, 1),
                    (today, "Ж/Д Вокзал — Аэропорт (№64)", "Город", "Пассажиры", 19, 2850.0, 1, 3),
                ],
            )

        if cur.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 0:
            now = datetime.now().strftime("%Y-%m-%d %H:%M")
            cur.executemany(
                """INSERT INTO requests
                   (created_at, client_id, service_type, scope, origin, destination, volume, amount, status, reject_reason)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    (now, 1, "Грузовая", "Межгород", "Омск", "Новосибирск", 12, 48000.0, "На рассмотрении", ""),
                    (now, 3, "Пассажирская", "Город", "ул. Ленина, 10", "ДК им. Малунцева", 14, 6500.0, "Одобрена", ""),
                ],
            )

        if cur.execute("SELECT COUNT(*) FROM intercity_routes").fetchone()[0] == 0:
            today = datetime.now().strftime("%Y-%m-%d")
            cur.executemany(
                """INSERT INTO intercity_routes
                   (trip_date, origin, waypoints, destination, distance_km, vehicle_id, driver_id, dispatcher_note)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    (today, "Омск", "Кормиловка -> Татарск", "Новосибирск", 652.0, 2, 2, "Контроль путевого листа"),
                    (today, "Омск", "Петровка", "Тара", 304.0, 1, 1, "Регулярный рейс"),
                ],
            )
        self.conn.commit()


class AutobazaApp(tk.Tk):
    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self.title("ИС «Автобаза» — учёт перевозок, заявок и отчётность")
        self.geometry("1120x680")
        self.minsize(960, 560)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=8)

        self.tab_regular = ttk.Frame(self.notebook)
        self.tab_requests = ttk.Frame(self.notebook)
        self.tab_routes = ttk.Frame(self.notebook)
        self.tab_dicts = ttk.Frame(self.notebook)
        self.tab_reports = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_regular, text="Регулярные рейсы")
        self.notebook.add(self.tab_requests, text="Заявки клиентов")
        self.notebook.add(self.tab_routes, text="Междугородние маршруты")
        self.notebook.add(self.tab_dicts, text="Справочники")
        self.notebook.add(self.tab_reports, text="Налоги и госстатистика")

        self.build_regular_tab()
        self.build_requests_tab()
        self.build_routes_tab()
        self.build_dicts_tab()
        self.build_reports_tab()

        self.refresh_all()

    def refresh_all(self):
        self.load_regular_trips()
        self.load_requests()
        self.load_routes()
        self.load_dicts()
        self.calculate_reports()

    # --- 1. Регулярные рейсы ---
    def build_regular_tab(self):
        form = ttk.LabelFrame(self.tab_regular, text="Регистрация регулярного рейса (оплата в момент оказания)")
        form.pack(fill="x", padx=8, pady=6)

        self.reg_route = tk.StringVar()
        self.reg_scope = tk.StringVar(value="Межгород")
        self.reg_type = tk.StringVar(value="Пассажиры")
        self.reg_volume = tk.StringVar(value="20")
        self.reg_amount = tk.StringVar(value="10000")

        ttk.Label(form, text="Маршрут:").grid(row=0, column=0, padx=4, pady=4, sticky="e")
        ttk.Entry(form, textvariable=self.reg_route, width=28).grid(row=0, column=1, padx=4, pady=4)

        ttk.Label(form, text="Зона:").grid(row=0, column=2, padx=4, pady=4, sticky="e")
        ttk.Combobox(form, textvariable=self.reg_scope, values=["Город", "Межгород"], width=12, state="readonly").grid(
            row=0, column=3, padx=4, pady=4
        )

        ttk.Label(form, text="Тип:").grid(row=0, column=4, padx=4, pady=4, sticky="e")
        ttk.Combobox(form, textvariable=self.reg_type, values=["Пассажиры", "Груз"], width=12, state="readonly").grid(
            row=0, column=5, padx=4, pady=4
        )

        ttk.Label(form, text="Кол-во / тонн:").grid(row=1, column=0, padx=4, pady=4, sticky="e")
        ttk.Entry(form, textvariable=self.reg_volume, width=12).grid(row=1, column=1, padx=4, pady=4, sticky="w")

        ttk.Label(form, text="Сумма (руб.):").grid(row=1, column=2, padx=4, pady=4, sticky="e")
        ttk.Entry(form, textvariable=self.reg_amount, width=12).grid(row=1, column=3, padx=4, pady=4, sticky="w")

        ttk.Button(form, text="Добавить и принять оплату", command=self.add_regular_trip).grid(
            row=1, column=5, padx=6, pady=4
        )

        cols = ("id", "date", "route", "scope", "type", "volume", "amount", "paid")
        self.reg_tree = ttk.Treeview(self.tab_regular, columns=cols, show="headings", height=18)
        headers = {
            "id": "ID",
            "date": "Дата",
            "route": "Маршрут",
            "scope": "Зона",
            "type": "Тип",
            "volume": "Объём",
            "amount": "Сумма, ₽",
            "paid": "Оплата",
        }
        for c in cols:
            self.reg_tree.heading(c, text=headers[c])
            self.reg_tree.column(c, width=120 if c != "route" else 260, anchor="center")
        self.reg_tree.pack(fill="both", expand=True, padx=8, pady=6)

    def add_regular_trip(self):
        route = self.reg_route.get().strip()
        if not route:
            messagebox.showwarning("Внимание", "Укажите название маршрута.")
            return
        try:
            vol = int(self.reg_volume.get())
            amt = float(self.reg_amount.get())
        except ValueError:
            messagebox.showerror("Ошибка", "Объём и сумма должны быть числами.")
            return

        today = datetime.now().strftime("%Y-%m-%d")
        self.db.conn.execute(
            """INSERT INTO regular_trips
               (trip_date, route_name, scope, cargo_or_pax, volume, amount, paid_on_service, vehicle_id, driver_id)
               VALUES (?, ?, ?, ?, ?, ?, 1, 1, 1)""",
            (today, route, self.reg_scope.get(), self.reg_type.get(), vol, amt),
        )
        self.db.conn.commit()
        self.reg_route.set("")
        self.refresh_all()

    def load_regular_trips(self):
        for row in self.reg_tree.get_children():
            self.reg_tree.delete(row)
        rows = self.db.conn.execute("SELECT * FROM regular_trips ORDER BY id DESC").fetchall()
        for r in rows:
            paid = "Оплачено при оказании" if r["paid_on_service"] else "Не оплачено"
            self.reg_tree.insert(
                "",
                "end",
                values=(r["id"], r["trip_date"], r["route_name"], r["scope"], r["cargo_or_pax"], r["volume"], f"{r['amount']:.2f}", paid),
            )

    # --- 2. Заявки клиентов ---
    def build_requests_tab(self):
        form = ttk.LabelFrame(self.tab_requests, text="Новая заявка на перевозку")
        form.pack(fill="x", padx=8, pady=6)

        self.req_client_id = tk.StringVar(value="1")
        self.req_type = tk.StringVar(value="Грузовая")
        self.req_scope = tk.StringVar(value="Межгород")
        self.req_origin = tk.StringVar(value="Омск")
        self.req_dest = tk.StringVar(value="Тюмень")
        self.req_vol = tk.StringVar(value="10")
        self.req_amt = tk.StringVar(value="35000")

        ttk.Label(form, text="ID клиента:").grid(row=0, column=0, padx=4, pady=4, sticky="e")
        ttk.Entry(form, textvariable=self.req_client_id, width=8).grid(row=0, column=1, padx=4, pady=4, sticky="w")

        ttk.Label(form, text="Тип:").grid(row=0, column=2, padx=4, pady=4, sticky="e")
        ttk.Combobox(form, textvariable=self.req_type, values=["Грузовая", "Пассажирская"], width=14, state="readonly").grid(
            row=0, column=3, padx=4, pady=4
        )

        ttk.Label(form, text="Зона:").grid(row=0, column=4, padx=4, pady=4, sticky="e")
        ttk.Combobox(form, textvariable=self.req_scope, values=["Город", "Межгород"], width=12, state="readonly").grid(
            row=0, column=5, padx=4, pady=4
        )

        ttk.Label(form, text="Откуда:").grid(row=1, column=0, padx=4, pady=4, sticky="e")
        ttk.Entry(form, textvariable=self.req_origin, width=18).grid(row=1, column=1, padx=4, pady=4)

        ttk.Label(form, text="Куда:").grid(row=1, column=2, padx=4, pady=4, sticky="e")
        ttk.Entry(form, textvariable=self.req_dest, width=18).grid(row=1, column=3, padx=4, pady=4)

        ttk.Label(form, text="Сумма, ₽:").grid(row=1, column=4, padx=4, pady=4, sticky="e")
        ttk.Entry(form, textvariable=self.req_amt, width=12).grid(row=1, column=5, padx=4, pady=4)

        ttk.Button(form, text="Создать заявку", command=self.add_request).grid(row=1, column=6, padx=6, pady=4)

        actions = ttk.Frame(self.tab_requests)
        actions.pack(fill="x", padx=8, pady=4)
        self.reject_reason_var = tk.StringVar(value="Нет свободного ТС на дату")
        ttk.Button(actions, text="Одобрить заявку", command=lambda: self.decide_request("Одобрена")).pack(side="left", padx=4)
        ttk.Button(actions, text="Отклонить заявку", command=lambda: self.decide_request("Отклонена")).pack(side="left", padx=4)
        ttk.Label(actions, text="Причина отклонения:").pack(side="left", padx=(12, 4))
        ttk.Entry(actions, textvariable=self.reject_reason_var, width=36).pack(side="left", padx=4)

        cols = ("id", "created", "client", "type", "scope", "route", "amount", "status", "reason")
        self.req_tree = ttk.Treeview(self.tab_requests, columns=cols, show="headings", height=17)
        titles = {
            "id": "ID",
            "created": "Создана",
            "client": "Клиент",
            "type": "Тип",
            "scope": "Зона",
            "route": "Маршрут",
            "amount": "Сумма, ₽",
            "status": "Статус",
            "reason": "Причина отказа",
        }
        for c in cols:
            self.req_tree.heading(c, text=titles[c])
            self.req_tree.column(c, width=115 if c != "route" else 200, anchor="center")
        self.req_tree.pack(fill="both", expand=True, padx=8, pady=6)

    def add_request(self):
        try:
            cid = int(self.req_client_id.get())
            vol = int(self.req_vol.get())
            amt = float(self.req_amt.get())
        except ValueError:
            messagebox.showerror("Ошибка", "Проверьте числовые поля.")
            return
        client_exists = self.db.conn.execute("SELECT id FROM clients WHERE id = ?", (cid,)).fetchone()
        if not client_exists:
            messagebox.showerror("Ошибка", f"Клиент с ID={cid} не найден.")
            return

        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.db.conn.execute(
            """INSERT INTO requests
               (created_at, client_id, service_type, scope, origin, destination, volume, amount, status, reject_reason)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'На рассмотрении', '')""",
            (now, cid, self.req_type.get(), self.req_scope.get(), self.req_origin.get().strip(), self.req_dest.get().strip(), vol, amt),
        )
        self.db.conn.commit()
        self.refresh_all()

    def decide_request(self, status: str):
        selected = self.req_tree.selection()
        if not selected:
            messagebox.showwarning("Внимание", "Выберите заявку в таблице.")
            return
        req_id = self.req_tree.item(selected[0])["values"][0]
        reason = self.reject_reason_var.get().strip() if status == "Отклонена" else ""
        self.db.conn.execute(
            "UPDATE requests SET status = ?, reject_reason = ? WHERE id = ?",
            (status, reason, req_id),
        )
        self.db.conn.commit()
        self.refresh_all()

    def load_requests(self):
        for row in self.req_tree.get_children():
            self.req_tree.delete(row)
        rows = self.db.conn.execute(
            """SELECT r.*, c.name AS client_name
               FROM requests r
               LEFT JOIN clients c ON r.client_id = c.id
               ORDER BY r.id DESC"""
        ).fetchall()
        for r in rows:
            route = f"{r['origin']} -> {r['destination']}"
            self.req_tree.insert(
                "",
                "end",
                values=(
                    r["id"],
                    r["created_at"],
                    r["client_name"] or f"ID {r['client_id']}",
                    r["service_type"],
                    r["scope"],
                    route,
                    f"{r['amount']:.2f}",
                    r["status"],
                    r["reject_reason"],
                ),
            )

    # --- 3. Междугородние маршруты ---
    def build_routes_tab(self):
        form = ttk.LabelFrame(self.tab_routes, text="Фиксация маршрута междугороднего рейса (диспетчерская)")
        form.pack(fill="x", padx=8, pady=6)

        self.rt_origin = tk.StringVar()
        self.rt_waypoints = tk.StringVar()
        self.rt_dest = tk.StringVar()
        self.rt_dist = tk.StringVar(value="350")
        self.rt_note = tk.StringVar(value="Маршрут утверждён")

        ttk.Label(form, text="Откуда:").grid(row=0, column=0, padx=4, pady=4, sticky="e")
        ttk.Entry(form, textvariable=self.rt_origin, width=18).grid(row=0, column=1, padx=4, pady=4)

        ttk.Label(form, text="Промежуточные точки:").grid(row=0, column=2, padx=4, pady=4, sticky="e")
        ttk.Entry(form, textvariable=self.rt_waypoints, width=26).grid(row=0, column=3, padx=4, pady=4)

        ttk.Label(form, text="Куда:").grid(row=0, column=4, padx=4, pady=4, sticky="e")
        ttk.Entry(form, textvariable=self.rt_dest, width=18).grid(row=0, column=5, padx=4, pady=4)

        ttk.Label(form, text="Км:").grid(row=1, column=0, padx=4, pady=4, sticky="e")
        ttk.Entry(form, textvariable=self.rt_dist, width=10).grid(row=1, column=1, padx=4, pady=4, sticky="w")

        ttk.Label(form, text="Примечание:").grid(row=1, column=2, padx=4, pady=4, sticky="e")
        ttk.Entry(form, textvariable=self.rt_note, width=26).grid(row=1, column=3, padx=4, pady=4)

        ttk.Button(form, text="Зафиксировать маршрут", command=self.add_route).grid(row=1, column=5, padx=6, pady=4)

        cols = ("id", "date", "origin", "waypoints", "dest", "dist", "note")
        self.rt_tree = ttk.Treeview(self.tab_routes, columns=cols, show="headings", height=18)
        titles = {
            "id": "ID",
            "date": "Дата",
            "origin": "Отправление",
            "waypoints": "Промежуточные пункты",
            "dest": "Назначение",
            "dist": "Км",
            "note": "Отметка диспетчера",
        }
        for c in cols:
            self.rt_tree.heading(c, text=titles[c])
            self.rt_tree.column(c, width=130 if c != "waypoints" else 260, anchor="center")
        self.rt_tree.pack(fill="both", expand=True, padx=8, pady=6)

    def add_route(self):
        if not self.rt_origin.get().strip() or not self.rt_dest.get().strip():
            messagebox.showwarning("Внимание", "Укажите пункты отправления и назначения.")
            return
        try:
            dist = float(self.rt_dist.get())
        except ValueError:
            messagebox.showerror("Ошибка", "Километраж должен быть числом.")
            return
        today = datetime.now().strftime("%Y-%m-%d")
        self.db.conn.execute(
            """INSERT INTO intercity_routes
               (trip_date, origin, waypoints, destination, distance_km, vehicle_id, driver_id, dispatcher_note)
               VALUES (?, ?, ?, ?, ?, 1, 1, ?)""",
            (
                today,
                self.rt_origin.get().strip(),
                self.rt_waypoints.get().strip() or "Без остановок",
                self.rt_dest.get().strip(),
                dist,
                self.rt_note.get().strip(),
            ),
        )
        self.db.conn.commit()
        self.rt_origin.set("")
        self.rt_waypoints.set("")
        self.rt_dest.set("")
        self.refresh_all()

    def load_routes(self):
        for row in self.rt_tree.get_children():
            self.rt_tree.delete(row)
        rows = self.db.conn.execute("SELECT * FROM intercity_routes ORDER BY id DESC").fetchall()
        for r in rows:
            self.rt_tree.insert(
                "",
                "end",
                values=(r["id"], r["trip_date"], r["origin"], r["waypoints"], r["destination"], r["distance_km"], r["dispatcher_note"]),
            )

    # --- 4. Справочники ---
    def build_dicts_tab(self):
        pane = ttk.PanedWindow(self.tab_dicts, orient="vertical")
        pane.pack(fill="both", expand=True, padx=8, pady=6)

        self.veh_tree = ttk.Treeview(pane, columns=("id", "plate", "model", "type", "cap", "status"), show="headings", height=6)
        for col, title in [("id", "ID"), ("plate", "Госномер"), ("model", "Марка"), ("type", "Тип"), ("cap", "Вместимость"), ("status", "Статус")]:
            self.veh_tree.heading(col, text=title)
            self.veh_tree.column(col, width=140, anchor="center")

        self.cli_tree = ttk.Treeview(pane, columns=("id", "name", "type", "phone"), show="headings", height=6)
        for col, title in [("id", "ID"), ("name", "Клиент"), ("type", "Тип"), ("phone", "Телефон")]:
            self.cli_tree.heading(col, text=title)
            self.cli_tree.column(col, width=220, anchor="center")

        pane.add(self.veh_tree)
        pane.add(self.cli_tree)

    def load_dicts(self):
        for tree in (self.veh_tree, self.cli_tree):
            for r in tree.get_children():
                tree.delete(r)
        for v in self.db.conn.execute("SELECT * FROM vehicles"):
            self.veh_tree.insert("", "end", values=(v["id"], v["plate_number"], v["model"], v["vehicle_type"], v["capacity"], v["status"]))
        for c in self.db.conn.execute("SELECT * FROM clients"):
            self.cli_tree.insert("", "end", values=(c["id"], c["name"], c["client_type"], c["phone"]))

    # --- 5. Налоги и госстатистика ---
    def build_reports_tab(self):
        top = ttk.LabelFrame(self.tab_reports, text="Параметры расчёта и выгрузки")
        top.pack(fill="x", padx=8, pady=6)

        self.tax_rate_var = tk.StringVar(value="6.0")
        ttk.Label(top, text="Ставка налога (% от выручки):").pack(side="left", padx=6, pady=6)
        ttk.Entry(top, textvariable=self.tax_rate_var, width=8).pack(side="left", padx=4)
        ttk.Button(top, text="Пересчитать", command=self.calculate_reports).pack(side="left", padx=6)
        ttk.Button(top, text="Экспорт отчёта в CSV", command=self.export_csv).pack(side="right", padx=8)

        self.report_text = tk.Text(self.tab_reports, height=24, font=("Consolas", 11))
        self.report_text.pack(fill="both", expand=True, padx=8, pady=6)

    def get_summary_metrics(self):
        try:
            tax_rate = float(self.tax_rate_var.get())
        except ValueError:
            tax_rate = 6.0

        reg_rev = self.db.conn.execute("SELECT COALESCE(SUM(amount), 0) FROM regular_trips").fetchone()[0]
        app_rev = self.db.conn.execute("SELECT COALESCE(SUM(amount), 0) FROM requests WHERE status = 'Одобрена'").fetchone()[0]
        total_rev = reg_rev + app_rev
        tax_due = total_rev * (tax_rate / 100.0)

        reg_count = self.db.conn.execute("SELECT COUNT(*) FROM regular_trips").fetchone()[0]
        pax_total = self.db.conn.execute(
            "SELECT COALESCE(SUM(volume), 0) FROM regular_trips WHERE cargo_or_pax = 'Пассажиры'"
        ).fetchone()[0]
        cargo_total = self.db.conn.execute(
            "SELECT COALESCE(SUM(volume), 0) FROM regular_trips WHERE cargo_or_pax = 'Груз'"
        ).fetchone()[0]
        km_total = self.db.conn.execute("SELECT COALESCE(SUM(distance_km), 0) FROM intercity_routes").fetchone()[0]

        req_total = self.db.conn.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
        req_rejected = self.db.conn.execute("SELECT COUNT(*) FROM requests WHERE status = 'Отклонена'").fetchone()[0]

        return {
            "tax_rate": tax_rate,
            "reg_rev": reg_rev,
            "app_rev": app_rev,
            "total_rev": total_rev,
            "tax_due": tax_due,
            "reg_count": reg_count,
            "pax_total": pax_total,
            "cargo_total": cargo_total,
            "km_total": km_total,
            "req_total": req_total,
            "req_rejected": req_rejected,
        }

    def calculate_reports(self):
        m = self.get_summary_metrics()
        lines = [
            "=== НАЛОГОВЫЕ ОТЧИСЛЕНИЯ ===",
            f"Выручка по регулярным рейсам (оплачено при оказании): {m['reg_rev']:.2f} ₽",
            f"Выручка по одобренным заявкам:                      {m['app_rev']:.2f} ₽",
            f"Совокупная выручка:                                 {m['total_rev']:.2f} ₽",
            f"Ставка налога:                                      {m['tax_rate']:.2f}%",
            f"К перечислению в налоговые органы:                  {m['tax_due']:.2f} ₽",
            "",
            "=== ОТЧЁТНОСТЬ В ОРГАНЫ ГОСУДАРСТВЕННОЙ СТАТИСТИКИ ===",
            f"Количество зафиксированных регулярных рейсов:        {m['reg_count']}",
            f"Перевезено пассажиров (по регулярным рейсам):        {m['pax_total']}",
            f"Перевезено грузов (т, по регулярным рейсам):         {m['cargo_total']}",
            f"Суммарный междугородний пробег (км):                {m['km_total']:.1f}",
            f"Всего заявок / отклонено диспетчером:               {m['req_total']} / {m['req_rejected']}",
        ]
        self.report_text.delete("1.0", "end")
        self.report_text.insert("1.0", "\n".join(lines))

    def export_csv(self):
        m = self.get_summary_metrics()
        filename = f"report_autobaza_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with open(filename, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["Показатель", "Значение"])
            for k, v in m.items():
                writer.writerow([k, v])
        messagebox.showinfo("Экспорт завершён", f"Файл сохранён:\n{os.path.abspath(filename)}")


if __name__ == "__main__":
    database = Database()
    app = AutobazaApp(database)
    app.mainloop()
