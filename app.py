"""
app.py — Main Flask application for Student Online Registration System
Handles all routes: auth, student, admin, attendance, grades, timetable, reports.
"""

from flask import (Flask, render_template, request, redirect,
                   url_for, session, flash, jsonify, make_response)
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
import re
import database as db
import os
import csv
import io

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'srs-dev-secret-key-change-in-prod')
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# ── Bootstrap DB on first run ─────────────────────────────────────────────────
with app.app_context():
    db.init_db(app_password_hash_fn=generate_password_hash)


# ── Decorators ────────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'student_id' not in session:
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Admin access required.', 'danger')
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated


def get_ip():
    return request.headers.get('X-Forwarded-For', request.remote_addr)


# ── Context processor — inject current year into all templates ────────────────

@app.context_processor
def inject_globals():
    return {'current_year': datetime.now().year,
            'now': datetime.now()}


# ═══════════════════════════════════════════════════════════════════════════════
#  PUBLIC ROUTES
# ═══════════════════════════════════════════════════════════════════════════════

@app.route('/')
def index():
    if 'student_id' in session:
        return redirect(url_for('dashboard'))
    if 'admin_id' in session:
        return redirect(url_for('admin_dashboard'))
    stats = db.get_dashboard_stats()
    courses = db.get_all_courses()[:6]          # Show 6 featured courses
    return render_template('index.html', stats=stats, courses=courses)


# ── Student Registration ──────────────────────────────────────────────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'student_id' in session:
        return redirect(url_for('dashboard'))

    departments = db.get_all_departments()

    if request.method == 'POST':
        first_name    = request.form.get('first_name', '').strip()
        last_name     = request.form.get('last_name', '').strip()
        email         = request.form.get('email', '').strip().lower()
        password      = request.form.get('password', '')
        confirm_pass  = request.form.get('confirm_password', '')
        phone         = request.form.get('phone', '').strip()
        department_id = request.form.get('department_id', '')
        date_of_birth = request.form.get('date_of_birth', '')
        gender        = request.form.get('gender', '')
        address       = request.form.get('address', '').strip()

        # ── Validation ────────────────────────────────────────────────────────
        errors = []
        if not all([first_name, last_name, email, password, phone, department_id]):
            errors.append('All required fields must be filled.')
        if phone and not re.fullmatch(r'\d{10}', phone):
            errors.append('Invalid phone number. Must be exactly 10 digits.')
        if password != confirm_pass:
            errors.append('Passwords do not match.')
        if len(password) < 8:
            errors.append('Password must be at least 8 characters.')
        if db.get_student_by_email(email):
            errors.append('An account with this email already exists.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('register.html', departments=departments,
                                   form=request.form)

        password_hash = generate_password_hash(password)
        student_id = db.create_student(
            first_name, last_name, email, password_hash,
            phone, int(department_id), date_of_birth or None,
            gender or None, address or None
        )

        db.log_action('Student', student_id, 'REGISTER',
                      'Students', student_id,
                      f'New student registered: {email}', get_ip())

        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html', departments=departments, form={})


# ── Student Login / Logout ────────────────────────────────────────────────────

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'student_id' in session:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        email    = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        student = db.get_student_by_email(email)
        if student and student['is_active'] and \
                check_password_hash(student['password_hash'], password):
            session.clear()
            session['student_id']   = student['student_id']
            session['student_name'] = f"{student['first_name']} {student['last_name']}"
            session['student_email'] = student['email']

            db.log_action('Student', student['student_id'], 'LOGIN',
                          details=f"Login from {get_ip()}", ip_address=get_ip())

            flash(f"Welcome back, {student['first_name']}!", 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    if 'student_id' in session:
        db.log_action('Student', session['student_id'], 'LOGOUT',
                      ip_address=get_ip())
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


# ═══════════════════════════════════════════════════════════════════════════════
#  STUDENT ROUTES  (login required)
# ═══════════════════════════════════════════════════════════════════════════════

@app.route('/dashboard')
@login_required
def dashboard():
    student_id   = session['student_id']
    student      = db.get_student_by_id(student_id)
    enrollments  = db.get_student_registrations(student_id, 'Enrolled')
    gpa_data     = db.get_student_gpa(student_id)
    attendance   = db.get_attendance_summary(student_id)
    recent_audit = db.get_audit_log(limit=5, user_type='Student')

    # Compute overall attendance %
    total_pct = 0
    if attendance:
        total_pct = round(
            sum(a['attendance_pct'] for a in attendance) / len(attendance), 1
        )

    return render_template('dashboard.html',
                           student=student,
                           enrollments=enrollments,
                           gpa_data=gpa_data,
                           attendance=attendance,
                           overall_attendance=total_pct,
                           recent_audit=recent_audit)


# ── Course Browsing & Enrollment ──────────────────────────────────────────────

@app.route('/courses')
@login_required
def courses():
    student_id  = session['student_id']
    search      = request.args.get('q', '')
    semester    = request.args.get('semester', '')
    dept_id     = request.args.get('dept', '')
    departments = db.get_all_departments()

    all_courses = db.get_all_courses(
        semester=int(semester) if semester else None,
        department_id=int(dept_id) if dept_id else None,
        search=search if search else None
    )

    # Mark which courses the student is already enrolled in
    enrolled_ids = {r['course_id']
                    for r in db.get_student_registrations(student_id, 'Enrolled')}
    for c in all_courses:
        c['is_enrolled'] = c['course_id'] in enrolled_ids

    return render_template('courses.html',
                           courses=all_courses,
                           departments=departments,
                           search=search,
                           selected_sem=semester,
                           selected_dept=dept_id)


@app.route('/courses/enroll/<int:course_id>', methods=['POST'])
@login_required
def enroll(course_id):
    student_id = session['student_id']
    status, result = db.enroll_student(student_id, course_id)
    if status == 'ok':
        flash('Successfully enrolled in course!', 'success')
    else:
        flash(result, 'danger')
    return redirect(url_for('courses'))


@app.route('/courses/drop/<int:course_id>', methods=['POST'])
@login_required
def drop_course(course_id):
    student_id = session['student_id']
    rows = db.drop_course(student_id, course_id)
    if rows:
        flash('Course dropped successfully.', 'info')
    else:
        flash('Could not drop course. You may not be enrolled.', 'danger')
    return redirect(url_for('my_courses'))


@app.route('/my-courses')
@login_required
def my_courses():
    student_id  = session['student_id']
    enrolled    = db.get_student_registrations(student_id, 'Enrolled')
    dropped     = db.get_student_registrations(student_id, 'Dropped')
    return render_template('my_courses.html',
                           enrolled=enrolled, dropped=dropped)


# ── Profile ───────────────────────────────────────────────────────────────────

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    student_id  = session['student_id']
    student     = db.get_student_by_id(student_id)
    departments = db.get_all_departments()

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'update_profile':
            first_name    = request.form.get('first_name', '').strip()
            last_name     = request.form.get('last_name', '').strip()
            phone         = request.form.get('phone', '').strip()
            date_of_birth = request.form.get('date_of_birth', '')
            gender        = request.form.get('gender', '')
            address       = request.form.get('address', '').strip()

            if not all([first_name, last_name, phone]):
                flash('Name and phone are required.', 'danger')
            elif not re.fullmatch(r'\d{10}', phone):
                flash('Invalid phone number. Must be exactly 10 digits.', 'danger')
            else:
                db.update_student_profile(student_id, first_name, last_name,
                                          phone, date_of_birth, gender, address)
                session['student_name'] = f"{first_name} {last_name}"
                db.log_action('Student', student_id, 'UPDATE_PROFILE',
                              'Students', student_id, 'Profile updated', get_ip())
                flash('Profile updated successfully.', 'success')
                return redirect(url_for('profile'))

        elif action == 'change_password':
            current_pw  = request.form.get('current_password', '')
            new_pw      = request.form.get('new_password', '')
            confirm_pw  = request.form.get('confirm_password', '')

            if not check_password_hash(student['password_hash'], current_pw):
                flash('Current password is incorrect.', 'danger')
            elif new_pw != confirm_pw:
                flash('New passwords do not match.', 'danger')
            elif len(new_pw) < 8:
                flash('Password must be at least 8 characters.', 'danger')
            else:
                db.update_student_password(student_id, generate_password_hash(new_pw))
                db.log_action('Student', student_id, 'CHANGE_PASSWORD',
                              ip_address=get_ip())
                flash('Password changed successfully.', 'success')
                return redirect(url_for('profile'))

    return render_template('profile.html',
                           student=student, departments=departments)


# ── Grades ────────────────────────────────────────────────────────────────────

@app.route('/grades')
@login_required
def grades():
    student_id = session['student_id']
    grades     = db.get_student_grades(student_id)
    gpa_data   = db.get_student_gpa(student_id)
    return render_template('grades.html', grades=grades, gpa_data=gpa_data)


# ── Attendance ────────────────────────────────────────────────────────────────

@app.route('/attendance')
@login_required
def attendance():
    student_id = session['student_id']
    summary    = db.get_attendance_summary(student_id)
    return render_template('attendance.html', summary=summary)


# ── Timetable ─────────────────────────────────────────────────────────────────

@app.route('/timetable')
@login_required
def timetable():
    student_id = session['student_id']
    slots      = db.get_student_timetable(student_id)
    days       = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
    # Organize slots by day
    timetable_by_day = {day: [] for day in days}
    for slot in slots:
        timetable_by_day[slot['day_of_week']].append(slot)
    return render_template('timetable.html',
                           timetable_by_day=timetable_by_day, days=days)


# ── Student Report ────────────────────────────────────────────────────────────

@app.route('/report')
@login_required
def student_report():
    student_id = session['student_id']
    report     = db.get_student_report(student_id)
    return render_template('report.html', report=report)


@app.route('/report/export')
@login_required
def export_report():
    """Export student report as CSV."""
    student_id = session['student_id']
    report     = db.get_student_report(student_id)
    student    = report['student']

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(['STUDENT REPORT'])
    writer.writerow(['Name', f"{student['first_name']} {student['last_name']}"])
    writer.writerow(['Email', student['email']])
    writer.writerow(['Department', student['dept_name']])
    writer.writerow([])

    writer.writerow(['COURSES ENROLLED'])
    writer.writerow(['Course Code', 'Course Name', 'Credits', 'Instructor', 'Status'])
    for c in report['courses']:
        writer.writerow([c['course_code'], c['course_name'],
                         c['credits'], c['instructor'], c['status']])
    writer.writerow([])

    writer.writerow(['GRADES'])
    writer.writerow(['Course Code', 'Course Name', 'Internal', 'External', 'Total', 'Grade'])
    for g in report['grades']:
        writer.writerow([g['course_code'], g['course_name'],
                         g['internal_marks'], g['external_marks'],
                         g['total_marks'], g['grade']])
    if report['gpa']:
        writer.writerow(['CGPA', report['gpa']['cgpa']])
    writer.writerow([])

    writer.writerow(['ATTENDANCE'])
    writer.writerow(['Course', 'Total Classes', 'Present', 'Attendance %'])
    for a in report['attendance']:
        writer.writerow([a['course_name'], a['total_classes'],
                         a['present_count'], a['attendance_pct']])

    output.seek(0)
    resp = make_response(output.getvalue())
    resp.headers['Content-Type'] = 'text/csv'
    resp.headers['Content-Disposition'] = \
        f'attachment; filename=report_{student_id}.csv'
    return resp


# ═══════════════════════════════════════════════════════════════════════════════
#  ADMIN ROUTES
# ═══════════════════════════════════════════════════════════════════════════════

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if 'admin_id' in session:
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        admin = db.get_admin_by_username(username)
        if admin and check_password_hash(admin['password_hash'], password):
            session.clear()
            session['admin_id']   = admin['admin_id']
            session['admin_name'] = admin['full_name']
            session['is_super']   = bool(admin['is_super_admin'])

            db.log_action('Admin', admin['admin_id'], 'ADMIN_LOGIN',
                          details=f"Admin login from {get_ip()}", ip_address=get_ip())

            flash(f"Welcome, {admin['full_name']}!", 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid admin credentials.', 'danger')

    return render_template('admin/login.html')


@app.route('/admin/logout')
def admin_logout():
    if 'admin_id' in session:
        db.log_action('Admin', session['admin_id'], 'ADMIN_LOGOUT',
                      ip_address=get_ip())
    session.clear()
    flash('Admin logged out.', 'info')
    return redirect(url_for('admin_login'))


@app.route('/admin')
@admin_required
def admin_dashboard():
    stats = db.get_dashboard_stats()
    audit = db.get_audit_log(limit=10)
    return render_template('admin/dashboard.html', stats=stats, audit=audit)


# ── Admin: Students ───────────────────────────────────────────────────────────

@app.route('/admin/students')
@admin_required
def admin_students():
    query    = request.args.get('q', '')
    students = db.search_students(query) if query else db.get_all_students()
    return render_template('admin/students.html', students=students, query=query)


@app.route('/admin/students/<int:student_id>')
@admin_required
def admin_student_detail(student_id):
    report = db.get_student_report(student_id)
    return render_template('admin/student_detail.html', report=report)


@app.route('/admin/students/<int:student_id>/deactivate', methods=['POST'])
@admin_required
def admin_deactivate_student(student_id):
    db.deactivate_student(student_id)
    db.log_action('Admin', session['admin_id'], 'DEACTIVATE_STUDENT',
                  'Students', student_id, ip_address=get_ip())
    flash('Student account deactivated.', 'warning')
    return redirect(url_for('admin_students'))


# ── Admin: Courses ────────────────────────────────────────────────────────────

@app.route('/admin/courses')
@admin_required
def admin_courses():
    courses     = db.get_all_courses()
    departments = db.get_all_departments()
    return render_template('admin/courses.html',
                           courses=courses, departments=departments)


@app.route('/admin/courses/add', methods=['POST'])
@admin_required
def admin_add_course():
    try:
        cid = db.create_course(
            course_code   = request.form['course_code'].strip().upper(),
            course_name   = request.form['course_name'].strip(),
            credits       = int(request.form['credits']),
            department_id = int(request.form['department_id']),
            instructor    = request.form['instructor'].strip(),
            max_seats     = int(request.form['max_seats']),
            semester      = int(request.form['semester']),
            description   = request.form.get('description', '').strip(),
            schedule      = request.form.get('schedule', '').strip(),
            room          = request.form.get('room', '').strip()
        )
        db.log_action('Admin', session['admin_id'], 'ADD_COURSE',
                      'Courses', cid, ip_address=get_ip())
        flash('Course added successfully.', 'success')
    except Exception as e:
        flash(f'Error adding course: {e}', 'danger')
    return redirect(url_for('admin_courses'))


@app.route('/admin/courses/<int:course_id>/edit', methods=['POST'])
@admin_required
def admin_edit_course(course_id):
    try:
        db.update_course(
            course_id   = course_id,
            course_name = request.form['course_name'].strip(),
            credits     = int(request.form['credits']),
            instructor  = request.form['instructor'].strip(),
            max_seats   = int(request.form['max_seats']),
            description = request.form.get('description', '').strip(),
            schedule    = request.form.get('schedule', '').strip(),
            room        = request.form.get('room', '').strip()
        )
        db.log_action('Admin', session['admin_id'], 'EDIT_COURSE',
                      'Courses', course_id, ip_address=get_ip())
        flash('Course updated successfully.', 'success')
    except Exception as e:
        flash(f'Error updating course: {e}', 'danger')
    return redirect(url_for('admin_courses'))


@app.route('/admin/courses/<int:course_id>/delete', methods=['POST'])
@admin_required
def admin_delete_course(course_id):
    db.delete_course(course_id)
    db.log_action('Admin', session['admin_id'], 'DELETE_COURSE',
                  'Courses', course_id, ip_address=get_ip())
    flash('Course removed.', 'warning')
    return redirect(url_for('admin_courses'))


# ── Admin: Registrations ──────────────────────────────────────────────────────

@app.route('/admin/registrations')
@admin_required
def admin_registrations():
    registrations = db.get_all_registrations()
    return render_template('admin/registrations.html',
                           registrations=registrations)


# ── Admin: Grades Management ──────────────────────────────────────────────────

@app.route('/admin/grades')
@admin_required
def admin_grades():
    courses = db.get_all_courses()
    return render_template('admin/grades.html', courses=courses)


@app.route('/admin/grades/<int:course_id>')
@admin_required
def admin_course_grades(course_id):
    course = db.get_course_by_id(course_id)
    grades = db.get_course_grades(course_id)
    return render_template('admin/course_grades.html',
                           course=course, grades=grades)


@app.route('/admin/grades/update', methods=['POST'])
@admin_required
def admin_update_grade():
    student_id     = int(request.form['student_id'])
    course_id      = int(request.form['course_id'])
    internal_marks = float(request.form['internal_marks'])
    external_marks = float(request.form['external_marks'])

    db.update_grades(student_id, course_id, internal_marks, external_marks)
    db.log_action('Admin', session['admin_id'], 'UPDATE_GRADE',
                  'Grades', student_id,
                  f'course_id={course_id}', get_ip())
    flash('Grades updated.', 'success')
    return redirect(url_for('admin_course_grades', course_id=course_id))


# ── Admin: Attendance Management ──────────────────────────────────────────────

@app.route('/admin/attendance')
@admin_required
def admin_attendance():
    courses = db.get_all_courses()
    return render_template('admin/attendance.html', courses=courses)


@app.route('/admin/attendance/<int:course_id>', methods=['GET', 'POST'])
@admin_required
def admin_mark_attendance(course_id):
    course = db.get_course_by_id(course_id)
    date   = request.args.get('date', datetime.now().strftime('%Y-%m-%d'))

    if request.method == 'POST':
        date = request.form.get('date')
        enrollments = db.get_student_registrations_by_course(course_id) \
            if hasattr(db, 'get_student_registrations_by_course') else []

        for key, value in request.form.items():
            if key.startswith('status_'):
                sid = int(key.replace('status_', ''))
                db.mark_attendance(sid, course_id, date, value,
                                   session['admin_id'],
                                   request.form.get(f'remark_{sid}', ''))

        db.log_action('Admin', session['admin_id'], 'MARK_ATTENDANCE',
                      'Attendance', course_id,
                      f'Date={date}', get_ip())
        flash(f'Attendance marked for {date}.', 'success')
        return redirect(url_for('admin_mark_attendance', course_id=course_id))

    # GET: load enrolled students
    conn = db.get_connection()
    cur  = conn.execute("""
        SELECT s.student_id, s.first_name || ' ' || s.last_name AS student_name,
               s.email,
               COALESCE(a.status, 'Present') AS att_status,
               COALESCE(a.remarks, '') AS remarks
        FROM Registrations r
        JOIN Students s ON r.student_id = s.student_id
        LEFT JOIN Attendance a
               ON a.student_id = r.student_id
              AND a.course_id  = r.course_id
              AND a.date       = ?
        WHERE r.course_id = ? AND r.status = 'Enrolled'
        ORDER BY student_name
    """, (date, course_id))
    students = [dict(row) for row in cur.fetchall()]
    conn.close()

    return render_template('admin/mark_attendance.html',
                           course=course, students=students, date=date)


# ── Admin: Audit Log ──────────────────────────────────────────────────────────

@app.route('/admin/audit')
@admin_required
def admin_audit():
    action    = request.args.get('action', '')
    user_type = request.args.get('user_type', '')
    logs      = db.get_audit_log(
        limit=200,
        user_type=user_type if user_type else None,
        action=action if action else None
    )
    return render_template('admin/audit.html', logs=logs,
                           selected_action=action, selected_type=user_type)


# ── Admin: Reports ────────────────────────────────────────────────────────────

@app.route('/admin/reports')
@admin_required
def admin_reports():
    students = db.get_all_students()
    return render_template('admin/reports.html', students=students)


@app.route('/admin/reports/<int:student_id>')
@admin_required
def admin_student_report(student_id):
    report = db.get_student_report(student_id)
    return render_template('report.html', report=report, is_admin=True)


@app.route('/admin/reports/<int:student_id>/export')
@admin_required
def admin_export_report(student_id):
    """Reuse the student export route for admin."""
    session['student_id'] = student_id   # Temporarily set for reuse
    resp = export_report()
    session.pop('student_id', None)
    return resp


# ── API endpoints (JSON) ──────────────────────────────────────────────────────

@app.route('/api/courses')
@login_required
def api_courses():
    search = request.args.get('q', '')
    data   = db.get_all_courses(search=search if search else None)
    return jsonify(data)


@app.route('/api/course/<int:course_id>')
@login_required
def api_course_detail(course_id):
    course = db.get_course_by_id(course_id)
    if not course:
        return jsonify({'error': 'Not found'}), 404
    return jsonify(course)


# ── Error handlers ────────────────────────────────────────────────────────────

@app.errorhandler(404)
def page_not_found(e):
    return render_template('errors/404.html'), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('errors/500.html'), 500


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
