-- ============================================================================
-- MediRescue - Smart Emergency Medicine & Blood Availability Platform
-- Database: medirescue_db
-- Import this file into phpMyAdmin (XAMPP)
-- Demo Password for ALL sample accounts: MediRescue@123
-- ============================================================================

DROP DATABASE IF EXISTS medirescue_db;
CREATE DATABASE medirescue_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE medirescue_db;

-- 1. users table
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    role ENUM('patient','pharmacy','blood_bank','hospital','admin') NOT NULL,
    city VARCHAR(80) NOT NULL DEFAULT 'Bengaluru',
    address TEXT,
    is_approved TINYINT(1) NOT NULL DEFAULT 1,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 2. hospitals table
CREATE TABLE hospitals (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    hospital_name VARCHAR(150) NOT NULL,
    registration_no VARCHAR(80) NOT NULL,
    emergency_contact VARCHAR(20) NOT NULL,
    city VARCHAR(80) NOT NULL,
    address TEXT NOT NULL,
    beds_available INT DEFAULT 50,
    is_24x7 TINYINT(1) DEFAULT 1,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 3. pharmacies table
CREATE TABLE pharmacies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    pharmacy_name VARCHAR(150) NOT NULL,
    license_no VARCHAR(80) NOT NULL,
    city VARCHAR(80) NOT NULL,
    address TEXT NOT NULL,
    delivery_available TINYINT(1) DEFAULT 1,
    is_24x7 TINYINT(1) DEFAULT 1,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 4. blood_banks table
CREATE TABLE blood_banks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    blood_bank_name VARCHAR(150) NOT NULL,
    license_no VARCHAR(80) NOT NULL,
    city VARCHAR(80) NOT NULL,
    address TEXT NOT NULL,
    is_24x7 TINYINT(1) DEFAULT 1,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- 5. medicines master catalog
CREATE TABLE medicines (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    generic_name VARCHAR(150),
    category VARCHAR(80) NOT NULL,
    description TEXT,
    requires_prescription TINYINT(1) DEFAULT 0,
    is_rare TINYINT(1) DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 6. pharmacy_inventory
CREATE TABLE pharmacy_inventory (
    id INT AUTO_INCREMENT PRIMARY KEY,
    pharmacy_id INT NOT NULL,
    medicine_id INT NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    stock_qty INT NOT NULL DEFAULT 0,
    availability_status ENUM('In Stock','Low Stock','Out of Stock') NOT NULL DEFAULT 'In Stock',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_pharmacy_med (pharmacy_id, medicine_id),
    FOREIGN KEY (pharmacy_id) REFERENCES pharmacies(id) ON DELETE CASCADE,
    FOREIGN KEY (medicine_id) REFERENCES medicines(id) ON DELETE CASCADE
);

-- 7. blood_inventory
CREATE TABLE blood_inventory (
    id INT AUTO_INCREMENT PRIMARY KEY,
    blood_bank_id INT NOT NULL,
    blood_group ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-') NOT NULL,
    component ENUM('Whole Blood','PRBC','Platelets','Plasma') NOT NULL,
    units_available INT NOT NULL DEFAULT 0,
    price_per_unit DECIMAL(10,2) DEFAULT 0.00,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uniq_bb_group_comp (blood_bank_id, blood_group, component),
    FOREIGN KEY (blood_bank_id) REFERENCES blood_banks(id) ON DELETE CASCADE
);

-- 8. medicine_requests
CREATE TABLE medicine_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    request_code VARCHAR(30) NOT NULL UNIQUE,
    requester_id INT NOT NULL,
    pharmacy_id INT NULL,
    medicine_id INT NULL,
    medicine_name_custom VARCHAR(150) NULL,
    quantity INT NOT NULL DEFAULT 1,
    total_price DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    is_rare_request TINYINT(1) DEFAULT 0,
    fulfillment_type ENUM('Home Delivery','Hospital Pickup') NOT NULL DEFAULT 'Home Delivery',
    delivery_address TEXT,
    hospital_name VARCHAR(150),
    prescription_file VARCHAR(255),
    prescription_verified TINYINT(1) DEFAULT 0,
    urgency ENUM('Normal','Urgent','Critical') DEFAULT 'Normal',
    notes TEXT,
    status ENUM('Pending','Accepted','Rejected','Preparing','Ready for Pickup','Dispatched','Delivered','Collected','Cancelled') NOT NULL DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (requester_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (pharmacy_id) REFERENCES pharmacies(id) ON DELETE SET NULL,
    FOREIGN KEY (medicine_id) REFERENCES medicines(id) ON DELETE SET NULL
);

-- 9. blood_requests
CREATE TABLE blood_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    request_code VARCHAR(30) NOT NULL UNIQUE,
    requester_id INT NOT NULL,
    blood_bank_id INT NOT NULL,
    blood_group ENUM('A+','A-','B+','B-','AB+','AB-','O+','O-') NOT NULL,
    component ENUM('Whole Blood','PRBC','Platelets','Plasma') NOT NULL,
    units_requested INT NOT NULL DEFAULT 1,
    patient_name VARCHAR(120) NOT NULL,
    hospital_name VARCHAR(150) NOT NULL,
    urgency ENUM('Normal','Urgent','Critical') DEFAULT 'Urgent',
    notes TEXT,
    status ENUM('Pending','Accepted','Rejected','Ready for Collection','Completed','Cancelled') NOT NULL DEFAULT 'Pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (requester_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (blood_bank_id) REFERENCES blood_banks(id) ON DELETE CASCADE
);

-- 10. request_tracking
CREATE TABLE request_tracking (
    id INT AUTO_INCREMENT PRIMARY KEY,
    request_type ENUM('medicine','blood') NOT NULL,
    request_id INT NOT NULL,
    status VARCHAR(50) NOT NULL,
    remarks TEXT,
    updated_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (updated_by) REFERENCES users(id) ON DELETE SET NULL
);

-- 11. notifications
CREATE TABLE notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(150) NOT NULL,
    message TEXT NOT NULL,
    link VARCHAR(255) DEFAULT '#',
    is_read TINYINT(1) DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ============================================================================
-- SEED DATA (All fictional sample data for college demo)
-- Password for all accounts: MediRescue@123
-- ============================================================================
INSERT INTO users (full_name, email, password_hash, phone, role, city, address, is_approved) VALUES
('System Admin', 'admin@medirescue.com', 'scrypt:32768:8:1$zFBILd24tvvM2sSp$e24baca2bc1fb7d333860c387aa71afc98d0d9064138d081d2d63c6c8239c64f5c6e1d7d7428d2a429315ddd9abd5dc6e696515f0447de6b9682cef2bcb49866', '9876500001', 'admin', 'Bengaluru', 'MediRescue HQ, MG Road', 1),
('Aarav Sharma', 'patient@medirescue.com', 'scrypt:32768:8:1$zFBILd24tvvM2sSp$e24baca2bc1fb7d333860c387aa71afc98d0d9064138d081d2d63c6c8239c64f5c6e1d7d7428d2a429315ddd9abd5dc6e696515f0447de6b9682cef2bcb49866', '9876500002', 'patient', 'Bengaluru', '12th Main, Indiranagar, Bengaluru', 1),
('Apollo Care Pharmacy', 'pharmacy1@medirescue.com', 'scrypt:32768:8:1$zFBILd24tvvM2sSp$e24baca2bc1fb7d333860c387aa71afc98d0d9064138d081d2d63c6c8239c64f5c6e1d7d7428d2a429315ddd9abd5dc6e696515f0447de6b9682cef2bcb49866', '9876500003', 'pharmacy', 'Bengaluru', '45 Residency Road, Bengaluru', 1),
('MedPlus Life Pharmacy', 'pharmacy2@medirescue.com', 'scrypt:32768:8:1$zFBILd24tvvM2sSp$e24baca2bc1fb7d333860c387aa71afc98d0d9064138d081d2d63c6c8239c64f5c6e1d7d7428d2a429315ddd9abd5dc6e696515f0447de6b9682cef2bcb49866', '9876500004', 'pharmacy', 'Mysuru', '18 Sayyaji Rao Road, Mysuru', 1),
('RedCross Central Blood Bank', 'bloodbank1@medirescue.com', 'scrypt:32768:8:1$zFBILd24tvvM2sSp$e24baca2bc1fb7d333860c387aa71afc98d0d9064138d081d2d63c6c8239c64f5c6e1d7d7428d2a429315ddd9abd5dc6e696515f0447de6b9682cef2bcb49866', '9876500005', 'blood_bank', 'Bengaluru', '22 Victoria Hospital Road, Bengaluru', 1),
('Rotary Life Blood Bank', 'bloodbank2@medirescue.com', 'scrypt:32768:8:1$zFBILd24tvvM2sSp$e24baca2bc1fb7d333860c387aa71afc98d0d9064138d081d2d63c6c8239c64f5c6e1d7d7428d2a429315ddd9abd5dc6e696515f0447de6b9682cef2bcb49866', '9876500006', 'blood_bank', 'Hubballi', '9 Gokul Road, Hubballi', 1),
('City General Hospital', 'hospital@medirescue.com', 'scrypt:32768:8:1$zFBILd24tvvM2sSp$e24baca2bc1fb7d333860c387aa71afc98d0d9064138d081d2d63c6c8239c64f5c6e1d7d7428d2a429315ddd9abd5dc6e696515f0447de6b9682cef2bcb49866', '9876500007', 'hospital', 'Bengaluru', '101 Ring Road, Jayanagar, Bengaluru', 1);

INSERT INTO pharmacies (user_id, pharmacy_name, license_no, city, address, delivery_available, is_24x7) VALUES
(3, 'Apollo Care Pharmacy (Sample)', 'KA-BLR-PH-1024', 'Bengaluru', '45 Residency Road, Bengaluru', 1, 1),
(4, 'MedPlus Life Pharmacy (Sample)', 'KA-MYS-PH-2088', 'Mysuru', '18 Sayyaji Rao Road, Mysuru', 1, 0);

INSERT INTO blood_banks (user_id, blood_bank_name, license_no, city, address, is_24x7) VALUES
(5, 'RedCross Central Blood Bank (Sample)', 'KA-BB-0041', 'Bengaluru', '22 Victoria Hospital Road, Bengaluru', 1),
(6, 'Rotary Life Blood Bank (Sample)', 'KA-BB-0092', 'Hubballi', '9 Gokul Road, Hubballi', 1);

INSERT INTO hospitals (user_id, hospital_name, registration_no, emergency_contact, city, address, beds_available, is_24x7) VALUES
(7, 'City General Hospital (Sample)', 'KA-HOSP-5510', '080-22223333', 'Bengaluru', '101 Ring Road, Jayanagar, Bengaluru', 120, 1);

INSERT INTO medicines (name, generic_name, category, description, requires_prescription, is_rare) VALUES
('Insulin Glargine 100 IU', 'Insulin Glargine', 'Diabetes', 'Long-acting insulin injection pen for diabetes management.', 1, 0),
('EpiPen Auto-Injector 0.3mg', 'Epinephrine', 'Emergency', 'Emergency treatment for severe allergic reactions (anaphylaxis).', 1, 1),
('Atropine Sulfate Injection', 'Atropine', 'Cardiac', 'Emergency cardiac and antidote injection.', 1, 0),
('Remdesivir 100mg Vial', 'Remdesivir', 'Antiviral', 'Hospital-grade antiviral medication.', 1, 1),
('Amoxicillin 500mg', 'Amoxicillin', 'Antibiotics', 'Broad-spectrum antibiotic capsules.', 1, 0),
('Paracetamol 650mg', 'Acetaminophen', 'Fever & Pain', 'Pain reliever and fever reducer tablets.', 0, 0),
('Clopidogrel 75mg', 'Clopidogrel', 'Cardiac', 'Antiplatelet medication to prevent blood clots.', 1, 0),
('Human Albumin 20%', 'Albumin', 'Critical Care', 'Volume expander used in critical care and shock.', 1, 1);

INSERT INTO pharmacy_inventory (pharmacy_id, medicine_id, price, stock_qty, availability_status) VALUES
(1, 1, 650.00, 24, 'In Stock'),
(1, 2, 3200.00, 4, 'Low Stock'),
(1, 3, 180.00, 30, 'In Stock'),
(1, 5, 95.00, 100, 'In Stock'),
(1, 6, 32.00, 250, 'In Stock'),
(1, 7, 145.00, 45, 'In Stock'),
(2, 1, 640.00, 15, 'In Stock'),
(2, 4, 2400.00, 3, 'Low Stock'),
(2, 6, 30.00, 180, 'In Stock'),
(2, 8, 4100.00, 2, 'Low Stock');

INSERT INTO blood_inventory (blood_bank_id, blood_group, component, units_available, price_per_unit) VALUES
(1, 'A+', 'Whole Blood', 14, 1200.00),
(1, 'A-', 'PRBC', 5, 1600.00),
(1, 'B+', 'Whole Blood', 18, 1200.00),
(1, 'B-', 'Platelets', 4, 1800.00),
(1, 'AB+', 'Plasma', 10, 900.00),
(1, 'AB-', 'Whole Blood', 2, 1500.00),
(1, 'O+', 'Whole Blood', 22, 1200.00),
(1, 'O-', 'PRBC', 3, 1700.00),
(2, 'A+', 'PRBC', 9, 1500.00),
(2, 'O+', 'Whole Blood', 16, 1100.00),
(2, 'O-', 'Whole Blood', 4, 1400.00),
(2, 'B+', 'Platelets', 6, 1700.00);

INSERT INTO medicine_requests (request_code, requester_id, pharmacy_id, medicine_id, quantity, total_price, fulfillment_type, delivery_address, urgency, status) VALUES
('MR-2026-1001', 2, 1, 1, 2, 1300.00, 'Home Delivery', '12th Main, Indiranagar, Bengaluru', 'Urgent', 'Preparing');

INSERT INTO request_tracking (request_type, request_id, status, remarks, updated_by) VALUES
('medicine', 1, 'Pending', 'Request submitted by patient.', 2),
('medicine', 1, 'Accepted', 'Pharmacy accepted the order and verified stock.', 3),
('medicine', 1, 'Preparing', 'Order is being packed for dispatch.', 3);

INSERT INTO blood_requests (request_code, requester_id, blood_bank_id, blood_group, component, units_requested, patient_name, hospital_name, urgency, status) VALUES
('BL-2026-2001', 7, 1, 'O-', 'PRBC', 2, 'Emergency Trauma Case', 'City General Hospital (Sample)', 'Critical', 'Pending');

INSERT INTO request_tracking (request_type, request_id, status, remarks, updated_by) VALUES
('blood', 1, 'Pending', 'Emergency request submitted by City General Hospital.', 7);

INSERT INTO notifications (user_id, title, message, link) VALUES
(2, 'Order Accepted', 'Your request MR-2026-1001 is now being prepared by Apollo Care Pharmacy.', '/patient/track/medicine/1'),
(5, 'Critical Blood Request', 'City General Hospital requested 2 units of O- PRBC (BL-2026-2001).', '/blood-bank/requests');
