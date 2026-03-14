import tkinter as tk
from datetime import date, datetime
from tkinter import messagebox, ttk

from . import database as db


def qi(name):
    return f"`{name}`"


def format_value(value):
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    return str(value)


def tree_sort_key(value):
    if value is None:
        return (2, "")
    text = str(value)
    try:
        return (0, float(text))
    except ValueError:
        return (1, text.lower())


class CrudTab(ttk.Frame):
    def __init__(
        self,
        master,
        table_name,
        columns,
        pk_columns,
        required_columns=None,
        auto_increment_columns=None,
        fk_lookups=None,
    ):
        super().__init__(master)
        self.table_name = table_name
        self.columns = columns
        self.pk_columns = pk_columns
        self.required_columns = set(required_columns or [])
        self.auto_increment_columns = set(auto_increment_columns or [])
        self.fk_lookups = fk_lookups or {}

        self.inputs = {}
        self.fk_id_by_display = {}
        self.fk_display_by_id = {}
        self.sort_column = None
        self.sort_descending = False
        self.filter_column_var = tk.StringVar(value="All")
        self.filter_value_var = tk.StringVar()

        self._build_ui()
        self.refresh()

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        form_frame = ttk.LabelFrame(self, text=f"{self.table_name} Form")
        form_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=8)
        form_frame.columnconfigure(1, weight=1)
        form_frame.columnconfigure(3, weight=1)

        for idx, column in enumerate(self.columns):
            row = idx // 2
            col_offset = (idx % 2) * 2
            label = ttk.Label(form_frame, text=column)
            label.grid(row=row, column=col_offset, sticky="w", padx=6, pady=4)

            if column in self.fk_lookups:
                widget = ttk.Combobox(form_frame, state="readonly", width=28)
            else:
                widget = ttk.Entry(form_frame, width=30)

            widget.grid(row=row, column=col_offset + 1, sticky="ew", padx=6, pady=4)
            self.inputs[column] = widget

        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=(len(self.columns) + 1) // 2, column=0, columnspan=4, pady=8)

        ttk.Button(button_frame, text="Add", command=self.add_record).grid(
            row=0, column=0, padx=5
        )
        ttk.Button(button_frame, text="Update", command=self.update_record).grid(
            row=0, column=1, padx=5
        )
        ttk.Button(button_frame, text="Delete", command=self.delete_record).grid(
            row=0, column=2, padx=5
        )
        ttk.Button(button_frame, text="Clear", command=self.clear_form).grid(
            row=0, column=3, padx=5
        )
        ttk.Button(button_frame, text="Refresh", command=self.refresh).grid(
            row=0, column=4, padx=5
        )

        list_frame = ttk.LabelFrame(self, text=f"{self.table_name} Records")
        list_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=8)
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(1, weight=1)

        filter_frame = ttk.Frame(list_frame)
        filter_frame.grid(row=0, column=0, columnspan=2, sticky="ew", padx=6, pady=4)
        filter_frame.columnconfigure(1, weight=1)

        ttk.Label(filter_frame, text="Search").grid(row=0, column=0, padx=4, pady=2, sticky="w")
        search_entry = ttk.Entry(filter_frame, textvariable=self.filter_value_var)
        search_entry.grid(row=0, column=1, padx=4, pady=2, sticky="ew")
        search_entry.bind("<Return>", lambda _event: self.apply_filter())

        ttk.Label(filter_frame, text="Column").grid(row=0, column=2, padx=4, pady=2)
        filter_columns = ["All"] + list(self.columns)
        self.filter_column_combo = ttk.Combobox(
            filter_frame,
            textvariable=self.filter_column_var,
            values=filter_columns,
            state="readonly",
            width=18,
        )
        self.filter_column_combo.grid(row=0, column=3, padx=4, pady=2)
        self.filter_column_combo.current(0)

        ttk.Button(filter_frame, text="Apply", command=self.apply_filter).grid(
            row=0, column=4, padx=4, pady=2
        )
        ttk.Button(filter_frame, text="Clear", command=self.clear_filter).grid(
            row=0, column=5, padx=4, pady=2
        )

        self.tree = ttk.Treeview(
            list_frame, columns=self.columns, show="headings", height=10
        )
        for column in self.columns:
            self.tree.heading(column, text=column, command=lambda c=column: self.sort_by(c))
            self.tree.column(column, anchor="center", width=120)

        scroll = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)

        self.tree.grid(row=1, column=0, sticky="nsew")
        scroll.grid(row=1, column=1, sticky="ns")

        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def refresh(self):
        self._refresh_fk_options()
        self._load_data()

    def _refresh_fk_options(self):
        for column, lookup in self.fk_lookups.items():
            table, id_col, label_cols = lookup
            label_cols = list(label_cols) if isinstance(label_cols, (list, tuple)) else [label_cols]

            select_cols = ", ".join(qi(c) for c in [id_col] + label_cols)
            sql = f"SELECT {select_cols} FROM {qi(table)} ORDER BY {qi(id_col)}"
            rows = db.fetch_all(sql)

            display_values = []
            id_by_display = {}
            display_by_id = {}

            for row in rows:
                row_id = row[0]
                label = " - ".join(format_value(value) for value in row[1:])
                display = f"{row_id} - {label}" if label else str(row_id)
                display_values.append(display)
                id_by_display[display] = row_id
                display_by_id[str(row_id)] = display

            widget = self.inputs[column]
            widget["values"] = display_values
            self.fk_id_by_display[column] = id_by_display
            self.fk_display_by_id[column] = display_by_id

    def _load_data(self):
        sql, params = self._build_query()
        rows = db.fetch_all(sql, params)

        self.tree.delete(*self.tree.get_children())
        for row in rows:
            values = [format_value(value) for value in row]
            self.tree.insert("", "end", values=values)

    def _get_form_values(self):
        values = {}
        for column, widget in self.inputs.items():
            raw = widget.get().strip()
            if not raw:
                values[column] = None
                continue
            if column in self.fk_lookups:
                values[column] = self.fk_id_by_display.get(column, {}).get(raw, raw)
            else:
                values[column] = raw
        return values

    def add_record(self):
        values = self._get_form_values()
        missing = [c for c in self.required_columns if not values.get(c)]
        if missing:
            messagebox.showerror("Missing Data", f"Fill required fields: {', '.join(missing)}")
            return

        columns = []
        params = []
        for column in self.columns:
            value = values.get(column)
            if column in self.auto_increment_columns and value is None:
                continue
            columns.append(column)
            params.append(value)

        if not columns:
            messagebox.showerror("Insert Error", "No data to insert.")
            return

        col_sql = ", ".join(qi(c) for c in columns)
        placeholders = ", ".join(["%s"] * len(columns))
        sql = f"INSERT INTO {qi(self.table_name)} ({col_sql}) VALUES ({placeholders})"

        try:
            db.execute(sql, params)
            self.refresh()
            self.clear_form()
        except Exception as exc:
            messagebox.showerror("Insert Error", str(exc))

    def update_record(self):
        values = self._get_form_values()
        missing_pk = [c for c in self.pk_columns if not values.get(c)]
        if missing_pk:
            messagebox.showerror(
                "Update Error", f"Provide primary key fields: {', '.join(missing_pk)}"
            )
            return

        set_columns = [c for c in self.columns if c not in self.pk_columns]
        if not set_columns:
            messagebox.showerror("Update Error", "No columns to update.")
            return

        set_clause = ", ".join(f"{qi(c)} = %s" for c in set_columns)
        where_clause = " AND ".join(f"{qi(c)} = %s" for c in self.pk_columns)
        params = [values.get(c) for c in set_columns] + [values.get(c) for c in self.pk_columns]

        sql = f"UPDATE {qi(self.table_name)} SET {set_clause} WHERE {where_clause}"

        try:
            db.execute(sql, params)
            self.refresh()
        except Exception as exc:
            messagebox.showerror("Update Error", str(exc))

    def delete_record(self):
        values = self._get_form_values()
        missing_pk = [c for c in self.pk_columns if not values.get(c)]
        if missing_pk:
            messagebox.showerror(
                "Delete Error", f"Provide primary key fields: {', '.join(missing_pk)}"
            )
            return

        where_clause = " AND ".join(f"{qi(c)} = %s" for c in self.pk_columns)
        params = [values.get(c) for c in self.pk_columns]
        sql = f"DELETE FROM {qi(self.table_name)} WHERE {where_clause}"

        try:
            db.execute(sql, params)
            self.refresh()
            self.clear_form()
        except Exception as exc:
            messagebox.showerror("Delete Error", str(exc))

    def clear_form(self):
        for column, widget in self.inputs.items():
            if isinstance(widget, ttk.Combobox):
                widget.set("")
            else:
                widget.delete(0, tk.END)
        self.tree.selection_remove(self.tree.selection())

    def apply_filter(self):
        self._load_data()

    def clear_filter(self):
        self.filter_value_var.set("")
        self.filter_column_var.set("All")
        self._load_data()

    def sort_by(self, column):
        if self.sort_column == column:
            self.sort_descending = not self.sort_descending
        else:
            self.sort_column = column
            self.sort_descending = False
        self._load_data()

    def _build_query(self):
        select_cols = ", ".join(qi(c) for c in self.columns)
        sql = f"SELECT {select_cols} FROM {qi(self.table_name)}"
        params = []

        filter_text = self.filter_value_var.get().strip()
        filter_column = self.filter_column_var.get().strip()
        if filter_text:
            if filter_column == "All" or filter_column not in self.columns:
                clauses = []
                for column in self.columns:
                    clauses.append(f"CAST({qi(column)} AS CHAR) LIKE %s")
                    params.append(f"%{filter_text}%")
                sql += " WHERE " + " OR ".join(clauses)
            else:
                sql += f" WHERE CAST({qi(filter_column)} AS CHAR) LIKE %s"
                params.append(f"%{filter_text}%")

        if self.sort_column:
            direction = "DESC" if self.sort_descending else "ASC"
            sql += f" ORDER BY {qi(self.sort_column)} {direction}"

        return sql, params

    def on_select(self, _event):
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")

        for column, value in zip(self.columns, values):
            widget = self.inputs[column]
            if isinstance(widget, ttk.Combobox):
                display = self.fk_display_by_id.get(column, {}).get(value, value)
                widget.set(display)
            else:
                widget.delete(0, tk.END)
                widget.insert(0, value)


class ReportsTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        self.sort_states = {}

        status_frame = ttk.LabelFrame(self, text="Shipment Status Summary")
        status_frame.grid(row=0, column=0, sticky="ew", padx=10, pady=6)
        self.status_tree = self._create_tree(status_frame, ["Status", "Total"], height=5)
        self.status_tree.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)

        vehicle_frame = ttk.LabelFrame(self, text="Vehicle Workload")
        vehicle_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=6)
        self.vehicle_tree = self._create_tree(
            vehicle_frame, ["Vehicle_ID", "Plate_Number", "Shipment_Count"], height=5
        )
        self.vehicle_tree.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)

        route_frame = ttk.LabelFrame(self, text="Route Usage")
        route_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=6)
        self.route_tree = self._create_tree(
            route_frame, ["Route_ID", "Origin", "Destination", "Shipment_Count"], height=5
        )
        self.route_tree.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)

        tracking_frame = ttk.LabelFrame(self, text="Tracking History")
        tracking_frame.grid(row=3, column=0, sticky="nsew", padx=10, pady=6)
        tracking_frame.columnconfigure(1, weight=1)
        tracking_frame.rowconfigure(1, weight=1)

        ttk.Label(tracking_frame, text="Shipment_ID").grid(row=0, column=0, padx=6, pady=4)
        self.shipment_id_entry = ttk.Entry(tracking_frame, width=20)
        self.shipment_id_entry.grid(row=0, column=1, padx=6, pady=4, sticky="w")
        ttk.Button(tracking_frame, text="Load", command=self.load_tracking).grid(
            row=0, column=2, padx=6, pady=4
        )
        ttk.Button(tracking_frame, text="Refresh All", command=self.refresh).grid(
            row=0, column=3, padx=6, pady=4
        )

        self.tracking_tree = self._create_tree(
            tracking_frame, ["Shipment_ID", "Route_ID", "Timestamp", "Location", "Speed"], height=8
        )
        self.tracking_tree.grid(row=1, column=0, columnspan=4, sticky="nsew", padx=6, pady=6)

        self.refresh()

    def _create_tree(self, parent, columns, height=6):
        tree = ttk.Treeview(parent, columns=columns, show="headings", height=height)
        for column in columns:
            tree.heading(
                column,
                text=column,
                command=lambda c=column, t=tree: self.sort_tree(t, c),
            )
            tree.column(column, anchor="center", width=130)
        return tree

    def _load_tree(self, tree, rows):
        tree.delete(*tree.get_children())
        for row in rows:
            tree.insert("", "end", values=[format_value(value) for value in row])

    def refresh(self):
        status_sql = (
            f"SELECT {qi('Status')}, COUNT(*) FROM {qi('SHIPMENT')} GROUP BY {qi('Status')}"
        )
        vehicle_sql = (
            "SELECT v.Vehicle_ID, v.Plate_Number, COUNT(s.Shipment_ID) "
            "FROM VEHICLE v "
            "LEFT JOIN SHIPMENT s ON s.Vehicle_ID = v.Vehicle_ID "
            "GROUP BY v.Vehicle_ID, v.Plate_Number "
            "ORDER BY COUNT(s.Shipment_ID) DESC"
        )
        route_sql = (
            "SELECT r.Route_ID, r.Origin, r.Destination, COUNT(s.Shipment_ID) "
            "FROM ROUTE r "
            "LEFT JOIN SHIPMENT s ON s.Route_ID = r.Route_ID "
            "GROUP BY r.Route_ID, r.Origin, r.Destination "
            "ORDER BY COUNT(s.Shipment_ID) DESC"
        )

        try:
            self._load_tree(self.status_tree, db.fetch_all(status_sql))
            self._load_tree(self.vehicle_tree, db.fetch_all(vehicle_sql))
            self._load_tree(self.route_tree, db.fetch_all(route_sql))
        except Exception as exc:
            messagebox.showerror("Report Error", str(exc))

    def load_tracking(self):
        shipment_id = self.shipment_id_entry.get().strip()
        if not shipment_id:
            messagebox.showerror("Input Error", "Enter a Shipment_ID.")
            return

        sql = (
            f"SELECT {qi('Shipment_ID')}, {qi('Route_ID')}, {qi('Timestamp')}, "
            f"{qi('Location')}, {qi('Speed')} "
            f"FROM {qi('TRACKING')} WHERE {qi('Shipment_ID')} = %s "
            f"ORDER BY {qi('Timestamp')}"
        )
        try:
            rows = db.fetch_all(sql, (shipment_id,))
            self._load_tree(self.tracking_tree, rows)
        except Exception as exc:
            messagebox.showerror("Report Error", str(exc))

    def sort_tree(self, tree, column):
        state = self.sort_states.get(tree, {"column": None, "desc": False})
        if state["column"] == column:
            desc = not state["desc"]
        else:
            desc = False
        self.sort_states[tree] = {"column": column, "desc": desc}

        items = [(tree.set(item, column), item) for item in tree.get_children("")]
        items.sort(key=lambda item: tree_sort_key(item[0]), reverse=desc)

        for index, (_, item) in enumerate(items):
            tree.move(item, "", index)

