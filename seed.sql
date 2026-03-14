USE logistics_db;

INSERT INTO CUSTOMER (Customer_ID, Name, Phone, Email) VALUES
    (1, 'Ayman Faris', '0100000001', 'ayman@example.com'),
    (2, 'Noura Adel', '0100000002', 'noura@example.com'),
    (3, 'Khaled Salem', '0100000003', 'khaled@example.com');

INSERT INTO VEHICLE (Vehicle_ID, Plate_Number, Type, Capacity) VALUES
    (1, 'ABC-123', 'Truck', 12000.00),
    (2, 'DEF-456', 'Van', 2500.00);

INSERT INTO ROUTE (Route_ID, Origin, Destination, Estimated_Time, Distance) VALUES
    (1, 'Cairo', 'Alexandria', 180, 220.50),
    (2, 'Cairo', 'Giza', 45, 20.00),
    (3, 'Alexandria', 'Mansoura', 150, 160.75);

INSERT INTO SHIPMENT (Shipment_ID, Ship_Date, Status, Weight, Destination_Address, Customer_ID, Vehicle_ID, Route_ID) VALUES
    (1, '2024-05-01', 'Pending', 1500.00, '12 Nile St, Alexandria', 1, 1, 1),
    (2, '2024-05-02', 'In Transit', 800.00, '5 Pyramids Rd, Giza', 2, 2, 2),
    (3, '2024-05-03', 'Delivered', 2200.00, '9 Canal Rd, Mansoura', 3, 1, 3);

INSERT INTO TRACKING (Shipment_ID, Route_ID, `Timestamp`, Location, Speed) VALUES
    (1, 1, '2024-05-01 08:00:00', 'Cairo', 0.00),
    (1, 1, '2024-05-01 10:00:00', 'Tanta', 70.50),
    (1, 1, '2024-05-01 12:30:00', 'Alexandria', 60.00),
    (2, 2, '2024-05-02 09:15:00', 'Cairo', 0.00),
    (2, 2, '2024-05-02 10:30:00', 'Giza', 45.00),
    (3, 3, '2024-05-03 08:45:00', 'Alexandria', 0.00);
