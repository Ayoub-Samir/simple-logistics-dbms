from datetime import date, datetime
from decimal import Decimal
import json
from pathlib import Path

import mysql.connector
from flask import Flask, abort, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = BASE_DIR / "database_config.json"
EXAMPLE_CONFIG_PATH = BASE_DIR / "database_config.example.json"
ENV_VAR = "LOGISTICS_DB_CONFIG_PATH"

TABLES = {
    "customers": {
        "label": "Customers",
        "description": "People and companies sending or receiving cargo.",
        "table": "CUSTOMER",
        "columns": ["Customer_ID", "Name", "Phone", "Email"],
        "pk": ["Customer_ID"],
        "auto": ["Customer_ID"],
        "required": ["Name", "Phone", "Email"],
        "input_types": {
            "Customer_ID": "number",
            "Name": "text",
            "Phone": "tel",
            "Email": "email",
        },
    },
    "vehicles": {
        "label": "Vehicles",
        "description": "Fleet assets used to move shipments.",
        "table": "VEHICLE",
        "columns": ["Vehicle_ID", "Plate_Number", "Type", "Capacity"],
        "pk": ["Vehicle_ID"],
        "auto": ["Vehicle_ID"],
        "required": ["Plate_Number", "Type", "Capacity"],
        "input_types": {
            "Vehicle_ID": "number",
            "Plate_Number": "text",
            "Type": "text",
            "Capacity": "number",
        },
    },
    "routes": {
        "label": "Routes",
        "description": "Planned paths between origin and destination.",
        "table": "ROUTE",
        "columns": ["Route_ID", "Origin", "Destination", "Estimated_Time", "Distance"],
        "pk": ["Route_ID"],
        "auto": ["Route_ID"],
        "required": ["Origin", "Destination", "Estimated_Time", "Distance"],
        "input_types": {
            "Route_ID": "number",
            "Origin": "text",
            "Destination": "text",
            "Estimated_Time": "number",
            "Distance": "number",
        },
    },
    "shipments": {
        "label": "Shipments",
        "description": "Orders that move cargo across routes.",
        "table": "SHIPMENT",
        "columns": [
            "Shipment_ID",
            "Ship_Date",
            "Status",
            "Weight",
            "Destination_Address",
            "Customer_ID",
            "Vehicle_ID",
            "Route_ID",
        ],
        "pk": ["Shipment_ID"],
        "auto": ["Shipment_ID"],
        "required": [
            "Ship_Date",
            "Status",
            "Weight",
            "Destination_Address",
            "Customer_ID",
            "Vehicle_ID",
            "Route_ID",
        ],
        "input_types": {
            "Shipment_ID": "number",
            "Ship_Date": "date",
            "Status": "text",
            "Weight": "number",
            "Destination_Address": "text",
            "Customer_ID": "number",
            "Vehicle_ID": "number",
            "Route_ID": "number",
        },
        "options": {
            "Status": ["Pending", "In Transit", "Delivered"],
        },
        "fk": {
            "Customer_ID": {
                "table": "CUSTOMER",
                "id": "Customer_ID",
                "label_cols": ["Name"],
            },
            "Vehicle_ID": {
                "table": "VEHICLE",
                "id": "Vehicle_ID",
                "label_cols": ["Plate_Number"],
            },
            "Route_ID": {
                "table": "ROUTE",
                "id": "Route_ID",
                "label_cols": ["Origin", "Destination"],
            },
        },
    },
    "tracking": {
        "label": "Tracking",
        "description": "Live updates for shipments in transit.",
        "table": "TRACKING",
        "columns": ["Shipment_ID", "Route_ID", "Timestamp", "Location", "Speed"],
        "pk": ["Shipment_ID", "Timestamp", "Location"],
        "required": ["Shipment_ID", "Route_ID", "Timestamp", "Location", "Speed"],
        "input_types": {
            "Shipment_ID": "number",
            "Route_ID": "number",
            "Timestamp": "datetime-local",
            "Location": "text",
            "Speed": "number",
        },
        "fk": {
            "Shipment_ID": {
                "table": "SHIPMENT",
                "id": "Shipment_ID",
                "label_cols": ["Status"],
            },
            "Route_ID": {
                "table": "ROUTE",
                "id": "Route_ID",
                "label_cols": ["Origin", "Destination"],
            },
        },
    },
}

app = Flask(__name__)


def resolve_config_path():
    env_path = os.getenv(ENV_VAR)
    if env_path:
        return Path(env_path)
    if DEFAULT_CONFIG_PATH.exists():
        return DEFAULT_CONFIG_PATH
    return EXAMPLE_CONFIG_PATH


def load_config():
    with resolve_config_path().open("r", encoding="utf-8") as handle:
        return json.load(handle)


def get_connection():
    config = load_config()
    return mysql.connector.connect(**config)


def qi(name):
    return f"`{name}`"


def normalize_value(value):
    if value is None:
        return None
    if isinstance(value, str):
        trimmed = value.strip()
        return trimmed if trimmed else None
    return value


def serialize_value(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, Decimal):
        return float(value)
    return value


def serialize_row(row, columns):
    return {col: serialize_value(val) for col, val in zip(columns, row)}


def fetch_all(sql, params=None):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        return cur.fetchall()
    finally:
        cur.close()
        conn.close()


def execute(sql, params=None):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        conn.commit()
        return cur.rowcount
    finally:
        cur.close()
        conn.close()


def get_table_config(table_key):
    config = TABLES.get(table_key)
    if not config:
        abort(404, description="Unknown table")
    return config


def build_tables_ui():
    payload = {}
    for key, config in TABLES.items():
        payload[key] = {
            "label": config["label"],
            "description": config["description"],
            "columns": config["columns"],
            "pk": config.get("pk", []),
            "required": config.get("required", []),
            "auto": config.get("auto", []),
            "input_types": config.get("input_types", {}),
            "options": config.get("options", {}),
            "fk": list(config.get("fk", {}).keys()),
        }
    return payload


def fetch_lookup(table_name, id_col, label_cols):
    select_cols = ", ".join(qi(col) for col in [id_col] + list(label_cols))
    sql = f"SELECT {select_cols} FROM {qi(table_name)} ORDER BY {qi(id_col)}"
    rows = fetch_all(sql)

    options = []
    for row in rows:
        row_id = row[0]
        label = " - ".join(str(serialize_value(val)) for val in row[1:] if val is not None)
        display = f"{row_id} - {label}" if label else str(row_id)
        options.append({"value": row_id, "label": display})

    return options


def build_select_query(config, search, column, sort, order):
    columns = config["columns"]
    select_cols = ", ".join(qi(col) for col in columns)
    sql = f"SELECT {select_cols} FROM {qi(config['table'])}"
    params = []

    if search:
        if not column or column == "All" or column not in columns:
            clauses = []
            for col in columns:
                clauses.append(f"CAST({qi(col)} AS CHAR) LIKE %s")
                params.append(f"%{search}%")
            sql += " WHERE " + " OR ".join(clauses)
        else:
            sql += f" WHERE CAST({qi(column)} AS CHAR) LIKE %s"
            params.append(f"%{search}%")

    if sort and sort in columns:
        direction = "DESC" if order == "desc" else "ASC"
        sql += f" ORDER BY {qi(sort)} {direction}"

    return sql, params


@app.get("/")
def index():
    return render_template("dashboard.html", tables=build_tables_ui())


@app.get("/api/<table_key>")
def list_rows(table_key):
    config = get_table_config(table_key)
    search = request.args.get("search", "").strip()
    column = request.args.get("column", "All").strip()
    sort = request.args.get("sort")
    order = request.args.get("order", "asc")

    sql, params = build_select_query(config, search, column, sort, order)
    rows = fetch_all(sql, params)
    payload = [serialize_row(row, config["columns"]) for row in rows]
    return jsonify({"rows": payload, "columns": config["columns"]})


@app.get("/api/lookups")
def list_lookups():
    lookups = {}
    for key, config in TABLES.items():
        table_lookups = {}
        for column, fk in config.get("fk", {}).items():
            table_lookups[column] = fetch_lookup(
                fk["table"], fk["id"], fk.get("label_cols", [])
            )
        if table_lookups:
            lookups[key] = table_lookups
    return jsonify(lookups)


@app.post("/api/<table_key>")
def create_row(table_key):
    config = get_table_config(table_key)
    data = request.get_json(silent=True) or {}

    columns = []
    values = []
    for col in config["columns"]:
        if col in config.get("auto", []):
            if normalize_value(data.get(col)) is None:
                continue
        columns.append(col)
        values.append(normalize_value(data.get(col)))

    if not columns:
        return jsonify({"error": "No data provided."}), 400

    col_sql = ", ".join(qi(col) for col in columns)
    placeholders = ", ".join(["%s"] * len(columns))
    sql = f"INSERT INTO {qi(config['table'])} ({col_sql}) VALUES ({placeholders})"

    try:
        execute(sql, values)
        return jsonify({"status": "created"})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


@app.put("/api/<table_key>")
def update_row(table_key):
    config = get_table_config(table_key)
    data = request.get_json(silent=True) or {}

    pk = config.get("pk", [])
    missing_pk = [col for col in pk if normalize_value(data.get(col)) is None]
    if missing_pk:
        return jsonify({"error": f"Missing PK fields: {', '.join(missing_pk)}"}), 400

    set_columns = [
        col for col in config["columns"] if col not in pk and col in data
    ]
    if not set_columns:
        return jsonify({"error": "No columns to update."}), 400

    set_clause = ", ".join(f"{qi(col)} = %s" for col in set_columns)
    where_clause = " AND ".join(f"{qi(col)} = %s" for col in pk)
    params = [normalize_value(data.get(col)) for col in set_columns] + [
        normalize_value(data.get(col)) for col in pk
    ]

    sql = f"UPDATE {qi(config['table'])} SET {set_clause} WHERE {where_clause}"

    try:
        execute(sql, params)
        return jsonify({"status": "updated"})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


@app.delete("/api/<table_key>")
def delete_row(table_key):
    config = get_table_config(table_key)
    data = request.get_json(silent=True) or {}

    pk = config.get("pk", [])
    missing_pk = [col for col in pk if normalize_value(data.get(col)) is None]
    if missing_pk:
        return jsonify({"error": f"Missing PK fields: {', '.join(missing_pk)}"}), 400

    where_clause = " AND ".join(f"{qi(col)} = %s" for col in pk)
    params = [normalize_value(data.get(col)) for col in pk]
    sql = f"DELETE FROM {qi(config['table'])} WHERE {where_clause}"

    try:
        execute(sql, params)
        return jsonify({"status": "deleted"})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


def report_payload(columns, rows):
    serialized = [
        [serialize_value(value) for value in row]
        for row in rows
    ]
    return jsonify({"columns": columns, "rows": serialized})


@app.get("/api/reports/status")
def report_status():
    sql = "SELECT Status, COUNT(*) FROM SHIPMENT GROUP BY Status"
    rows = fetch_all(sql)
    return report_payload(["Status", "Total"], rows)


@app.get("/api/reports/vehicles")
def report_vehicles():
    sql = (
        "SELECT v.Vehicle_ID, v.Plate_Number, COUNT(s.Shipment_ID) "
        "FROM VEHICLE v "
        "LEFT JOIN SHIPMENT s ON s.Vehicle_ID = v.Vehicle_ID "
        "GROUP BY v.Vehicle_ID, v.Plate_Number "
        "ORDER BY COUNT(s.Shipment_ID) DESC"
    )
    rows = fetch_all(sql)
    return report_payload(["Vehicle_ID", "Plate_Number", "Shipment_Count"], rows)


@app.get("/api/reports/routes")
def report_routes():
    sql = (
        "SELECT r.Route_ID, r.Origin, r.Destination, COUNT(s.Shipment_ID) "
        "FROM ROUTE r "
        "LEFT JOIN SHIPMENT s ON s.Route_ID = r.Route_ID "
        "GROUP BY r.Route_ID, r.Origin, r.Destination "
        "ORDER BY COUNT(s.Shipment_ID) DESC"
    )
    rows = fetch_all(sql)
    return report_payload(["Route_ID", "Origin", "Destination", "Shipment_Count"], rows)


@app.get("/api/reports/tracking")
def report_tracking():
    shipment_id = request.args.get("shipment_id")
    if shipment_id:
        sql = (
            "SELECT Shipment_ID, Route_ID, `Timestamp`, Location, Speed "
            "FROM TRACKING WHERE Shipment_ID = %s "
            "ORDER BY `Timestamp`"
        )
        rows = fetch_all(sql, (shipment_id,))
    else:
        sql = (
            "SELECT Shipment_ID, Route_ID, `Timestamp`, Location, Speed "
            "FROM TRACKING ORDER BY `Timestamp` DESC LIMIT 50"
        )
        rows = fetch_all(sql)
    return report_payload(
        ["Shipment_ID", "Route_ID", "Timestamp", "Location", "Speed"],
        rows,
    )


if __name__ == "__main__":
    app.run(debug=True)

