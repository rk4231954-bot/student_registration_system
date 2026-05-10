-- ============================================================
--  STUDENT ONLINE REGISTRATION SYSTEM — COMPLETE SQL SCHEMA
--  Database: SQLite  (compatible with MySQL with minor tweaks)
--  Normalization: 3NF  |  Version: 1.0
-- ============================================================

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- ============================================================
-- TABLE: Departments  (Lookup / Reference table — 1NF base)
-- ============================================================
CREATE TABLE IF NOT EXISTS Departments (
    department_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    dept_name       TEXT    NOT NULL UNIQUE,
    dept_code       TEXT    NOT NULL UNIQUE,
    hod_name        TEXT    NOT NULL DEFAULT 'TBD',
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ============================================================
-- TABLE: Students  (3NF — no transitive dependencies)
-- ============================================================
CREATE TABLE IF NOT EXISTS Students (
    student_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name      TEXT    NOT NULL,
    last_name       TEXT    NOT NULL,
    email           TEXT    NOT NULL UNIQUE,
    password_hash   TEXT    NOT NULL,
    phone           TEXT    NOT NULL,
    date_of_birth   TEXT,
    gender          TEXT    CHECK(gender IN ('Male','Female','Other')),
    address         TEXT,
    department_id   INTEGER NOT NULL,
    enrollment_year INTEGER NOT NULL DEFAULT (strftime('%Y','now')),
    profile_pic     TEXT    DEFAULT 'default.png',
    is_active       INTEGER NOT NULL DEFAULT 1  CHECK(is_active IN (0,1)),
    created_at      TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (department_id) REFERENCES Departments(department_id)
);

CREATE INDEX IF NOT EXISTS idx_students_email ON Students(email);
CREATE INDEX IF NOT EXISTS idx_students_dept  ON Students(department_id);

-- ============================================================
-- TABLE: Admin  (separate auth table for admin users)
-- ============================================================
CREATE TABLE IF NOT EXISTS Admin (
    admin_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    username        TEXT    NOT NULL UNIQUE,
    email           TEXT    NOT NULL UNIQUE,
    password_hash   TEXT    NOT NULL,
    full_name       TEXT    NOT NULL,
    is_super_admin  INTEGER NOT NULL DEFAULT 0 CHECK(is_super_admin IN (0,1)),
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- ============================================================
-- TABLE: Courses  (3NF — credits stored once, no redundancy)
-- ============================================================
CREATE TABLE IF NOT EXISTS Courses (
    course_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    course_code     TEXT    NOT NULL UNIQUE,
    course_name     TEXT    NOT NULL,
    credits         INTEGER NOT NULL CHECK(credits BETWEEN 1 AND 6),
    department_id   INTEGER NOT NULL,
    instructor      TEXT    NOT NULL DEFAULT 'TBD',
    max_seats       INTEGER NOT NULL DEFAULT 60,
    enrolled_seats  INTEGER NOT NULL DEFAULT 0,
    semester        INTEGER NOT NULL CHECK(semester BETWEEN 1 AND 8),
    description     TEXT,
    schedule        TEXT,   -- e.g. "Mon/Wed 09:00-10:30"
    room            TEXT,
    is_active       INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0,1)),
    created_at      TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (department_id) REFERENCES Departments(department_id),
    CHECK(enrolled_seats <= max_seats)
);

CREATE INDEX IF NOT EXISTS idx_courses_dept ON Courses(department_id);
CREATE INDEX IF NOT EXISTS idx_courses_sem  ON Courses(semester);

-- ============================================================
-- TABLE: Registrations  (Bridge / Junction table)
-- ============================================================
CREATE TABLE IF NOT EXISTS Registrations (
    registration_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id      INTEGER NOT NULL,
    course_id       INTEGER NOT NULL,
    registered_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    status          TEXT    NOT NULL DEFAULT 'Enrolled'
                    CHECK(status IN ('Enrolled','Dropped','Completed')),
    dropped_at      TEXT,
    FOREIGN KEY (student_id) REFERENCES Students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (course_id)  REFERENCES Courses(course_id)   ON DELETE CASCADE,
    UNIQUE(student_id, course_id)  -- Prevent duplicate registration
);

CREATE INDEX IF NOT EXISTS idx_reg_student ON Registrations(student_id);
CREATE INDEX IF NOT EXISTS idx_reg_course  ON Registrations(course_id);

-- ============================================================
-- TABLE: Attendance  (Advanced Feature)
-- ============================================================
CREATE TABLE IF NOT EXISTS Attendance (
    attendance_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id      INTEGER NOT NULL,
    course_id       INTEGER NOT NULL,
    date            TEXT    NOT NULL,
    status          TEXT    NOT NULL DEFAULT 'Present'
                    CHECK(status IN ('Present','Absent','Late','Excused')),
    marked_by       INTEGER,  -- admin_id
    remarks         TEXT,
    FOREIGN KEY (student_id) REFERENCES Students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (course_id)  REFERENCES Courses(course_id)   ON DELETE CASCADE,
    FOREIGN KEY (marked_by)  REFERENCES Admin(admin_id),
    UNIQUE(student_id, course_id, date)
);

CREATE INDEX IF NOT EXISTS idx_att_student ON Attendance(student_id);
CREATE INDEX IF NOT EXISTS idx_att_course  ON Attendance(course_id);
CREATE INDEX IF NOT EXISTS idx_att_date    ON Attendance(date);

-- ============================================================
-- TABLE: Grades  (Marks / Grade Management — Advanced Feature)
-- ============================================================
CREATE TABLE IF NOT EXISTS Grades (
    grade_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id      INTEGER NOT NULL,
    course_id       INTEGER NOT NULL,
    internal_marks  REAL    DEFAULT 0 CHECK(internal_marks BETWEEN 0 AND 40),
    external_marks  REAL    DEFAULT 0 CHECK(external_marks BETWEEN 0 AND 60),
    total_marks     REAL    GENERATED ALWAYS AS (internal_marks + external_marks) VIRTUAL,
    grade           TEXT    GENERATED ALWAYS AS (
                        CASE
                            WHEN (internal_marks + external_marks) >= 90 THEN 'O'
                            WHEN (internal_marks + external_marks) >= 80 THEN 'A+'
                            WHEN (internal_marks + external_marks) >= 70 THEN 'A'
                            WHEN (internal_marks + external_marks) >= 60 THEN 'B+'
                            WHEN (internal_marks + external_marks) >= 50 THEN 'B'
                            WHEN (internal_marks + external_marks) >= 40 THEN 'C'
                            ELSE 'F'
                        END
                    ) VIRTUAL,
    grade_points    REAL    GENERATED ALWAYS AS (
                        CASE
                            WHEN (internal_marks + external_marks) >= 90 THEN 10.0
                            WHEN (internal_marks + external_marks) >= 80 THEN  9.0
                            WHEN (internal_marks + external_marks) >= 70 THEN  8.0
                            WHEN (internal_marks + external_marks) >= 60 THEN  7.0
                            WHEN (internal_marks + external_marks) >= 50 THEN  6.0
                            WHEN (internal_marks + external_marks) >= 40 THEN  5.0
                            ELSE 0.0
                        END
                    ) VIRTUAL,
    updated_at      TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (student_id) REFERENCES Students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (course_id)  REFERENCES Courses(course_id)   ON DELETE CASCADE,
    UNIQUE(student_id, course_id)
);

-- ============================================================
-- TABLE: Timetable  (Auto-Timetable Feature)
-- ============================================================
CREATE TABLE IF NOT EXISTS Timetable (
    slot_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    course_id       INTEGER NOT NULL,
    day_of_week     TEXT    NOT NULL
                    CHECK(day_of_week IN ('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday')),
    start_time      TEXT    NOT NULL,  -- "09:00"
    end_time        TEXT    NOT NULL,  -- "10:30"
    room            TEXT    NOT NULL DEFAULT 'TBD',
    FOREIGN KEY (course_id) REFERENCES Courses(course_id) ON DELETE CASCADE,
    UNIQUE(room, day_of_week, start_time)  -- No room double-booking
);

-- ============================================================
-- TABLE: AuditLog  (Track all user actions)
-- ============================================================
CREATE TABLE IF NOT EXISTS AuditLog (
    log_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_type       TEXT    NOT NULL CHECK(user_type IN ('Student','Admin')),
    user_id         INTEGER NOT NULL,
    action          TEXT    NOT NULL,  -- 'LOGIN', 'REGISTER', 'ENROLL', 'DROP', etc.
    target_table    TEXT,
    target_id       INTEGER,
    details         TEXT,
    ip_address      TEXT,
    logged_at       TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_audit_user    ON AuditLog(user_type, user_id);
CREATE INDEX IF NOT EXISTS idx_audit_action  ON AuditLog(action);
CREATE INDEX IF NOT EXISTS idx_audit_date    ON AuditLog(logged_at);

-- ============================================================
-- TRIGGERS  (Automate database logic)
-- ============================================================

-- TRIGGER 1: Increment enrolled_seats when a student enrolls
CREATE TRIGGER IF NOT EXISTS trg_increment_seats
AFTER INSERT ON Registrations
WHEN NEW.status = 'Enrolled'
BEGIN
    UPDATE Courses
    SET enrolled_seats = enrolled_seats + 1
    WHERE course_id = NEW.course_id;
END;

-- TRIGGER 2: Decrement enrolled_seats when a student drops
CREATE TRIGGER IF NOT EXISTS trg_decrement_seats
AFTER UPDATE ON Registrations
WHEN NEW.status = 'Dropped' AND OLD.status = 'Enrolled'
BEGIN
    UPDATE Courses
    SET enrolled_seats = enrolled_seats - 1
    WHERE course_id = NEW.course_id;

    UPDATE Registrations
    SET dropped_at = datetime('now')
    WHERE registration_id = NEW.registration_id;
END;

-- TRIGGER 3: Auto-update Students.updated_at on profile change
CREATE TRIGGER IF NOT EXISTS trg_student_updated
AFTER UPDATE ON Students
BEGIN
    UPDATE Students
    SET updated_at = datetime('now')
    WHERE student_id = NEW.student_id;
END;

-- TRIGGER 4: Auto-create a Grades row when student enrolls
CREATE TRIGGER IF NOT EXISTS trg_init_grades
AFTER INSERT ON Registrations
WHEN NEW.status = 'Enrolled'
BEGIN
    INSERT OR IGNORE INTO Grades (student_id, course_id, internal_marks, external_marks)
    VALUES (NEW.student_id, NEW.course_id, 0, 0);
END;

-- TRIGGER 5: Audit log on student login (called from app)
-- (Audit inserts are done from Python; triggers below cover DB-level events)

-- TRIGGER 6: Log every new registration into AuditLog
CREATE TRIGGER IF NOT EXISTS trg_audit_registration
AFTER INSERT ON Registrations
BEGIN
    INSERT INTO AuditLog(user_type, user_id, action, target_table, target_id, details)
    VALUES ('Student', NEW.student_id, 'ENROLL', 'Registrations', NEW.registration_id,
            'Enrolled in course_id=' || NEW.course_id);
END;

-- TRIGGER 7: Log every course drop into AuditLog
CREATE TRIGGER IF NOT EXISTS trg_audit_drop
AFTER UPDATE ON Registrations
WHEN NEW.status = 'Dropped' AND OLD.status = 'Enrolled'
BEGIN
    INSERT INTO AuditLog(user_type, user_id, action, target_table, target_id, details)
    VALUES ('Student', NEW.student_id, 'DROP', 'Registrations', NEW.registration_id,
            'Dropped course_id=' || NEW.course_id);
END;

-- ============================================================
-- VIEWS  (Pre-built JOIN queries for reports)
-- ============================================================

-- View 1: Student + Department full info
CREATE VIEW IF NOT EXISTS vw_student_details AS
SELECT
    s.student_id,
    s.first_name || ' ' || s.last_name AS full_name,
    s.email,
    s.phone,
    s.gender,
    s.enrollment_year,
    d.dept_name,
    d.dept_code
FROM Students s
JOIN Departments d ON s.department_id = d.department_id
WHERE s.is_active = 1;

-- View 2: Course + Department full info
CREATE VIEW IF NOT EXISTS vw_course_details AS
SELECT
    c.course_id,
    c.course_code,
    c.course_name,
    c.credits,
    c.instructor,
    c.max_seats,
    c.enrolled_seats,
    (c.max_seats - c.enrolled_seats) AS seats_available,
    c.semester,
    c.schedule,
    c.room,
    d.dept_name
FROM Courses c
JOIN Departments d ON c.department_id = d.department_id
WHERE c.is_active = 1;

-- View 3: Student Registrations with full course info (JOIN query)
CREATE VIEW IF NOT EXISTS vw_student_registrations AS
SELECT
    r.registration_id,
    r.student_id,
    s.first_name || ' ' || s.last_name AS student_name,
    s.email,
    c.course_id,
    c.course_code,
    c.course_name,
    c.credits,
    c.instructor,
    c.schedule,
    c.room,
    r.status,
    r.registered_at
FROM Registrations r
JOIN Students s ON r.student_id = s.student_id
JOIN Courses   c ON r.course_id  = c.course_id;

-- View 4: Student GPA report
CREATE VIEW IF NOT EXISTS vw_student_gpa AS
SELECT
    g.student_id,
    s.first_name || ' ' || s.last_name AS student_name,
    s.email,
    COUNT(g.course_id)                          AS total_courses,
    SUM(g.grade_points * c.credits)             AS weighted_points,
    SUM(c.credits)                              AS total_credits,
    ROUND(SUM(g.grade_points * c.credits) * 1.0
          / NULLIF(SUM(c.credits), 0), 2)       AS cgpa
FROM Grades g
JOIN Students s ON g.student_id = s.student_id
JOIN Courses  c ON g.course_id  = c.course_id
GROUP BY g.student_id;

-- View 5: Attendance summary per student per course
CREATE VIEW IF NOT EXISTS vw_attendance_summary AS
SELECT
    a.student_id,
    a.course_id,
    s.first_name || ' ' || s.last_name AS student_name,
    c.course_name,
    COUNT(*)                            AS total_classes,
    SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS present_count,
    ROUND(SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) * 100.0
          / NULLIF(COUNT(*), 0), 1)     AS attendance_pct
FROM Attendance a
JOIN Students s ON a.student_id = s.student_id
JOIN Courses  c ON a.course_id  = c.course_id
GROUP BY a.student_id, a.course_id;

-- ============================================================
-- SAMPLE DATA
-- ============================================================

-- Departments
INSERT OR IGNORE INTO Departments (dept_name, dept_code, hod_name) VALUES
    ('Computer Science & Engineering', 'CSE', 'Dr. Anjali Sharma'),
    ('Electronics & Communication',   'ECE', 'Dr. Ramesh Iyer'),
    ('Mechanical Engineering',        'ME',  'Dr. Priya Nair'),
    ('Civil Engineering',             'CE',  'Dr. Suresh Kumar'),
    ('Business Administration',       'MBA', 'Dr. Kavitha Reddy');

-- Admin account  (password: Admin@123 — hashed in app)
INSERT OR IGNORE INTO Admin (username, email, password_hash, full_name, is_super_admin) VALUES
    ('admin', 'admin@university.edu',
     'pbkdf2:sha256:600000$placeholder$hash',   -- replaced at runtime
     'System Administrator', 1);

-- Courses (semester 1 & 2 samples)
INSERT OR IGNORE INTO Courses (course_code, course_name, credits, department_id, instructor, max_seats, semester, schedule, room, description) VALUES
    ('CSE101', 'Introduction to Programming',        4, 1, 'Dr. Anil Verma',      60, 1, 'Mon/Wed 09:00-10:30', 'LH-101', 'Fundamentals of programming using Python'),
    ('CSE102', 'Data Structures & Algorithms',       4, 1, 'Dr. Sneha Patel',     55, 2, 'Tue/Thu 11:00-12:30', 'LH-102', 'Arrays, linked lists, trees, graphs'),
    ('CSE201', 'Database Management Systems',        3, 1, 'Dr. Rohan Das',       50, 3, 'Mon/Wed 14:00-15:30', 'LH-201', 'SQL, normalization, transactions'),
    ('CSE202', 'Operating Systems',                  3, 1, 'Dr. Meena Rao',       50, 3, 'Tue/Thu 09:00-10:30', 'LH-202', 'Process management, memory, file systems'),
    ('CSE301', 'Computer Networks',                  3, 1, 'Dr. Kiran Shah',      45, 5, 'Fri 09:00-12:00',     'LH-301', 'TCP/IP, routing, protocols'),
    ('CSE302', 'Software Engineering',               3, 1, 'Dr. Pooja Mishra',    45, 5, 'Mon/Wed 11:00-12:30', 'LH-302', 'SDLC, Agile, testing'),
    ('CSE401', 'Machine Learning',                   4, 1, 'Dr. Arjun Bose',      40, 7, 'Tue/Thu 14:00-15:30', 'LH-401', 'Supervised and unsupervised learning'),
    ('ECE101', 'Basic Electronics',                  3, 2, 'Dr. Sunil Gupta',     60, 1, 'Mon/Wed 10:00-11:30', 'LH-103', 'Diodes, transistors, op-amps'),
    ('ECE201', 'Digital Signal Processing',          3, 2, 'Dr. Asha Nambiar',    50, 3, 'Fri 13:00-16:00',     'LH-203', 'DFT, FFT, filters'),
    ('ME101',  'Engineering Mechanics',              3, 3, 'Dr. Vikram Singh',    60, 1, 'Tue/Thu 08:00-09:30', 'LH-104', 'Statics and dynamics'),
    ('MBA101', 'Principles of Management',           3, 5, 'Dr. Neha Joshi',      70, 1, 'Mon/Wed 16:00-17:30', 'LH-501', 'Classical management theories'),
    ('MBA201', 'Financial Accounting',               3, 5, 'Dr. Deepak Nair',     65, 2, 'Tue/Thu 16:00-17:30', 'LH-502', 'Balance sheets, P&L statements');

-- Timetable slots
INSERT OR IGNORE INTO Timetable (course_id, day_of_week, start_time, end_time, room) VALUES
    (1, 'Monday',    '09:00', '10:30', 'LH-101'),
    (1, 'Wednesday', '09:00', '10:30', 'LH-101'),
    (2, 'Tuesday',   '11:00', '12:30', 'LH-102'),
    (2, 'Thursday',  '11:00', '12:30', 'LH-102'),
    (3, 'Monday',    '14:00', '15:30', 'LH-201'),
    (3, 'Wednesday', '14:00', '15:30', 'LH-201'),
    (4, 'Tuesday',   '09:00', '10:30', 'LH-202'),
    (4, 'Thursday',  '09:00', '10:30', 'LH-202'),
    (5, 'Friday',    '09:00', '12:00', 'LH-301'),
    (7, 'Tuesday',   '14:00', '15:30', 'LH-401'),
    (7, 'Thursday',  '14:00', '15:30', 'LH-401');

-- ============================================================
-- KEY SQL QUERIES (Documented for Academic Reference)
-- ============================================================

-- Q1: INSERT — Register a new student
-- INSERT INTO Students (first_name, last_name, email, password_hash, phone, department_id)
-- VALUES ('Rahul', 'Sharma', 'rahul@example.com', '<hashed>', '9876543210', 1);

-- Q2: INSERT — Enroll student in a course
-- INSERT INTO Registrations (student_id, course_id) VALUES (1, 3);

-- Q3: SELECT — View all courses with seats available
-- SELECT * FROM vw_course_details WHERE seats_available > 0;

-- Q4: SELECT — View student's registered courses (JOIN)
-- SELECT * FROM vw_student_registrations WHERE student_id = 1 AND status = 'Enrolled';

-- Q5: UPDATE — Edit student profile
-- UPDATE Students SET phone = '9999999999', address = 'New Address' WHERE student_id = 1;

-- Q6: UPDATE — Drop a course
-- UPDATE Registrations SET status = 'Dropped' WHERE student_id = 1 AND course_id = 3;

-- Q7: DELETE — Admin removes a course
-- DELETE FROM Courses WHERE course_id = 3;

-- Q8: TRANSACTION — Safe enrollment
-- BEGIN TRANSACTION;
--   INSERT INTO Registrations (student_id, course_id) VALUES (1, 5);
--   UPDATE Courses SET enrolled_seats = enrolled_seats + 1 WHERE course_id = 5;
-- COMMIT;

-- Q9: JOIN — Students with their department and courses
-- SELECT s.first_name, s.last_name, d.dept_name, c.course_name, r.registered_at
-- FROM Students s
-- JOIN Departments d   ON s.department_id  = d.department_id
-- JOIN Registrations r ON s.student_id     = r.student_id
-- JOIN Courses c       ON r.course_id      = c.course_id
-- WHERE r.status = 'Enrolled';

-- Q10: AGGREGATE — Average marks per course
-- SELECT c.course_name, AVG(g.total_marks), MIN(g.total_marks), MAX(g.total_marks)
-- FROM Grades g JOIN Courses c ON g.course_id = c.course_id GROUP BY g.course_id;
