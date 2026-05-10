# Student Online Registration System
### Complete DBMS Project — Python Flask + SQLite + HTML/CSS

---

## Project Structure

```
student_registration_system/
├── app.py                   # Flask application — all routes & logic
├── database.py              # Database helper layer (all SQL operations)
├── schema.sql               # Complete SQL schema: tables, triggers, views
├── requirements.txt         # Python dependencies
├── student_reg.db           # SQLite database (auto-created on first run)
│
├── static/
│   ├── css/style.css        # Full design system (CSS variables, components)
│   └── js/main.js           # Frontend interactivity
│
└── templates/
    ├── base.html            # Base layout (sidebar, topbar, flash messages)
    ├── index.html           # Landing page
    ├── login.html           # Student login
    ├── register.html        # Student registration
    ├── dashboard.html       # Student dashboard
    ├── courses.html         # Browse & enroll in courses
    ├── my_courses.html      # My enrolled/dropped courses
    ├── profile.html         # Profile edit & password change
    ├── grades.html          # Grades & GPA viewer
    ├── attendance.html      # Attendance tracker
    ├── timetable.html       # Auto-generated timetable
    ├── report.html          # Full academic report + CSV export
    ├── errors/
    │   ├── 404.html
    │   └── 500.html
    └── admin/
        ├── login.html           # Admin login
        ├── dashboard.html       # Admin overview with stats
        ├── students.html        # Student list & search
        ├── student_detail.html  # Individual student detail
        ├── courses.html         # Course CRUD (add/edit/delete)
        ├── registrations.html   # All registration records
        ├── grades.html          # Grade management (select course)
        ├── course_grades.html   # Enter marks per student
        ├── attendance.html      # Attendance management (select course)
        ├── mark_attendance.html # Mark attendance per session
        ├── audit.html           # System audit log
        └── reports.html         # Generate/export student reports
```

---

## Database Design (3NF Normalized)

### Tables

| Table          | Key Columns                                            | Purpose                        |
|----------------|-------------------------------------------------------|--------------------------------|
| `Departments`  | `department_id`, `dept_name`, `dept_code`, `hod_name` | Reference/lookup               |
| `Students`     | `student_id`, `email`, `password_hash`, `department_id`| Student accounts               |
| `Admin`        | `admin_id`, `username`, `password_hash`               | Admin accounts                 |
| `Courses`      | `course_id`, `course_code`, `credits`, `department_id`| Course catalogue               |
| `Registrations`| `registration_id`, `student_id`, `course_id`, `status`| Bridge table (M:M)             |
| `Attendance`   | `attendance_id`, `student_id`, `course_id`, `date`    | Per-class attendance           |
| `Grades`       | `grade_id`, `student_id`, `course_id`, `internal_marks`| Marks & computed grades       |
| `Timetable`    | `slot_id`, `course_id`, `day_of_week`, `start_time`   | Weekly schedule                |
| `AuditLog`     | `log_id`, `user_type`, `action`, `logged_at`          | Full action audit trail        |

### Normalization
- **1NF**: All attributes atomic; no repeating groups
- **2NF**: All non-key attributes fully functionally dependent on primary key
- **3NF**: No transitive dependencies (e.g., `dept_name` stored in `Departments`, referenced by FK only)

### Constraints Used
- `PRIMARY KEY` — all tables
- `FOREIGN KEY` with `ON DELETE CASCADE` — Registrations, Attendance, Grades
- `UNIQUE` — email, course_code, (student_id, course_id) in Registrations
- `NOT NULL` — all critical fields
- `CHECK` — gender enum, credits range (1–6), semester range (1–8), marks ranges

### Triggers (7 total)
1. `trg_increment_seats` — increments `enrolled_seats` on enrollment
2. `trg_decrement_seats` — decrements `enrolled_seats` on drop
3. `trg_student_updated` — auto-updates `updated_at` on profile change
4. `trg_init_grades` — auto-creates a Grades row when student enrolls
5. `trg_audit_registration` — logs every enrollment to AuditLog
6. `trg_audit_drop` — logs every course drop to AuditLog
7. (Application-level) — login/logout/profile changes logged via `db.log_action()`

### Views (5 total)
- `vw_student_details` — Student + Department JOIN
- `vw_course_details` — Course + Department + seat availability
- `vw_student_registrations` — Student + Course JOIN (the main JOIN query)
- `vw_student_gpa` — Weighted GPA calculation via aggregation
- `vw_attendance_summary` — Per-student per-course attendance percentage

---

## DBMS Concepts Covered

| Concept             | Where Used                                                    |
|---------------------|---------------------------------------------------------------|
| ER Diagram          | See diagram below                                             |
| Normalization (3NF) | All 9 tables designed in 3NF                                  |
| Primary Keys        | Every table                                                   |
| Foreign Keys        | Registrations, Attendance, Grades, Timetable                  |
| NOT NULL / UNIQUE   | Email, course_code, registration uniqueness                   |
| CHECK constraints   | Gender, semester, credits, marks bounds                       |
| Triggers            | 7 database-level triggers for automation                      |
| Transactions        | `enroll_student()` uses explicit BEGIN/COMMIT/ROLLBACK        |
| Indexing            | 8 indexes on FK columns and frequently queried fields         |
| Views               | 5 views including JOIN, GROUP BY, aggregate queries           |
| Stored Logic        | Computed columns for `total_marks`, `grade`, `grade_points`   |
| Audit Trail         | Every user action tracked in `AuditLog`                       |

---

## ER Diagram (Text Representation)

```
Departments (1) ──────< (N) Students
Departments (1) ──────< (N) Courses

Students (N) >────────< (N) Courses
             via Registrations
             (student_id FK, course_id FK, status, registered_at)

Students (N) >────────< (N) Courses
             via Attendance
             (student_id FK, course_id FK, date, status)

Students (N) >────────< (N) Courses
             via Grades
             (student_id FK, course_id FK, internal_marks, external_marks)

Courses (1) ──────────< (N) Timetable

Admin ────────────────── AuditLog (admin_id referenced)
Students ─────────────── AuditLog (student_id referenced)
```

---

## Step-by-Step Setup & Execution

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Step 1 — Install Dependencies

```bash
cd student_registration_system
pip install -r requirements.txt
```

### Step 2 — Run the Application

```bash
python app.py
```

The server starts at: **http://127.0.0.1:5000**

> The SQLite database (`student_reg.db`) and all tables are **auto-created** on first run.
> Sample data (departments, courses, timetable) is seeded automatically.

### Step 3 — Access the Application

| Role    | URL                             | Default Credentials         |
|---------|---------------------------------|-----------------------------|
| Student | http://127.0.0.1:5000/register  | Register a new account      |
| Student | http://127.0.0.1:5000/login     | Use your registered email   |
| Admin   | http://127.0.0.1:5000/admin/login | `admin` / `Admin@123`     |

---

## Feature Walkthrough

### Student Flow
1. Go to `/register` → Create account (fill name, email, department, password)
2. Login at `/login`
3. `Dashboard` → See enrolled courses, GPA, attendance overview
4. `Browse Courses` → Search/filter by department or semester → Click **Enroll**
5. `My Courses` → View enrolled courses → Click **Drop** to withdraw
6. `Grades` → See internal/external marks, letter grade, CGPA
7. `Attendance` → Course-wise attendance with 75% threshold warning
8. `Timetable` → Auto-generated weekly schedule
9. `My Report` → Full academic summary → **Export CSV**
10. `Profile` → Edit personal info, change password

### Admin Flow
1. Login at `/admin/login` (username: `admin`, password: `Admin@123`)
2. `Dashboard` → System stats, recent activity
3. `Students` → Search, view detail, deactivate accounts
4. `Courses` → Add new course (modal form), edit, remove
5. `Registrations` → View all student-course registrations
6. `Grades` → Select course → Enter internal + external marks per student
7. `Attendance` → Select course + date → Mark Present/Absent/Late/Excused
8. `Reports` → Generate full student report, export CSV
9. `Audit Log` → Filter by action type or user type

---

## Security Features

- **Password Hashing**: Werkzeug `PBKDF2-SHA256` with 600,000 iterations
- **Session Management**: Flask server-side sessions with `HttpOnly` cookies
- **CSRF Protection**: Form POST for all state-changing operations
- **Auth Guards**: `@login_required` and `@admin_required` decorators on all protected routes
- **SQL Injection Prevention**: Parameterized queries throughout (`?` placeholders)
- **Duplicate Prevention**: DB-level `UNIQUE(student_id, course_id)` constraint
- **Seat Overflow Prevention**: Transaction-based enrollment with seat check

---

## Key SQL Queries Reference

```sql
-- 1. INSERT: Register student
INSERT INTO Students (first_name, last_name, email, password_hash, phone, department_id)
VALUES ('Rahul', 'Sharma', 'rahul@uni.edu', '<hash>', '9876543210', 1);

-- 2. INSERT: Enroll in course
INSERT INTO Registrations (student_id, course_id) VALUES (1, 3);

-- 3. SELECT: All available courses with seats
SELECT * FROM vw_course_details WHERE seats_available > 0;

-- 4. SELECT + JOIN: Student's enrolled courses
SELECT * FROM vw_student_registrations WHERE student_id = 1 AND status = 'Enrolled';

-- 5. UPDATE: Edit profile
UPDATE Students SET phone = '9999999999' WHERE student_id = 1;

-- 6. UPDATE: Drop course
UPDATE Registrations SET status = 'Dropped' WHERE student_id=1 AND course_id=3;

-- 7. DELETE: Remove course (soft delete)
UPDATE Courses SET is_active = 0 WHERE course_id = 3;

-- 8. JOIN: Full student-department-course report
SELECT s.first_name, d.dept_name, c.course_name, r.registered_at
FROM Students s
JOIN Departments d   ON s.department_id = d.department_id
JOIN Registrations r ON s.student_id    = r.student_id
JOIN Courses c       ON r.course_id     = c.course_id
WHERE r.status = 'Enrolled';

-- 9. AGGREGATE: Student GPA
SELECT * FROM vw_student_gpa WHERE student_id = 1;

-- 10. TRANSACTION: Safe enrollment
BEGIN TRANSACTION;
  INSERT INTO Registrations (student_id, course_id) VALUES (1, 5);
  UPDATE Courses SET enrolled_seats = enrolled_seats + 1 WHERE course_id = 5;
COMMIT;
```

---

## Technologies Used

| Layer     | Technology                        |
|-----------|-----------------------------------|
| Frontend  | HTML5, CSS3 (custom design system), Vanilla JavaScript |
| Backend   | Python 3, Flask 3.0               |
| Database  | SQLite 3 (schema compatible with MySQL) |
| Auth      | Werkzeug (PBKDF2-SHA256 hashing)  |
| Fonts     | Google Fonts: DM Serif Display, DM Sans, JetBrains Mono |
| Export    | Python `csv` module               |

---

*DBMS Project — Student Online Registration System · Academic Year 2024–25*
