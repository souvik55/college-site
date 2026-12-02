import os
import subprocess, sys

if not os.path.exists("college.db"):   # fresh server: build the demo database first
    for _s in ["create_db.py", "seed_db.py", "add_timetable_table.py",
               "create_users.py", "upgrade_users.py"]:
        subprocess.run([sys.executable, _s], check=True)
import importlib
import random
import sqlite3
from functools import wraps
from flask import Flask, redirect, request, session
from markupsafe import escape
from werkzeug.security import check_password_hash
import ga_timetable as ga
from courses import bp as courses_bp
from extras import bp as extras_bp, links_for
from theme import bp as theme_bp

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")
app.register_blueprint(courses_bp)
app.register_blueprint(extras_bp)
app.register_blueprint(theme_bp)

STYLE = ("<style>body{font-family:Arial;margin:20px}"
         "table{border-collapse:collapse;margin-bottom:30px}"
         "td,th{border:1px solid #999;padding:6px 10px;font-size:13px}"
         "th{background:#eee}input,select{padding:6px;margin:4px 0}</style>")

DENIED = STYLE + "<h1>Access denied</h1><p><a href='/'>Home</a></p>"


def login_required(role=None):
    def deco(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if "user" not in session:
                return redirect("/login")
            if role and session["role"] != role:
                return DENIED, 403
            return f(*args, **kwargs)
        return wrapper
    return deco


def grid_html(cells):
    """cells: {(day, slot): text}. Returns an HTML timetable grid."""
    html = "<table><tr><th></th>"
    html += "".join(f"<th>P{i+1}</th>" for i in range(ga.SLOTS)) + "</tr>"
    for day in ga.DAYS:
        html += f"<tr><th>{day}</th>"
        html += "".join(f"<td>{cells.get((day, s), '-')}</td>" for s in range(ga.SLOTS)) + "</tr>"
    return html + "</table>"


@app.route("/login", methods=["GET", "POST"])
def login():
    msg = ""
    if request.method == "POST":
        username = request.form["username"].strip().lower()
        password = request.form["password"]
        conn = sqlite3.connect("college.db")
        row = conn.execute(
            "SELECT password_hash, role, faculty_id, section FROM users WHERE username = ?",
            (username,)).fetchone()
        conn.close()
        if row and check_password_hash(row[0], password):
            session["user"], session["role"] = username, row[1]
            session["faculty_id"], session["section"] = row[2], row[3]
            return redirect("/")
        msg = "<p style='color:red'>Wrong username or password</p>"
    return (STYLE + "<h1>Login</h1>" + msg +
            "<form method='post'>"
            "<input name='username' placeholder='Username'><br>"
            "<input name='password' type='password' placeholder='Password'><br>"
            "<button type='submit'>Login</button></form>")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/")
@login_required()
def home():
    html = STYLE + f"<h1>College Timetable System</h1><p>Logged in as <b>{escape(session['user'])}</b> ({session['role']})</p>"
    if session["role"] == "admin":
        html += ("<p><a href='/generate'>Generate new timetable</a></p>"
                 "<p><a href='/timetable'>View saved timetable</a></p>"
                 "<p><a href='/report'>Room utilisation report</a></p>"
                 "<p><a href='/rooms'>Manage rooms</a></p>"
                 "<p><a href='/courses'>Manage courses</a></p>"
                 "<p><a href='/faculty-admin'>Manage faculty</a></p>"
                 "<p><a href='/sections'>Manage sections</a></p>")
    elif session["role"] == "faculty":
        html += f"<p><a href='/faculty/{escape(session['faculty_id'])}'>My timetable</a></p>"
    else:
        html += f"<p><a href='/section/{escape(session['section'])}'>My class timetable</a></p>"
    html += links_for(session["role"])
    return html + "<p><a href='/logout'>Logout</a></p>"


@app.route("/generate")
@login_required("admin")
def generate():
    try:
        importlib.reload(ga)   # pick up changes made on the Manage pages
        random.seed()          # a fresh random start each time
        best, hist = ga.run_ga()
    except Exception as e:
        return (STYLE + "<h1>Could not generate a timetable</h1>"
                f"<p>{escape(str(e))}</p>"
                "<p>Check that there are enough rooms (including labs) and at least one course.</p>"
                "<p><a href='/'>Home</a></p>")
    conn = sqlite3.connect("college.db")
    conn.execute("DELETE FROM timetable_entries")  # replace the old timetable
    for (sec, sub, fac, _), (d, s, r) in zip(ga.SESSIONS, best):
        conn.execute(
            "INSERT INTO timetable_entries (section, subject, faculty_id, room, day, slot) "
            "VALUES (?,?,?,?,?,?)", (sec, sub, fac, r, ga.DAYS[d], s))
    conn.commit()
    conn.close()
    return redirect("/timetable")


@app.route("/timetable")
@login_required("admin")
def timetable():
    conn = sqlite3.connect("college.db")
    rows = conn.execute(
        "SELECT section, subject, faculty_id, room, day, slot FROM timetable_entries").fetchall()
    sections = [r[0] for r in conn.execute("SELECT name FROM sections ORDER BY name")]
    conn.close()

    html = STYLE + "<h1>Saved Timetable</h1><p><a href='/'>Home</a></p>"
    if not rows:
        return html + "<p>No timetable saved yet. <a href='/generate'>Generate one</a>.</p>"

    for sec in sections:
        cells = {(day, slot): f"{escape(sub)}<br>{escape(fac)} / {escape(room)}"
                 for r_sec, sub, fac, room, day, slot in rows if r_sec == sec}
        html += f"<h2>{escape(sec)}</h2>" + grid_html(cells)
    return html


@app.route("/faculty/<fid>")
@login_required()
def faculty_timetable(fid):
    # admin can see anyone; faculty can see only their own; students cannot
    if session["role"] == "student" or (session["role"] == "faculty" and session["faculty_id"] != fid):
        return DENIED, 403
    conn = sqlite3.connect("college.db")
    rows = conn.execute(
        "SELECT section, subject, room, day, slot FROM timetable_entries "
        "WHERE faculty_id = ?", (fid,)).fetchall()
    conn.close()

    html = STYLE + f"<h1>Timetable for {escape(fid)}</h1><p><a href='/'>Home</a></p>"
    if not rows:
        return html + "<p>No classes found. Ask the admin to generate a timetable.</p>"

    cells = {(day, slot): f"{escape(sub)}<br>{escape(sec)} / {escape(room)}"
             for sec, sub, room, day, slot in rows}
    return html + grid_html(cells) + f"<p>Total classes per week: {len(rows)}</p>"


@app.route("/section/<name>")
@login_required()
def section_timetable(name):
    # admin can see any section; a student only their own; faculty cannot
    if session["role"] == "faculty" or (session["role"] == "student" and session["section"] != name):
        return DENIED, 403
    conn = sqlite3.connect("college.db")
    rows = conn.execute(
        "SELECT subject, faculty_id, room, day, slot FROM timetable_entries "
        "WHERE section = ?", (name,)).fetchall()
    conn.close()

    html = STYLE + f"<h1>Timetable for {escape(name)}</h1><p><a href='/'>Home</a></p>"
    if not rows:
        return html + "<p>No classes found. Ask the admin to generate a timetable.</p>"

    cells = {(day, slot): f"{escape(sub)}<br>{escape(fac)} / {escape(room)}"
             for sub, fac, room, day, slot in rows}
    return html + grid_html(cells) + f"<p>Total classes per week: {len(rows)}</p>"


@app.route("/report")
@login_required("admin")
def report():
    conn = sqlite3.connect("college.db")
    used = dict(conn.execute("SELECT room, COUNT(*) FROM timetable_entries GROUP BY room"))
    rooms = conn.execute("SELECT name, type FROM rooms").fetchall()
    conn.close()

    total = len(ga.DAYS) * ga.SLOTS  # 30 slots per week
    html = STYLE + "<h1>Room Utilisation Report</h1><p><a href='/'>Home</a></p>"
    html += "<table><tr><th>Room</th><th>Type</th><th>Slots used</th><th>Utilisation</th></tr>"
    for name, rtype in rooms:
        n = used.get(name, 0)
        html += f"<tr><td>{escape(name)}</td><td>{rtype}</td><td>{n} / {total}</td><td>{n / total * 100:.0f}%</td></tr>"
    return html + "</table>"


@app.route("/rooms", methods=["GET", "POST"])
@login_required("admin")
def rooms():
    msg = ""
    conn = sqlite3.connect("college.db")
    if request.method == "POST":
        action = request.form.get("action")
        if action == "add":
            name = request.form["name"].strip().upper()
            rtype = request.form["type"]
            try:
                cap = int(request.form["capacity"])
                if not name or cap <= 0 or rtype not in ("class", "lab"):
                    raise ValueError
                conn.execute("INSERT INTO rooms VALUES (?,?,?)", (name, cap, rtype))
                conn.commit()
                msg = f"<p style='color:green'>Added room {escape(name)}. Regenerate the timetable to use it.</p>"
            except ValueError:
                msg = "<p style='color:red'>Enter a room name, a capacity above 0, and a type.</p>"
            except sqlite3.IntegrityError:
                msg = f"<p style='color:red'>Room {escape(name)} already exists.</p>"
        elif action == "delete":
            name = request.form["name"]
            in_use = conn.execute(
                "SELECT COUNT(*) FROM timetable_entries WHERE room = ?", (name,)).fetchone()[0]
            if in_use:
                msg = (f"<p style='color:red'>{escape(name)} is used in the saved timetable "
                       f"({in_use} classes). Delete it after generating a new timetable.</p>")
            else:
                conn.execute("DELETE FROM rooms WHERE name = ?", (name,))
                conn.commit()
                msg = f"<p style='color:green'>Deleted room {escape(name)}. Regenerate the timetable.</p>"
    data = conn.execute("SELECT name, capacity, type FROM rooms ORDER BY name").fetchall()
    conn.close()

    html = STYLE + "<h1>Manage Rooms</h1><p><a href='/'>Home</a></p>" + msg
    html += "<table><tr><th>Room</th><th>Capacity</th><th>Type</th><th></th></tr>"
    for name, cap, rtype in data:
        html += (f"<tr><td>{escape(name)}</td><td>{cap}</td><td>{rtype}</td><td>"
                 f"<form method='post' style='margin:0'><input type='hidden' name='action' value='delete'>"
                 f"<input type='hidden' name='name' value='{escape(name)}'>"
                 f"<button type='submit'>Delete</button></form></td></tr>")
    html += "</table>"
    html += ("<h2>Add a room</h2><form method='post'>"
             "<input type='hidden' name='action' value='add'>"
             "<input name='name' placeholder='Room name, e.g. R105'><br>"
             "<input name='capacity' type='number' placeholder='Capacity'><br>"
             "<select name='type'><option value='class'>class</option>"
             "<option value='lab'>lab</option></select><br>"
             "<button type='submit'>Add room</button></form>")
    return html


if __name__ == "__main__":
    app.run(debug=True)