import customtkinter as ctk
from tkinter import ttk

from desktop_client.tabs import CrudTab, ReportsTab


def apply_ttk_dark_theme(root):
    style = ttk.Style(root)
    style.theme_use("clam")

    bg = "#242424"
    fg = "#f2f2f2"
    panel = "#2b2b2b"
    panel_alt = "#353535"
    accent = "#1f6aa5"

    root.configure(background=bg)

    style.configure(".", background=bg, foreground=fg)
    style.configure("TFrame", background=bg)
    style.configure("TLabel", background=bg, foreground=fg)
    style.configure("TLabelframe", background=bg, foreground=fg)
    style.configure("TLabelframe.Label", background=bg, foreground=fg)

    style.configure("TNotebook", background=bg, borderwidth=0)
    style.configure("TNotebook.Tab", background=panel, foreground=fg, padding=[10, 6])
    style.map(
        "TNotebook.Tab",
        background=[("selected", panel_alt)],
        foreground=[("selected", fg)],
    )

    style.configure("TButton", background=panel, foreground=fg)
    style.map("TButton", background=[("active", panel_alt)])

    style.configure("TEntry", fieldbackground=panel, foreground=fg, insertcolor=fg)
    style.configure("TCombobox", fieldbackground=panel, foreground=fg)
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", panel)],
        foreground=[("readonly", fg)],
    )

    style.configure(
        "Treeview",
        background=bg,
        fieldbackground=bg,
        foreground=fg,
        bordercolor=panel_alt,
    )
    style.configure("Treeview.Heading", background=panel, foreground=fg)
    style.map(
        "Treeview",
        background=[("selected", accent)],
        foreground=[("selected", "#ffffff")],
    )
    style.map("Treeview.Heading", background=[("active", panel_alt)])


def main():
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    root = ctk.CTk()
    root.title("Logistics Database Manager")
    root.geometry("1100x720")
    apply_ttk_dark_theme(root)

    notebook = ttk.Notebook(root)
    notebook.pack(fill="both", expand=True)

    customer_tab = CrudTab(
        notebook,
        table_name="CUSTOMER",
        columns=["Customer_ID", "Name", "Phone", "Email"],
        pk_columns=["Customer_ID"],
        required_columns=["Name", "Phone", "Email"],
        auto_increment_columns=["Customer_ID"],
    )
    notebook.add(customer_tab, text="Customers")

    vehicle_tab = CrudTab(
        notebook,
        table_name="VEHICLE",
        columns=["Vehicle_ID", "Plate_Number", "Type", "Capacity"],
        pk_columns=["Vehicle_ID"],
        required_columns=["Plate_Number", "Type", "Capacity"],
        auto_increment_columns=["Vehicle_ID"],
    )
    notebook.add(vehicle_tab, text="Vehicles")

    route_tab = CrudTab(
        notebook,
        table_name="ROUTE",
        columns=["Route_ID", "Origin", "Destination", "Estimated_Time", "Distance"],
        pk_columns=["Route_ID"],
        required_columns=["Origin", "Destination", "Estimated_Time", "Distance"],
        auto_increment_columns=["Route_ID"],
    )
    notebook.add(route_tab, text="Routes")

    shipment_tab = CrudTab(
        notebook,
        table_name="SHIPMENT",
        columns=[
            "Shipment_ID",
            "Ship_Date",
            "Status",
            "Weight",
            "Destination_Address",
            "Customer_ID",
            "Vehicle_ID",
            "Route_ID",
        ],
        pk_columns=["Shipment_ID"],
        required_columns=[
            "Ship_Date",
            "Status",
            "Weight",
            "Destination_Address",
            "Customer_ID",
            "Vehicle_ID",
            "Route_ID",
        ],
        auto_increment_columns=["Shipment_ID"],
        fk_lookups={
            "Customer_ID": ("CUSTOMER", "Customer_ID", ["Name"]),
            "Vehicle_ID": ("VEHICLE", "Vehicle_ID", ["Plate_Number"]),
            "Route_ID": ("ROUTE", "Route_ID", ["Origin", "Destination"]),
        },
    )
    notebook.add(shipment_tab, text="Shipments")

    tracking_tab = CrudTab(
        notebook,
        table_name="TRACKING",
        columns=["Shipment_ID", "Route_ID", "Timestamp", "Location", "Speed"],
        pk_columns=["Shipment_ID", "Timestamp", "Location"],
        required_columns=["Shipment_ID", "Route_ID", "Timestamp", "Location", "Speed"],
        fk_lookups={
            "Shipment_ID": ("SHIPMENT", "Shipment_ID", ["Status"]),
            "Route_ID": ("ROUTE", "Route_ID", ["Origin", "Destination"]),
        },
    )
    notebook.add(tracking_tab, text="Tracking")

    reports_tab = ReportsTab(notebook)
    notebook.add(reports_tab, text="Reports")

    root.mainloop()


if __name__ == "__main__":
    main()

