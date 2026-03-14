CREATE DATABASE IF NOT EXISTS logistics_db;
USE logistics_db;

CREATE TABLE IF NOT EXISTS CUSTOMER (
    Customer_ID INT AUTO_INCREMENT PRIMARY KEY,
    Name VARCHAR(50) NOT NULL,
    Phone VARCHAR(15),
    Email VARCHAR(40),
    UNIQUE KEY uq_customer_email (Email)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS VEHICLE (
    Vehicle_ID INT AUTO_INCREMENT PRIMARY KEY,
    Plate_Number VARCHAR(15) NOT NULL,
    Type VARCHAR(20) NOT NULL,
    Capacity DECIMAL(8,2) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ROUTE (
    Route_ID INT AUTO_INCREMENT PRIMARY KEY,
    Origin VARCHAR(80) NOT NULL,
    Destination VARCHAR(80) NOT NULL,
    Estimated_Time INT NOT NULL,
    Distance DECIMAL(7,2) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS SHIPMENT (
    Shipment_ID INT AUTO_INCREMENT PRIMARY KEY,
    Ship_Date DATE NOT NULL,
    Status VARCHAR(15) NOT NULL,
    Weight DECIMAL(6,2) NOT NULL,
    Destination_Address VARCHAR(150) NOT NULL,
    Customer_ID INT NOT NULL,
    Vehicle_ID INT NOT NULL,
    Route_ID INT NOT NULL,
    KEY idx_shipment_customer (Customer_ID),
    KEY idx_shipment_vehicle (Vehicle_ID),
    KEY idx_shipment_route (Route_ID),
    CONSTRAINT fk_shipment_customer FOREIGN KEY (Customer_ID)
        REFERENCES CUSTOMER(Customer_ID)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_shipment_vehicle FOREIGN KEY (Vehicle_ID)
        REFERENCES VEHICLE(Vehicle_ID)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_shipment_route FOREIGN KEY (Route_ID)
        REFERENCES ROUTE(Route_ID)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS TRACKING (
    Shipment_ID INT NOT NULL,
    Route_ID INT NOT NULL,
    `Timestamp` TIMESTAMP NOT NULL,
    Location VARCHAR(100) NOT NULL,
    Speed DECIMAL(6,2) NOT NULL,
    PRIMARY KEY (Shipment_ID, `Timestamp`, Location),
    KEY idx_tracking_route (Route_ID),
    CONSTRAINT fk_tracking_shipment FOREIGN KEY (Shipment_ID)
        REFERENCES SHIPMENT(Shipment_ID)
        ON UPDATE CASCADE ON DELETE CASCADE,
    CONSTRAINT fk_tracking_route FOREIGN KEY (Route_ID)
        REFERENCES ROUTE(Route_ID)
        ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;
