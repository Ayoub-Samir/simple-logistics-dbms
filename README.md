# Logistics Database Manager

A simple DBMS course project for managing logistics operations with MySQL. The repository includes two frontends over the same database: a desktop client built with CustomTkinter and a web dashboard built with Flask.

## Features

- MySQL schema for customers, vehicles, routes, shipments, and tracking events
- Desktop CRUD interface for managing all core tables
- Web dashboard with CRUD, search, filtering, sorting, and reports
- Operational reports for shipment status, vehicle workload, route usage, and tracking history
- Sample seed data for quick local demos

## Project Structure

- `desktop_client/`
  Desktop GUI built with CustomTkinter and ttk
- `web_app/`
  Flask web application, templates, and static assets
- `schema.sql`
  Database schema for the logistics system
- `seed.sql`
  Sample data for local testing and demos
- `database_config.example.json`
  Example database connection file
- `requirements.txt`
  Python dependencies for both frontends

## Database Model

The project manages five related tables:

- `CUSTOMER`
- `VEHICLE`
- `ROUTE`
- `SHIPMENT`
- `TRACKING`

The schema enforces foreign-key relationships so shipments are linked to customers, vehicles, and routes, while tracking records are linked to shipments and routes.

## Setup

### 1. Create the database

Run the schema in MySQL:

```sql
SOURCE schema.sql;
```

Optional: load the sample data:

```sql
SOURCE seed.sql;
```

### 2. Configure the database connection

Copy the example config and fill in your MySQL credentials:

```bash
cp database_config.example.json database_config.json
```

On Windows PowerShell:

```powershell
Copy-Item database_config.example.json database_config.json
```

You can also point the app to a different config file with the `LOGISTICS_DB_CONFIG_PATH` environment variable.

### 3. Install Python dependencies

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run the Desktop Client

```bash
python -m desktop_client
```

## Run the Web App

```bash
python -m web_app
```

Then open `http://127.0.0.1:5000` in your browser.

## Reports Included

- Shipment status summary
- Vehicle workload summary
- Route usage summary
- Tracking history by shipment ID

## Notes

- Date format: `YYYY-MM-DD`
- Timestamp format: `YYYY-MM-DD HH:MM:SS`
- For clean demos, add customers, vehicles, and routes before creating shipments and tracking records
