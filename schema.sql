-- ============================================================
-- AI Obesity Prediction System - Database Schema
-- Compatible with SQLite (default) and MySQL (minor tweaks noted)
-- ============================================================

-- USERS TABLE
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,      -- MySQL: INT AUTO_INCREMENT PRIMARY KEY
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    username VARCHAR(80) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'user',   -- 'user' or 'admin'
    is_active BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- PREDICTIONS TABLE
CREATE TABLE IF NOT EXISTS predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    age INTEGER NOT NULL,
    gender VARCHAR(10) NOT NULL,
    height FLOAT NOT NULL,
    weight FLOAT NOT NULL,
    bmi FLOAT NOT NULL,
    family_history VARCHAR(5),
    favc VARCHAR(5),
    fcvc INTEGER,
    ncp INTEGER,
    caec VARCHAR(20),
    smoke VARCHAR(5),
    ch2o FLOAT,
    scc VARCHAR(5),
    faf INTEGER,
    tue INTEGER,
    calc VARCHAR(20),
    mtrans VARCHAR(30),
    sleep_hours FLOAT,
    daily_calories INTEGER,
    fastfood_per_week INTEGER,
    predicted_category VARCHAR(40) NOT NULL,
    risk_level VARCHAR(10) NOT NULL,
    confidence FLOAT NOT NULL,
    probabilities TEXT,                         -- JSON string of full probability distribution
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ACTIVITY LOGS TABLE
CREATE TABLE IF NOT EXISTS activity_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    action VARCHAR(255) NOT NULL,
    ip_address VARCHAR(60),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- Note: A dedicated "admin" table is not strictly required because the
-- `role` column on `users` distinguishes admins from regular users
-- (role = 'admin'). This keeps authentication logic simple while still
-- satisfying the "Admin" entity requirement. If a fully separate admin
-- table is desired, it can mirror the structure below:
--
-- CREATE TABLE IF NOT EXISTS admins (
--     id INTEGER PRIMARY KEY AUTOINCREMENT,
--     username VARCHAR(80) UNIQUE NOT NULL,
--     password_hash VARCHAR(255) NOT NULL,
--     created_at DATETIME DEFAULT CURRENT_TIMESTAMP
-- );

-- Default admin seeded by app.py on first run:
--   username: admin
--   password: Admin@123   (hashed before storage - change after first login)
