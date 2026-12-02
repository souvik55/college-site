import sqlite3
from datetime import date
from flask import Blueprint, request, session, redirect
from markupsafe import escape
from werkzeug.security import check_password_hash, generate_password_hash
from attendance import bp as attendance_bp
from marks import bp as marks_bp   # must come after attendance (it uses the students table)

bp = Blueprint("extras", __name__)
bp.register_blueprint(attendance_bp)   # feature pages live inside this file's blueprint
bp.register_blueprint(marks_bp)

STYLE = ("<style>body{font-family:Arial;margin:20px}"
         "table{border-collapse:collapse;margin-bottom:30px}"
         "td,th{border:1px solid #999;padding:6px 10px;font-size:13px}"
         "th{background:#eee}input,select,textarea{padding:6px;margin:4px 0}"
         ".notice{border:1px solid #ccc;padding:10px;margin-bottom:12px;max-width:600px}"
         "</style>")


def init_tables():
    conn = sqlite3.connect("college.db")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS notices ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, body TEXT NOT NULL, "
        "posted_on TEXT NOT NULL, audience TEXT NOT NULL)")
    conn.commit()
    conn.close()


init_tables()


def links_for(role):
    """Extra links shown on the home page. Add new features here."""
    html = "<p><a href='/notices'>Notices</a></p>"
    if role == "admin":
        html += ("<p><a href='/students'>Manage students</a></p>"
                 "<p><a href='/attendance-report'>Attendance report</a></p>"
                 "<p><a href='/marks-report'>Marks report</a></p>")
    elif role == "faculty":
        html += ("<p><a href='/attendance'>Mark attendance</a></p>"
                 "<p><a href='/attendance-report'>Attendance report</a></p>"
                 "<p><a href='/marks'>Enter marks</a></p>"
                 "<p><a href='/marks-report'>Marks report</a></p>")
    else:
        html += ("<p><a href='/my-attendance'>My attendance</a></p>"
                 "<p><a href='/my-marks'>My marks</a></p>")
    html += "<p><a href='/password'>Change password</a></p>"
    return html


@bp.route("/notices", methods=["GET", "POST"])
def notices():
    if "user" not in session:
        return redirect("/login")
    role = session["role"]
    msg = ""
    conn = sqlite3.connect("college.db")

    if request.method == "POST":
        if role != "admin":
            conn.close()
            return STYLE + "<h1>Access denied</h1><p><a href='/'>Home</a></p>", 403
        action = request.form.get("action")
        if action == "add":
            title = request.form.get("title", "").strip()
            body = request.form.get("body", "").strip()
            audience = request.form.get("audience")
            if not title or not body or audience not in ("all", "faculty", "student"):
                msg = "<p style='color:red'>Enter a title, a message and an audience.</p>"
            else:
                conn.execute(
                    "INSERT INTO notices (title, body, posted_on, audience) VALUES (?,?,?,?)",
                    (title, body, date.today().isoformat(), audience))
                conn.commit()
                msg = "<p style='color:green'>Notice posted.</p>"
        elif action == "delete":
            conn.execute("DELETE FROM notices WHERE id = ?", (request.form.get("id"),))
            conn.commit()
            msg = "<p style='color:green'>Notice deleted.</p>"

    if role == "admin":
        rows = conn.execute(
            "SELECT id, title, body, posted_on, audience FROM notices ORDER BY id DESC").fetchall()
    else:
        rows = conn.execute(
            "SELECT id, title, body, posted_on, audience FROM notices "
            "WHERE audience IN ('all', ?) ORDER BY id DESC", (role,)).fetchall()
    conn.close()

    html = STYLE + "<h1>Notices</h1><p><a href='/'>Home</a></p>" + msg
    if not rows:
        html += "<p>No notices yet.</p>"
    for nid, title, body, posted, audience in rows:
        html += (f"<div class='notice'><b>{escape(title)}</b><br>"
                 f"<small>{posted} | for: {audience}</small><p>{escape(body)}</p>")
        if role == "admin":
            html += (f"<form method='post' style='margin:0'>"
                     f"<input type='hidden' name='action' value='delete'>"
                     f"<input type='hidden' name='id' value='{nid}'>"
                     f"<button type='submit'>Delete</button></form>")
        html += "</div>"

    if role == "admin":
        html += ("<h2>Post a notice</h2><form method='post'>"
                 "<input type='hidden' name='action' value='add'>"
                 "<input name='title' placeholder='Title' size='50'><br>"
                 "<textarea name='body' placeholder='Message' rows='4' cols='52'></textarea><br>"
                 "For: <select name='audience'><option value='all'>everyone</option>"
                 "<option value='faculty'>faculty only</option>"
                 "<option value='student'>students only</option></select><br>"
                 "<button type='submit'>Post</button></form>")
    return html


@bp.route("/password", methods=["GET", "POST"])
def change_password():
    if "user" not in session:
        return redirect("/login")
    msg = ""
    if request.method == "POST":
        current = request.form.get("current", "")
        new = request.form.get("new", "")
        confirm = request.form.get("confirm", "")
        conn = sqlite3.connect("college.db")
        row = conn.execute("SELECT password_hash FROM users WHERE username = ?",
                           (session["user"],)).fetchone()
        if not row or not check_password_hash(row[0], current):
            msg = "<p style='color:red'>Current password is wrong.</p>"
        elif len(new) < 6:
            msg = "<p style='color:red'>New password must be at least 6 characters.</p>"
        elif new != confirm:
            msg = "<p style='color:red'>The two new passwords do not match.</p>"
        else:
            conn.execute("UPDATE users SET password_hash = ? WHERE username = ?",
                         (generate_password_hash(new), session["user"]))
            conn.commit()
            msg = "<p style='color:green'>Password changed.</p>"
        conn.close()
    return (STYLE + "<h1>Change password</h1><p><a href='/'>Home</a></p>" + msg +
            "<form method='post'>"
            "<input name='current' type='password' placeholder='Current password'><br>"
            "<input name='new' type='password' placeholder='New password'><br>"
            "<input name='confirm' type='password' placeholder='Repeat new password'><br>"
            "<button type='submit'>Change</button></form>")