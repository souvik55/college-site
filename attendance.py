import sqlite3
from datetime import date
from flask import Blueprint, request, session, redirect
from markupsafe import escape
from werkzeug.security import generate_password_hash

bp = Blueprint("attendance", __name__)

STYLE = ("<style>body{font-family:Arial;margin:20px}"
         "table{border-collapse:collapse;margin-bottom:30px}"
         "td,th{border:1px solid #999;padding:6px 10px;font-size:13px}"
         "th{background:#eee}input,select{padding:6px;margin:4px 0}</style>")
DENIED = STYLE + "<h1>Access denied</h1><p><a href='/'>Home</a></p>"


def init_tables():
    conn = sqlite3.connect("college.db")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS students (
        roll TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        section TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        roll TEXT NOT NULL,
        section TEXT NOT NULL,
        subject TEXT NOT NULL,
        day TEXT NOT NULL,
        status TEXT NOT NULL,
        UNIQUE(roll, subject, day)
    );
    """)
    conn.commit()
    conn.close()


init_tables()


def need(*roles):
    """Returns a response if the user is not logged in or has the wrong role, else None."""
    if "user" not in session:
        return redirect("/login")
    if session["role"] not in roles:
        return DENIED, 403
    return None


def pct(present, held):
    return (present / held * 100) if held else 0


# ---------------- Admin: manage students ----------------
@bp.route("/students", methods=["GET", "POST"])
def students():
    blocked = need("admin")
    if blocked:
        return blocked
    msg = ""
    conn = sqlite3.connect("college.db")
    sections = [r[0] for r in conn.execute("SELECT name FROM sections ORDER BY name")]

    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            roll = request.form.get("roll", "").strip().upper()
            name = request.form.get("name", "").strip()
            section = request.form.get("section")
            username = roll.lower()
            if not roll or not name or section not in sections:
                msg = "<p style='color:red'>Enter a roll number, a name and a section.</p>"
            elif conn.execute("SELECT 1 FROM students WHERE roll=?", (roll,)).fetchone() or \
                    conn.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
                msg = f"<p style='color:red'>{escape(roll)} already exists as a student or login.</p>"
            else:
                conn.execute("INSERT INTO students VALUES (?,?,?)", (roll, name, section))
                conn.execute(
                    "INSERT INTO users (username, password_hash, role, faculty_id, section) "
                    "VALUES (?,?,?,?,?)",
                    (username, generate_password_hash("student123"), "student", None, section))
                conn.commit()
                msg = (f"<p style='color:green'>Added {escape(name)}. Login: username "
                       f"<b>{escape(username)}</b>, password <b>student123</b>.</p>")
        elif action == "delete":
            roll = request.form.get("roll")
            conn.execute("DELETE FROM attendance WHERE roll=?", (roll,))
            conn.execute("DELETE FROM users WHERE role='student' AND username=?", (roll.lower(),))
            conn.execute("DELETE FROM students WHERE roll=?", (roll,))
            conn.commit()
            msg = f"<p style='color:green'>Deleted {escape(roll)} and their attendance.</p>"

    data = conn.execute("SELECT roll, name, section FROM students ORDER BY section, roll").fetchall()
    conn.close()

    html = STYLE + "<h1>Manage Students</h1><p><a href='/'>Home</a></p>" + msg
    html += "<table><tr><th>Roll</th><th>Name</th><th>Section</th><th>Login</th><th></th></tr>"
    for roll, name, section in data:
        html += (f"<tr><td>{escape(roll)}</td><td>{escape(name)}</td><td>{escape(section)}</td>"
                 f"<td>{escape(roll.lower())}</td><td>"
                 f"<form method='post' style='margin:0'>"
                 f"<input type='hidden' name='action' value='delete'>"
                 f"<input type='hidden' name='roll' value='{escape(roll)}'>"
                 f"<button type='submit'>Delete</button></form></td></tr>")
    html += "</table>"
    sec_opts = "".join(f"<option>{escape(s)}</option>" for s in sections)
    html += ("<h2>Add a student</h2><form method='post'>"
             "<input type='hidden' name='action' value='add'>"
             "<input name='roll' placeholder='Roll no, e.g. CSE001'><br>"
             "<input name='name' placeholder='Student name'><br>"
             f"<select name='section'>{sec_opts}</select><br>"
             "<button type='submit'>Add student</button></form>")
    return html


# ---------------- Faculty: mark attendance ----------------
@bp.route("/attendance", methods=["GET", "POST"])
def mark():
    blocked = need("faculty")
    if blocked:
        return blocked
    msg = ""
    conn = sqlite3.connect("college.db")
    courses = conn.execute(
        "SELECT id, section, subject FROM courses WHERE faculty_id=? ORDER BY section, subject",
        (session["faculty_id"],)).fetchall()

    cid = request.values.get("course")
    day = request.values.get("day") or date.today().isoformat()
    try:
        date.fromisoformat(day)
    except ValueError:
        day = date.today().isoformat()
        msg = "<p style='color:red'>Invalid date, using today.</p>"
    course = next((c for c in courses if str(c[0]) == cid), None)  # only the teacher's own courses

    roster = []
    if course:
        roster = conn.execute("SELECT roll, name FROM students WHERE section=? ORDER BY roll",
                              (course[1],)).fetchall()
        if request.method == "POST" and roster:
            present = set(request.form.getlist("present"))
            for roll, _ in roster:
                conn.execute(
                    "INSERT INTO attendance (roll, section, subject, day, status) VALUES (?,?,?,?,?) "
                    "ON CONFLICT(roll, subject, day) DO UPDATE SET status=excluded.status",
                    (roll, course[1], course[2], day, "P" if roll in present else "A"))
            conn.commit()
            msg = (f"<p style='color:green'>Saved: {len(present)} present, "
                   f"{len(roster) - len(present)} absent.</p>")
    existing = {}
    if course:
        existing = dict(conn.execute(
            "SELECT roll, status FROM attendance WHERE section=? AND subject=? AND day=?",
            (course[1], course[2], day)))
    conn.close()

    html = STYLE + "<h1>Mark Attendance</h1><p><a href='/'>Home</a></p>" + msg
    if not courses:
        return html + "<p>You have no courses assigned yet.</p>"
    opts = "".join(
        f"<option value='{c[0]}'{' selected' if course and c[0] == course[0] else ''}>"
        f"{escape(c[1])} - {escape(c[2])}</option>" for c in courses)
    html += ("<form method='get'>Class: <select name='course'>" + opts + "</select> "
             f"Date: <input type='date' name='day' value='{escape(day)}'> "
             "<button type='submit'>Load</button></form><br>")
    if course:
        if not roster:
            html += f"<p>No students in {escape(course[1])} yet. Ask the admin to add students.</p>"
        else:
            html += (f"<h2>{escape(course[1])} - {escape(course[2])} on {escape(day)}</h2>"
                     "<form method='post'>"
                     f"<input type='hidden' name='course' value='{course[0]}'>"
                     f"<input type='hidden' name='day' value='{escape(day)}'>"
                     "<table><tr><th>Roll</th><th>Name</th><th>Present</th></tr>")
            for roll, name in roster:
                checked = "" if existing.get(roll) == "A" else " checked"
                html += (f"<tr><td>{escape(roll)}</td><td>{escape(name)}</td>"
                         f"<td><input type='checkbox' name='present' value='{escape(roll)}'{checked}></td></tr>")
            html += "</table><button type='submit'>Save attendance</button></form>"
    return html


# ---------------- Student: own attendance ----------------
@bp.route("/my-attendance")
def my_attendance():
    blocked = need("student")
    if blocked:
        return blocked
    roll = session["user"].upper()
    conn = sqlite3.connect("college.db")
    student = conn.execute("SELECT name, section FROM students WHERE roll=?", (roll,)).fetchone()
    rows = conn.execute(
        "SELECT subject, COUNT(*), SUM(status='P') FROM attendance WHERE roll=? "
        "GROUP BY subject ORDER BY subject", (roll,)).fetchall()
    conn.close()

    html = STYLE + "<h1>My Attendance</h1><p><a href='/'>Home</a></p>"
    if not student:
        return html + ("<p>This login is not linked to a student record. Personal attendance is "
                       "available to logins created from Manage students.</p>")
    html += f"<p>{escape(student[0])} ({escape(roll)}), section {escape(student[1])}</p>"
    if not rows:
        return html + "<p>No attendance recorded yet.</p>"
    html += "<table><tr><th>Subject</th><th>Classes held</th><th>Present</th><th>Percentage</th></tr>"
    total_held = total_present = 0
    for subject, held, present in rows:
        p = pct(present, held)
        color = "red" if p < 75 else "green"
        html += (f"<tr><td>{escape(subject)}</td><td>{held}</td><td>{present}</td>"
                 f"<td style='color:{color}'><b>{p:.0f}%</b></td></tr>")
        total_held += held
        total_present += present
    overall = pct(total_present, total_held)
    html += (f"<tr><th>Overall</th><th>{total_held}</th><th>{total_present}</th>"
             f"<th style='color:{'red' if overall < 75 else 'green'}'>{overall:.0f}%</th></tr></table>"
             "<p>Red means below 75%.</p>")
    return html


# ---------------- Admin and faculty: section report ----------------
@bp.route("/attendance-report")
def attendance_report():
    blocked = need("admin", "faculty")
    if blocked:
        return blocked
    conn = sqlite3.connect("college.db")
    if session["role"] == "admin":
        allowed = [r[0] for r in conn.execute("SELECT name FROM sections ORDER BY name")]
    else:
        allowed = [r[0] for r in conn.execute(
            "SELECT DISTINCT section FROM courses WHERE faculty_id=? ORDER BY section",
            (session["faculty_id"],))]
    section = request.args.get("section")

    html = STYLE + "<h1>Attendance Report</h1><p><a href='/'>Home</a></p>"
    if not allowed:
        conn.close()
        return html + "<p>No sections available.</p>"
    opts = "".join(f"<option{' selected' if s == section else ''}>{escape(s)}</option>" for s in allowed)
    html += f"<form method='get'>Section: <select name='section'>{opts}</select> <button type='submit'>Show</button></form><br>"

    if section in allowed:
        studs = conn.execute("SELECT roll, name FROM students WHERE section=? ORDER BY roll",
                             (section,)).fetchall()
        stats = {}
        subjects = set()
        for roll, subject, held, present in conn.execute(
                "SELECT roll, subject, COUNT(*), SUM(status='P') FROM attendance "
                "WHERE section=? GROUP BY roll, subject", (section,)):
            stats[(roll, subject)] = (held, present)
            subjects.add(subject)
        subjects = sorted(subjects)
        if not studs:
            html += "<p>No students in this section yet.</p>"
        elif not subjects:
            html += "<p>No attendance recorded for this section yet.</p>"
        else:
            html += f"<h2>{escape(section)}</h2><table><tr><th>Roll</th><th>Name</th>"
            html += "".join(f"<th>{escape(s)}</th>" for s in subjects) + "<th>Overall</th></tr>"
            for roll, name in studs:
                html += f"<tr><td>{escape(roll)}</td><td>{escape(name)}</td>"
                th = tp = 0
                for s in subjects:
                    held, present = stats.get((roll, s), (0, 0))
                    th += held
                    tp += present
                    if held:
                        p = pct(present, held)
                        html += f"<td style='color:{'red' if p < 75 else 'green'}'>{p:.0f}%</td>"
                    else:
                        html += "<td>-</td>"
                o = pct(tp, th)
                html += f"<td style='color:{'red' if o < 75 else 'green'}'><b>{o:.0f}%</b></td></tr>"
            html += "</table><p>Red means below 75%.</p>"
    conn.close()
    return html