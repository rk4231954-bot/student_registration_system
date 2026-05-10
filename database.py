"""
database.py — Database helper layer for Student Registration System
Handles all SQL operations: connection, initialization, CRUD, queries.
"""

import sqlite3
import os
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(__file__), 'student_reg.db')
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), 'schema.sql')


# ── Connection management ─────────────────────────────────────────────────────

def get_connection():
    """Return a new SQLite connection with row_factory for dict-like access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


@contextmanager
def db_cursor():
    """Context manager: auto-commit on success, rollback on error."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ── Initialization ────────────────────────────────────────────────────────────

def init_db(app_password_hash_fn=None):
    """
    Create all tables from schema.sql and seed sample data.
    If app_password_hash_fn is provided, update the admin password hash.
    """
    conn = get_connection()
    with open(SCHEMA_PATH, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())
    conn.commit()

    # Update admin password to a real hash if provided
    if app_password_hash_fn:
        real_hash = app_password_hash_fn('Admin@123')
        conn.execute(
            "UPDATE Admin SET password_hash = ? WHERE username = 'admin'",
            (real_hash,)
        )
        conn.commit()

    conn.close()


# ── Student operations ────────────────────────────────────────────────────────

def create_student(first_name, last_name, email, password_hash,
                   phone, department_id, date_of_birth=None,
                   gender=None, address=None):
    with db_cursor() as cur:
        cur.execute("""
            INSERT INTO Students
                (first_name, last_name, email, password_hash, phone,
                 department_id, date_of_birth, gender, address)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (first_name, last_name, email, password_hash, phone,
              department_id, date_of_birth, gender, address))
        return cur.lastrowid


def get_student_by_email(email):
    with db_cursor() as cur:
        cur.execute("SELECT * FROM Students WHERE email = ?", (email,))
        row = cur.fetchone()
        return dict(row) if row else None


def get_student_by_id(student_id):
    with db_cursor() as cur:
        cur.execute("""
            SELECT s.*, d.dept_name, d.dept_code
            FROM Students s
            JOIN Departments d ON s.department_id = d.department_id
            WHERE s.student_id = ?
        """, (student_id,))
        row = cur.fetchone()
        return dict(row) if row else None


def update_student_profile(student_id, first_name, last_name, phone,
                            date_of_birth, gender, address):
    with db_cursor() as cur:
        cur.execute("""
            UPDATE Students SET
                first_name    = ?,
                last_name     = ?,
                phone         = ?,
                date_of_birth = ?,
                gender        = ?,
                address       = ?
            WHERE student_id = ?
        """, (first_name, last_name, phone, date_of_birth, gender,
              address, student_id))
        return cur.rowcount


def update_student_password(student_id, new_hash):
    with db_cursor() as cur:
        cur.execute(
            "UPDATE Students SET password_hash = ? WHERE student_id = ?",
            (new_hash, student_id)
        )


def get_all_students():
    with db_cursor() as cur:
        cur.execute("SELECT * FROM vw_student_details ORDER BY full_name")
        return [dict(r) for r in cur.fetchall()]


def search_students(query):
    q = f"%{query}%"
    with db_cursor() as cur:
        cur.execute("""
            SELECT * FROM vw_student_details
            WHERE full_name LIKE ? OR email LIKE ? OR dept_name LIKE ?
            ORDER BY full_name
        """, (q, q, q))
        return [dict(r) for r in cur.fetchall()]


def deactivate_student(student_id):
    with db_cursor() as cur:
        cur.execute(
            "UPDATE Students SET is_active = 0 WHERE student_id = ?",
            (student_id,)
        )


# ── Department operations ─────────────────────────────────────────────────────

def get_all_departments():
    with db_cursor() as cur:
        cur.execute("SELECT * FROM Departments ORDER BY dept_name")
        return [dict(r) for r in cur.fetchall()]


# ── Course operations ─────────────────────────────────────────────────────────

def get_all_courses(semester=None, department_id=None, search=None):
    conditions = ["c.is_active = 1"]
    params = []

    if semester:
        conditions.append("c.semester = ?")
        params.append(semester)
    if department_id:
        conditions.append("c.department_id = ?")
        params.append(department_id)
    if search:
        conditions.append("(c.course_name LIKE ? OR c.course_code LIKE ? OR c.instructor LIKE ?)")
        q = f"%{search}%"
        params.extend([q, q, q])

    where = " AND ".join(conditions)
    with db_cursor() as cur:
        cur.execute(f"""
            SELECT c.*, d.dept_name,
                   (c.max_seats - c.enrolled_seats) AS seats_available
            FROM Courses c
            JOIN Departments d ON c.department_id = d.department_id
            WHERE {where}
            ORDER BY c.semester, c.course_code
        """, params)
        return [dict(r) for r in cur.fetchall()]


def get_course_by_id(course_id):
    with db_cursor() as cur:
        cur.execute("""
            SELECT c.*, d.dept_name,
                   (c.max_seats - c.enrolled_seats) AS seats_available
            FROM Courses c
            JOIN Departments d ON c.department_id = d.department_id
            WHERE c.course_id = ?
        """, (course_id,))
        row = cur.fetchone()
        return dict(row) if row else None


def create_course(course_code, course_name, credits, department_id,
                  instructor, max_seats, semester, description, schedule, room):
    with db_cursor() as cur:
        cur.execute("""
            INSERT INTO Courses
                (course_code, course_name, credits, department_id,
                 instructor, max_seats, semester, description, schedule, room)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (course_code, course_name, credits, department_id,
              instructor, max_seats, semester, description, schedule, room))
        return cur.lastrowid


def update_course(course_id, course_name, credits, instructor,
                  max_seats, description, schedule, room):
    with db_cursor() as cur:
        cur.execute("""
            UPDATE Courses SET
                course_name = ?, credits = ?, instructor = ?,
                max_seats = ?, description = ?, schedule = ?, room = ?
            WHERE course_id = ?
        """, (course_name, credits, instructor, max_seats,
              description, schedule, room, course_id))


def delete_course(course_id):
    with db_cursor() as cur:
        cur.execute(
            "UPDATE Courses SET is_active = 0 WHERE course_id = ?",
            (course_id,)
        )


# ── Registration operations ───────────────────────────────────────────────────

def enroll_student(student_id, course_id):
    """
    Enroll a student in a course. Returns ('ok', reg_id) or ('error', message).
    Uses a transaction to ensure seat count consistency.
    """
    conn = get_connection()
    try:
        conn.execute("BEGIN")

        # Check seats
        cur = conn.execute(
            "SELECT max_seats, enrolled_seats FROM Courses WHERE course_id = ? AND is_active = 1",
            (course_id,)
        )
        course = cur.fetchone()
        if not course:
            conn.rollback()
            return ('error', 'Course not found or inactive.')
        if course['enrolled_seats'] >= course['max_seats']:
            conn.rollback()
            return ('error', 'No seats available. Course is full.')

        # Check duplicate (UNIQUE constraint backup)
        cur = conn.execute(
            "SELECT status FROM Registrations WHERE student_id = ? AND course_id = ?",
            (student_id, course_id)
        )
        existing = cur.fetchone()
        if existing:
            if existing['status'] == 'Enrolled':
                conn.rollback()
                return ('error', 'Already enrolled in this course.')
            elif existing['status'] == 'Dropped':
                # Re-enroll
                conn.execute(
                    "UPDATE Registrations SET status = 'Enrolled', dropped_at = NULL WHERE student_id = ? AND course_id = ?",
                    (student_id, course_id)
                )
                conn.execute(
                    "UPDATE Courses SET enrolled_seats = enrolled_seats + 1 WHERE course_id = ?",
                    (course_id,)
                )
                conn.commit()
                return ('ok', 're-enrolled')

        cur = conn.execute(
            "INSERT INTO Registrations (student_id, course_id) VALUES (?, ?)",
            (student_id, course_id)
        )
        reg_id = cur.lastrowid
        conn.commit()
        return ('ok', reg_id)

    except sqlite3.IntegrityError as e:
        conn.rollback()
        return ('error', 'Duplicate registration detected.')
    except Exception as e:
        conn.rollback()
        return ('error', str(e))
    finally:
        conn.close()


def drop_course(student_id, course_id):
    with db_cursor() as cur:
        cur.execute("""
            UPDATE Registrations
            SET status = 'Dropped'
            WHERE student_id = ? AND course_id = ? AND status = 'Enrolled'
        """, (student_id, course_id))
        return cur.rowcount


def get_student_registrations(student_id, status='Enrolled'):
    with db_cursor() as cur:
        cur.execute("""
            SELECT * FROM vw_student_registrations
            WHERE student_id = ? AND status = ?
            ORDER BY registered_at DESC
        """, (student_id, status))
        return [dict(r) for r in cur.fetchall()]


def get_all_registrations():
    with db_cursor() as cur:
        cur.execute("""
            SELECT * FROM vw_student_registrations
            ORDER BY registered_at DESC
        """)
        return [dict(r) for r in cur.fetchall()]


def is_enrolled(student_id, course_id):
    with db_cursor() as cur:
        cur.execute("""
            SELECT registration_id FROM Registrations
            WHERE student_id = ? AND course_id = ? AND status = 'Enrolled'
        """, (student_id, course_id))
        return cur.fetchone() is not None


# ── Attendance operations ─────────────────────────────────────────────────────

def mark_attendance(student_id, course_id, date, status, marked_by, remarks=''):
    with db_cursor() as cur:
        cur.execute("""
            INSERT INTO Attendance (student_id, course_id, date, status, marked_by, remarks)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(student_id, course_id, date)
            DO UPDATE SET status = excluded.status, remarks = excluded.remarks
        """, (student_id, course_id, date, status, marked_by, remarks))


def get_attendance_summary(student_id):
    with db_cursor() as cur:
        cur.execute("""
            SELECT * FROM vw_attendance_summary WHERE student_id = ?
        """, (student_id,))
        return [dict(r) for r in cur.fetchall()]


def get_course_attendance(course_id, date=None):
    with db_cursor() as cur:
        if date:
            cur.execute("""
                SELECT a.*, s.first_name || ' ' || s.last_name AS student_name, s.email
                FROM Attendance a
                JOIN Students s ON a.student_id = s.student_id
                WHERE a.course_id = ? AND a.date = ?
                ORDER BY student_name
            """, (course_id, date))
        else:
            cur.execute("""
                SELECT * FROM vw_attendance_summary WHERE course_id = ?
                ORDER BY student_name
            """, (course_id,))
        return [dict(r) for r in cur.fetchall()]


# ── Grade operations ──────────────────────────────────────────────────────────

def update_grades(student_id, course_id, internal_marks, external_marks):
    with db_cursor() as cur:
        cur.execute("""
            INSERT INTO Grades (student_id, course_id, internal_marks, external_marks)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(student_id, course_id)
            DO UPDATE SET
                internal_marks = excluded.internal_marks,
                external_marks = excluded.external_marks,
                updated_at     = datetime('now')
        """, (student_id, course_id, internal_marks, external_marks))


def get_student_grades(student_id):
    with db_cursor() as cur:
        cur.execute("""
            SELECT g.*, c.course_code, c.course_name, c.credits
            FROM Grades g
            JOIN Courses c ON g.course_id = c.course_id
            WHERE g.student_id = ?
            ORDER BY c.course_code
        """, (student_id,))
        return [dict(r) for r in cur.fetchall()]


def get_student_gpa(student_id):
    with db_cursor() as cur:
        cur.execute(
            "SELECT * FROM vw_student_gpa WHERE student_id = ?",
            (student_id,)
        )
        row = cur.fetchone()
        return dict(row) if row else None


def get_course_grades(course_id):
    with db_cursor() as cur:
        cur.execute("""
            SELECT g.*, s.first_name || ' ' || s.last_name AS student_name, s.email
            FROM Grades g
            JOIN Students s ON g.student_id = s.student_id
            WHERE g.course_id = ?
            ORDER BY student_name
        """, (course_id,))
        return [dict(r) for r in cur.fetchall()]


# ── Timetable operations ──────────────────────────────────────────────────────

def get_student_timetable(student_id):
    """Return timetable slots for all courses a student is enrolled in."""
    with db_cursor() as cur:
        cur.execute("""
            SELECT t.*, c.course_code, c.course_name, c.instructor, c.credits
            FROM Timetable t
            JOIN Courses c ON t.course_id = c.course_id
            WHERE t.course_id IN (
                SELECT course_id FROM Registrations
                WHERE student_id = ? AND status = 'Enrolled'
            )
            ORDER BY
                CASE t.day_of_week
                    WHEN 'Monday'    THEN 1
                    WHEN 'Tuesday'   THEN 2
                    WHEN 'Wednesday' THEN 3
                    WHEN 'Thursday'  THEN 4
                    WHEN 'Friday'    THEN 5
                    WHEN 'Saturday'  THEN 6
                END,
                t.start_time
        """, (student_id,))
        return [dict(r) for r in cur.fetchall()]


def get_full_timetable():
    with db_cursor() as cur:
        cur.execute("""
            SELECT t.*, c.course_code, c.course_name, c.instructor, c.credits,
                   d.dept_name
            FROM Timetable t
            JOIN Courses c ON t.course_id = c.course_id
            JOIN Departments d ON c.department_id = d.department_id
            ORDER BY
                CASE t.day_of_week
                    WHEN 'Monday'    THEN 1 WHEN 'Tuesday'   THEN 2
                    WHEN 'Wednesday' THEN 3 WHEN 'Thursday'  THEN 4
                    WHEN 'Friday'    THEN 5 WHEN 'Saturday'  THEN 6
                END, t.start_time
        """)
        return [dict(r) for r in cur.fetchall()]


# ── Audit log ─────────────────────────────────────────────────────────────────

def log_action(user_type, user_id, action, target_table=None,
               target_id=None, details=None, ip_address=None):
    with db_cursor() as cur:
        cur.execute("""
            INSERT INTO AuditLog
                (user_type, user_id, action, target_table, target_id, details, ip_address)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_type, user_id, action, target_table, target_id, details, ip_address))


def get_audit_log(limit=100, user_type=None, action=None):
    conditions = []
    params = []
    if user_type:
        conditions.append("user_type = ?")
        params.append(user_type)
    if action:
        conditions.append("action = ?")
        params.append(action)
    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
    params.append(limit)
    with db_cursor() as cur:
        cur.execute(f"""
            SELECT * FROM AuditLog {where}
            ORDER BY logged_at DESC LIMIT ?
        """, params)
        return [dict(r) for r in cur.fetchall()]


# ── Admin operations ──────────────────────────────────────────────────────────

def get_admin_by_username(username):
    with db_cursor() as cur:
        cur.execute("SELECT * FROM Admin WHERE username = ?", (username,))
        row = cur.fetchone()
        return dict(row) if row else None


def get_dashboard_stats():
    """Return aggregate statistics for the admin dashboard."""
    with db_cursor() as cur:
        stats = {}
        cur.execute("SELECT COUNT(*) AS cnt FROM Students WHERE is_active = 1")
        stats['total_students'] = cur.fetchone()['cnt']
        cur.execute("SELECT COUNT(*) AS cnt FROM Courses WHERE is_active = 1")
        stats['total_courses'] = cur.fetchone()['cnt']
        cur.execute("SELECT COUNT(*) AS cnt FROM Registrations WHERE status = 'Enrolled'")
        stats['total_enrollments'] = cur.fetchone()['cnt']
        cur.execute("SELECT COUNT(*) AS cnt FROM Departments")
        stats['total_departments'] = cur.fetchone()['cnt']
        cur.execute("""
            SELECT COUNT(*) AS cnt FROM Registrations
            WHERE status = 'Enrolled'
            AND date(registered_at) = date('now')
        """)
        stats['today_enrollments'] = cur.fetchone()['cnt']
        cur.execute("""
            SELECT COUNT(*) AS cnt FROM Students
            WHERE date(created_at) = date('now') AND is_active = 1
        """)
        stats['today_registrations'] = cur.fetchone()['cnt']
        return stats


def get_student_report(student_id):
    """Full report: profile + courses + grades + attendance + GPA."""
    report = {}
    report['student']    = get_student_by_id(student_id)
    report['courses']    = get_student_registrations(student_id)
    report['grades']     = get_student_grades(student_id)
    report['gpa']        = get_student_gpa(student_id)
    report['attendance'] = get_attendance_summary(student_id)
    return report
