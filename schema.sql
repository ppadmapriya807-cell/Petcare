-- ============================================================
--  PET CARE & LOST PET MANAGEMENT SYSTEM — DATABASE SCHEMA
-- ============================================================

CREATE DATABASE IF NOT EXISTS petcare_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE petcare_db;

-- USERS TABLE
CREATE TABLE IF NOT EXISTS users (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    email       VARCHAR(150) NOT NULL UNIQUE,
    password    VARCHAR(255) NOT NULL,
    role        ENUM('admin','user') DEFAULT 'user',
    avatar      VARCHAR(255) DEFAULT NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- LOST PETS TABLE
CREATE TABLE IF NOT EXISTS lost_pets (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    pet_name    VARCHAR(100) NOT NULL,
    species     VARCHAR(50)  NOT NULL,
    breed       VARCHAR(100),
    color       VARCHAR(100),
    location    VARCHAR(255) NOT NULL,
    contact     VARCHAR(100) NOT NULL,
    description TEXT,
    image       VARCHAR(255) DEFAULT NULL,
    user_id     INT,
    status      ENUM('active','found') DEFAULT 'active',
    reported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- FOUND PETS TABLE
CREATE TABLE IF NOT EXISTS found_pets (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    pet_name    VARCHAR(100),
    species     VARCHAR(50)  NOT NULL,
    breed       VARCHAR(100),
    color       VARCHAR(100),
    location    VARCHAR(255) NOT NULL,
    contact     VARCHAR(100) NOT NULL,
    description TEXT,
    image       VARCHAR(255) DEFAULT NULL,
    user_id     INT,
    status      ENUM('active','claimed') DEFAULT 'active',
    reported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- PETS FOR ADOPTION TABLE
CREATE TABLE IF NOT EXISTS adoption_pets (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    pet_name    VARCHAR(100) NOT NULL,
    species     VARCHAR(50)  NOT NULL,
    breed       VARCHAR(100),
    age         VARCHAR(50),
    color       VARCHAR(100),
    description TEXT,
    image       VARCHAR(255) DEFAULT NULL,
    added_by    INT,
    status      ENUM('available','adopted') DEFAULT 'available',
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (added_by) REFERENCES users(id) ON DELETE SET NULL
);

-- ADOPTION REQUESTS TABLE
CREATE TABLE IF NOT EXISTS adoption_requests (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT NOT NULL,
    pet_id      INT NOT NULL,
    message     TEXT,
    status      ENUM('pending','approved','rejected') DEFAULT 'pending',
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (pet_id)  REFERENCES adoption_pets(id) ON DELETE CASCADE
);

-- APPOINTMENTS TABLE
CREATE TABLE IF NOT EXISTS appointments (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    owner_name  VARCHAR(100) NOT NULL,
    pet_name    VARCHAR(100) NOT NULL,
    doctor      VARCHAR(100) NOT NULL,
    date        DATE         NOT NULL,
    time        TIME         NOT NULL,
    reason      VARCHAR(255),
    user_id     INT,
    status      ENUM('pending','confirmed','cancelled') DEFAULT 'pending',
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- ============================================================
--  SEED DATA
-- ============================================================

-- Default admin account  (password: admin123)
INSERT INTO users (name, email, password, role) VALUES
('Admin', 'admin@petcare.com',
 'pbkdf2:sha256:260000$placeholder$hashed', 'admin');

-- Sample adoption pets
INSERT INTO adoption_pets (pet_name, species, breed, age, color, description, added_by) VALUES
('Buddy',   'Dog', 'Golden Retriever', '2 years',  'Golden',       'Friendly and loves to play fetch!', NULL),
('Whiskers','Cat', 'Persian',          '1 year',   'White & Grey', 'Very calm and loves cuddles.',       NULL),
('Max',     'Dog', 'Beagle',           '3 years',  'Tri-color',    'Energetic and great with kids.',     NULL),
('Luna',    'Cat', 'Siamese',          '6 months', 'Cream',        'Playful kitten looking for a home.', NULL);
