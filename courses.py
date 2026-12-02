import sqlite3
from flask import Blueprint, request, session, redirect
from markupsafe import escape
from werkzeug.security import generate_password_hash

bp = Blueprint("courses", __name__)

STYLE = ("<style>body{font-family:Arial;margin:20px}"
         "table{border-collapse:collapse;margin-bottom:30px}"
         "td,th{border:1px solid #999;padding:6px 10px;font-size:13px}"
         "th{background:#eee}input,select{padding:6px;margin:4px 0}</style>")

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]
DENIED = STYLE + "<h1>Access denied</h1><p><a href='/'>Home</a></p>"


def make_user(conn, username, password, role, faculty_id=None, section=None):
    conn.execute(
        "INSERT OR IGNORE INTO users (username, password_hash, role, faculty_id, section) "
        "VALUES (?,?,?,?,?)",
        (username, generate_password_hash(password), role, faculty_id, section))


def section_login(name):
    return name.lower().replace("-", "_").replace(" ", "_")


def admin_only():
    if "user" not in session:
        return redirect("/login")
    if session.get("role") != "admin":
        return DENIED, 403
    return None


@bp.route("/courses", methods=["GET", "POST"])
def courses():
    blocked = admin_only()
    if blocked:
        return blocked

    msg = ""
    conn = sqlite3.connect("college.db")
    sections = [r[0] for r in conn.execute("SELECT name FROM sections ORDER BY name")]
    faculty = [r[0] for r in conn.execute("SELECT id FROM faculty ORDER BY id")]

    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            section = request.form.get("section")
            fid = request.form.get("faculty_id")
            subject = request.form.get("subject", "").strip()
            needs_lab = 1 if request.form.get("needs_lab") else 0
            try:
                n = int(request.form.get("sessions", ""))
                if not subject or not 1 <= n <= 6 or section not in sections or fid not in faculty:
                    raise ValueError
                conn.execute(
                    "INSERT INTO courses (section, subject, faculty_id, sessions_per_week, needs_lab) "
                    "VALUES (?,?,?,?,?)", (section, subject, fid, n, needs_lab))
                conn.commit()
                msg = f"<p style='color:green'>Added {escape(subject)}. Regenerate the timetable to use it.</p>"
            except ValueError:
                msg = "<p style='color:red'>Enter a subject and 1 to 6 sessions per week.</p>"
        elif action == "delete":
            conn.execute("DELETE FROM courses WHERE id = ?", (request.form.get("id"),))
            conn.commit()
            msg = "<p style='color:green'>Course deleted. Regenerate the timetable.</p>"

    data = conn.execute(
        "SELECT id, section, subject, faculty_id, sessions_per_week, needs_lab "
        "FROM courses ORDER BY section, subject").fetchall()
    conn.close()

    html = STYLE + "<h1>Manage Courses</h1><p><a href='/'>Home</a></p>" + msg
    html += ("<table><tr><th>Section</th><th>Subject</th><th>Faculty</th>"
             "<th>Sessions/week</th><th>Lab</th><th></th></tr>")
    for cid, sec, sub, fid, n, lab in data:
        html += (f"<tr><td>{escape(sec)}</td><td>{escape(sub)}</td><td>{escape(fid)}</td>"
                 f"<td>{n}</td><td>{'yes' if lab else 'no'}</td><td>"
                 f"<form method='post' style='margin:0'>"
                 f"<input type='hidden' name='action' value='delete'>"
                 f"<input type='hidden' name='id' value='{cid}'>"
                 f"<button type='submit'>Delete</button></form></td></tr>")
    html += "</table>"

    sec_opts = "".join(f"<option>{escape(s)}</option>" for s in sections)
    fac_opts = "".join(f"<option>{escape(f)}</option>" for f in faculty)
    html += ("<h2>Add a course</h2><form method='post'>"
             "<input type='hidden' name='action' value='add'>"
             f"Section: <select name='section'>{sec_opts}</select><br>"
             "<input name='subject' placeholder='Subject, e.g. Python'><br>"
             f"Faculty: <select name='faculty_id'>{fac_opts}</select><br>"
             "<input name='sessions' type='number' min='1' max='6' placeholder='Sessions per week'><br>"
             "<label><input type='checkbox' name='needs_lab'> Needs a lab room</label><br>"
             "<button type='submit'>Add course</button></form>")
    return html


@bp.route("/faculty-admin", methods=["GET", "POST"])
def faculty_admin():
    blocked = admin_only()
    if blocked:
        return blocked

    msg = ""
    conn = sqlite3.connect("college.db")
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add_faculty":
            fid = request.form.get("id", "").strip().upper()
            name = request.form.get("name", "").strip()
            try:
                if not fid:
                    raise ValueError
                conn.execute("INSERT INTO faculty VALUES (?,?)", (fid, name or fid))
                make_user(conn, fid.lower(), "faculty123", "faculty", faculty_id=fid)
                conn.commit()
                msg = (f"<p style='color:green'>Added {escape(fid)}. Login created: username "
                       f"<b>{escape(fid.lower())}</b>, password <b>faculty123</b>.</p>")
            except ValueError:
                msg = "<p style='color:red'>Enter a faculty ID, e.g. F9.</p>"
            except sqlite3.IntegrityError:
                msg = f"<p style='color:red'>{escape(fid)} already exists.</p>"
        elif action == "add_block":
            fid = request.form.get("faculty_id")
            day = request.form.get("day")
            try:
                slot = int(request.form.get("period", "")) - 1
                if day not in DAYS or not 0 <= slot <= 5:
                    raise ValueError
                exists = conn.execute(
                    "SELECT 1 FROM unavailability WHERE faculty_id=? AND day=? AND slot=?",
                    (fid, day, slot)).fetchone()
                if not exists:
                    conn.execute("INSERT INTO unavailability VALUES (?,?,?)", (fid, day, slot))
                    conn.commit()
                msg = f"<p style='color:green'>{escape(fid)} marked unavailable. Regenerate the timetable.</p>"
            except ValueError:
                msg = "<p style='color:red'>Choose a day and a period from 1 to 6.</p>"
        elif action == "del_block":
            conn.execute("DELETE FROM unavailability WHERE faculty_id=? AND day=? AND slot=?",
                         (request.form.get("faculty_id"), request.form.get("day"),
                          request.form.get("slot")))
            conn.commit()
            msg = "<p style='color:green'>Block removed. Regenerate the timetable.</p>"
        elif action == "del_faculty":
            fid = request.form.get("faculty_id")
            used = conn.execute("SELECT COUNT(*) FROM courses WHERE faculty_id=?", (fid,)).fetchone()[0]
            if used:
                msg = (f"<p style='color:red'>{escape(fid)} still teaches {used} course(s). "
                       "Delete or reassign those courses first.</p>")
            else:
                conn.execute("DELETE FROM unavailability WHERE faculty_id=?", (fid,))
                conn.execute("DELETE FROM users WHERE role='faculty' AND faculty_id=?", (fid,))
                conn.execute("DELETE FROM faculty WHERE id=?", (fid,))
                conn.commit()
                msg = f"<p style='color:green'>Deleted {escape(fid)} and their login.</p>"

    faculty = conn.execute("SELECT id, name FROM faculty ORDER BY id").fetchall()
    blocks = {}
    for fid, day, slot in conn.execute("SELECT faculty_id, day, slot FROM unavailability ORDER BY faculty_id, day, slot"):
        blocks.setdefault(fid, []).append((day, slot))
    counts = dict(conn.execute("SELECT faculty_id, COUNT(*) FROM courses GROUP BY faculty_id"))
    conn.close()

    html = STYLE + "<h1>Manage Faculty</h1><p><a href='/'>Home</a></p>" + msg
    html += "<table><tr><th>ID</th><th>Name</th><th>Courses</th><th>Unavailable</th><th></th></tr>"
    for fid, name in faculty:
        items = ""
        for day, slot in blocks.get(fid, []):
            items += (f"<form method='post' style='display:inline'>"
                      f"<input type='hidden' name='action' value='del_block'>"
                      f"<input type='hidden' name='faculty_id' value='{escape(fid)}'>"
                      f"<input type='hidden' name='day' value='{day}'>"
                      f"<input type='hidden' name='slot' value='{slot}'>"
                      f"{day} P{slot + 1} <button type='submit'>x</button></form> &nbsp; ")
        html += (f"<tr><td>{escape(fid)}</td><td>{escape(name)}</td><td>{counts.get(fid, 0)}</td>"
                 f"<td>{items or '-'}</td><td>"
                 f"<form method='post' style='margin:0'>"
                 f"<input type='hidden' name='action' value='del_faculty'>"
                 f"<input type='hidden' name='faculty_id' value='{escape(fid)}'>"
                 f"<button type='submit'>Delete</button></form></td></tr>")
    html += "</table>"

    fac_opts = "".join(f"<option>{escape(f[0])}</option>" for f in faculty)
    day_opts = "".join(f"<option>{d}</option>" for d in DAYS)
    html += ("<h2>Mark a teacher unavailable</h2><form method='post'>"
             "<input type='hidden' name='action' value='add_block'>"
             f"<select name='faculty_id'>{fac_opts}</select> "
             f"<select name='day'>{day_opts}</select> "
             "Period <input name='period' type='number' min='1' max='6' style='width:60px'> "
             "<button type='submit'>Add block</button></form>")
    html += ("<h2>Add a teacher</h2><form method='post'>"
             "<input type='hidden' name='action' value='add_faculty'>"
             "<input name='id' placeholder='ID, e.g. F9'><br>"
             "<input name='name' placeholder='Name'><br>"
             "<button type='submit'>Add teacher</button></form>")
    return html


@bp.route("/sections", methods=["GET", "POST"])
def sections_admin():
    blocked = admin_only()
    if blocked:
        return blocked

    msg = ""
    conn = sqlite3.connect("college.db")
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            name = request.form.get("name", "").strip().upper()
            try:
                strength = int(request.form.get("strength", ""))
                if not name or strength <= 0:
                    raise ValueError
                conn.execute("INSERT INTO sections VALUES (?,?)", (name, strength))
                make_user(conn, section_login(name), "student123", "student", section=name)
                conn.commit()
                msg = (f"<p style='color:green'>Added {escape(name)}. Student login: username "
                       f"<b>{escape(section_login(name))}</b>, password <b>student123</b>. "
                       "Now add its courses.</p>")
            except ValueError:
                msg = "<p style='color:red'>Enter a section name and a strength above 0.</p>"
            except sqlite3.IntegrityError:
                msg = f"<p style='color:red'>{escape(name)} already exists.</p>"
        elif action == "delete":
            name = request.form.get("name")
            used = conn.execute("SELECT COUNT(*) FROM courses WHERE section=?", (name,)).fetchone()[0]
            if used:
                msg = (f"<p style='color:red'>{escape(name)} still has {used} course(s). "
                       "Delete them first.</p>")
            else:
                conn.execute("DELETE FROM timetable_entries WHERE section=?", (name,))
                conn.execute("DELETE FROM users WHERE role='student' AND section=?", (name,))
                conn.execute("DELETE FROM sections WHERE name=?", (name,))
                conn.commit()
                msg = f"<p style='color:green'>Deleted {escape(name)}. Regenerate the timetable.</p>"

    data = conn.execute("SELECT name, strength FROM sections ORDER BY name").fetchall()
    counts = dict(conn.execute("SELECT section, COUNT(*) FROM courses GROUP BY section"))
    conn.close()

    html = STYLE + "<h1>Manage Sections</h1><p><a href='/'>Home</a></p>" + msg
    html += "<table><tr><th>Section</th><th>Strength</th><th>Courses</th><th>Student login</th><th></th></tr>"
    for name, strength in data:
        html += (f"<tr><td>{escape(name)}</td><td>{strength}</td><td>{counts.get(name, 0)}</td>"
                 f"<td>{escape(section_login(name))}</td><td>"
                 f"<form method='post' style='margin:0'>"
                 f"<input type='hidden' name='action' value='delete'>"
                 f"<input type='hidden' name='name' value='{escape(name)}'>"
                 f"<button type='submit'>Delete</button></form></td></tr>")
    html += "</table>"
    html += ("<h2>Add a section</h2><form method='post'>"
             "<input type='hidden' name='action' value='add'>"
             "<input name='name' placeholder='Section, e.g. ME-A'><br>"
             "<input name='strength' type='number' placeholder='Number of students'><br>"
             "<button type='submit'>Add section</button></form>")
    return html