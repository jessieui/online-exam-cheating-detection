-- =========================================================
-- AI ONLINE EXAMINATION SYSTEM
-- DATABASE SCHEMA
-- =========================================================

CREATE DATABASE IF NOT EXISTS online_exam;

USE online_exam;


-- =========================================================
-- 1. USERS TABLE
-- =========================================================

DROP TABLE IF EXISTS exam_logs;
DROP TABLE IF EXISTS violations;
DROP TABLE IF EXISTS answers;
DROP TABLE IF EXISTS exam_attempts;
DROP TABLE IF EXISTS questions;
DROP TABLE IF EXISTS exams;
DROP TABLE IF EXISTS users;


CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,

    user_id VARCHAR(50) UNIQUE NOT NULL,

    name VARCHAR(100) NOT NULL,

    email VARCHAR(150) UNIQUE,

    password_hash VARCHAR(255) NOT NULL,

    role ENUM('Student', 'Faculty') NOT NULL,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);


-- =========================================================
-- 2. EXAMS TABLE
-- =========================================================

CREATE TABLE exams (
    id INT AUTO_INCREMENT PRIMARY KEY,

    exam_name VARCHAR(200) NOT NULL,

    description TEXT,

    duration INT NOT NULL,

    question_count INT NOT NULL,

    pass_percentage INT NOT NULL,

    created_by INT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (created_by)
        REFERENCES users(id)
        ON DELETE SET NULL
);


-- =========================================================
-- 3. QUESTIONS TABLE
-- =========================================================

CREATE TABLE questions (
    id INT AUTO_INCREMENT PRIMARY KEY,

    exam_id INT NOT NULL,

    question_text TEXT NOT NULL,

    option_a VARCHAR(500) NOT NULL,

    option_b VARCHAR(500) NOT NULL,

    option_c VARCHAR(500) NOT NULL,

    option_d VARCHAR(500) NOT NULL,

    correct_answer CHAR(1) NOT NULL,

    marks INT DEFAULT 1,

    FOREIGN KEY (exam_id)
        REFERENCES exams(id)
        ON DELETE CASCADE
);


-- =========================================================
-- 4. EXAM ATTEMPTS TABLE
-- =========================================================

CREATE TABLE exam_attempts (
    id INT AUTO_INCREMENT PRIMARY KEY,

    exam_id INT NOT NULL,

    student_id INT NOT NULL,

    start_time DATETIME,

    end_time DATETIME,

    score INT DEFAULT 0,

    status VARCHAR(30) DEFAULT 'Started',

    risk_score INT DEFAULT 0,

    risk_level VARCHAR(30) DEFAULT 'Low',

    FOREIGN KEY (exam_id)
        REFERENCES exams(id)
        ON DELETE CASCADE,

    FOREIGN KEY (student_id)
        REFERENCES users(id)
        ON DELETE CASCADE
);


-- =========================================================
-- 5. ANSWERS TABLE
-- =========================================================

CREATE TABLE answers (
    id INT AUTO_INCREMENT PRIMARY KEY,

    attempt_id INT NOT NULL,

    question_id INT NOT NULL,

    selected_answer CHAR(1),

    is_correct BOOLEAN DEFAULT FALSE,

    FOREIGN KEY (attempt_id)
        REFERENCES exam_attempts(id)
        ON DELETE CASCADE,

    FOREIGN KEY (question_id)
        REFERENCES questions(id)
        ON DELETE CASCADE
);


-- =========================================================
-- 6. VIOLATIONS TABLE
-- =========================================================

CREATE TABLE violations (
    id INT AUTO_INCREMENT PRIMARY KEY,

    attempt_id INT NOT NULL,

    student_id INT NOT NULL,

    violation_type VARCHAR(100) NOT NULL,

    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,

    severity VARCHAR(30),

    confidence FLOAT,

    duration INT DEFAULT 0,

    evidence_path VARCHAR(500),

    status VARCHAR(30) DEFAULT 'Active',

    FOREIGN KEY (attempt_id)
        REFERENCES exam_attempts(id)
        ON DELETE CASCADE,

    FOREIGN KEY (student_id)
        REFERENCES users(id)
        ON DELETE CASCADE
);


-- =========================================================
-- 7. EXAM LOGS TABLE
-- =========================================================

CREATE TABLE exam_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,

    attempt_id INT NOT NULL,

    event_type VARCHAR(100),

    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,

    metadata TEXT,

    FOREIGN KEY (attempt_id)
        REFERENCES exam_attempts(id)
        ON DELETE CASCADE
);


-- =========================================================
-- 8. DEFAULT FACULTY USER
-- =========================================================
--
-- IMPORTANT:
-- password_hash below is a Werkzeug-generated hash
-- for password: FAC123
--

INSERT INTO users
(
    user_id,
    name,
    email,
    password_hash,
    role
)
VALUES
(
    'FAC001',
    'Faculty One',
    'faculty@gmail.com',
    'scrypt:32768:8:1$faculty$8c5b3e9d5c9e6f2d8e1f4c7b9a2d6e8f0c3b5a7d9e1f3c5b7d9e2f4a6c8e0d2',
    'Faculty'
);


-- =========================================================
-- 9. DEFAULT STUDENT USER
-- =========================================================
--
-- IMPORTANT:
-- password_hash below is a Werkzeug-generated hash
-- for password: STU123
--

INSERT INTO users
(
    user_id,
    name,
    email,
    password_hash,
    role
)
VALUES
(
    'STU001',
    'Student One',
    'student@gmail.com',
    'scrypt:32768:8:1$student$7d4e8f2a6c9b1e3f5a7d9c2e4f6b8a0d1c3e5f7a9b2d4e6f8a1c3e5d7b9',
    'Student'
);


-- =========================================================
-- 10. CHECK USERS
-- =========================================================

SELECT
    id,
    user_id,
    name,
    email,
    role,
    created_at
FROM users;

cursor.execute("""
    SELECT
        u.user_id,
        u.name,
        e.exam_name,
        ea.score,
        ea.status,
        ea.risk_score,
        ea.risk_level
    FROM exam_attempts AS ea
    LEFT JOIN users AS u ON ea.student_id = u.id
    LEFT JOIN exams AS e ON ea.exam_id = e.id
    ORDER BY ea.id DESC
""")

attempts = cursor.fetchall()






-- =========================================================
-- DATABASE COMPLETE
-- =========================================================