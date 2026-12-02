import sqlite3
from flask import Blueprint, request, session, redirect
from markupsafe import escape

bp = Blueprint("marks", __name__)

STYLE = ("<style>body{font-family:Arial;margin:20px}"
         "table{border-collapse:collapse;margin-bottom:30px}"
         "td,th{border:1px solid #999;padding:6px 10px;font-size:13px}"
         "th{background:#eee}input,select{padding:6px;margin:4px 0}</style>")
DENIED = STYLE + "<h1>Access denied</h1><p><a href='/'>Home</a></p>"
PASS_PERCENT = 40


def init_tables():
    conn = sqlite3.connect("college.db")
    conn.execute("""
    CREATE TABLE IF NOT EXISTS marks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        roll TEXT NOT NULL,
        section TEXT NOT NULL,
        subject TEXT NOT NULL,
        exam TEXT NOT NULL,
        score REAL NOT NULL,
        max_score REAL NOT NULL,
        UNIQUE(roll, subject, exam)
    )""")
    try:  # when a student is deleted, remove their marks too
        conn.execute("""
        CREATE TRIGGER IF NOT EXISTS del_student_marks AFTER DELETE ON students
        BEGIN DELETE FROM marks WHERE roll = OLD.roll; END""")
    except sqlite3.OperationalError:
        pass
    conn.commit()
    conn.close()


init_tables()


def need(*roles):
    if "user" not in session:
        return redirect("/login")
    if session["role"] not in roles:
        return DENIED, 403
    return None


def pct(score, mx):
    return (score / mx * 100) if mx else 0


def color(p):
    return "red" if p < PASS_PERCENT else "green"


# ---------------- Faculty: enter marks ----------------
@bp.route("/marks", methods=["GET", "POST"])
def enter_marks():
    blocked = need("faculty")
    if blocked:
        return blocked
    msg = ""
    conn = sqlite3.connect("college.db")
    courses = conn.execute(
        "SELECT id, section, subject FROM courses WHERE faculty_id=? ORDER BY section, subject",
        (session["faculty_id"],)).fetchall()

    cid = request.values.get("course")
    exam = (request.values.get("exam") or "Internal 1").strip()[:40] or "Internal 1"
    max_marks = (request.values.get("max_marks") or "").strip()
    course = next((c for c in courses if str(c[0]) == cid), None)  # only the teacher's own courses

    roster, existing = [], {}
    if course:
        roster = conn.execute("SELECT roll, name FROM students WHERE section=? ORDER BY roll",
                              (course[1],)).fetchall()
        existing = {roll: (s, m) for roll, s, m in conn.execute(
            "SELECT roll, score, max_score FROM marks WHERE section=? AND subject=? AND exam=?",
            (course[1], course[2], exam))}
        if not max_marks:
            max_marks = f"{next(iter(existing.values()))[1]:g}" if existing else "100"

        if request.method == "POST" and roster:
            try:
                mx = float(max_marks)
                if not 0 < mx <= 1000:
                    raise ValueError
            except ValueError:
                mx = None
                msg = "<p style='color:red'>Maximum marks must be a number between 1 and 1000.</p>"
            if mx is not None:
                scores, bad = {}, []
                for roll, _ in roster:
                    raw = request.form.get("score_" + roll, "").strip()
                    if raw == "":
                        continue
                    try:
                        v = float(raw)
                        if not 0 <= v <= mx:
                            raise ValueError
                    except ValueError:
                        bad.append(roll)
                        continue
                    scores[roll] = v
                if bad:
                    msg = ("<p style='color:red'>Nothing saved. Scores must be between 0 and "
                           f"{mx:g} for: {escape(', '.join(bad))}.</p>")
                else:
                    for roll, v in scores.items():
                        conn.execute(
                            "INSERT INTO marks (roll, section, subject, exam, score, max_score) "
                            "VALUES (?,?,?,?,?,?) ON CONFLICT(roll, subject, exam) DO UPDATE SET "
                            "score=excluded.score, max_score=excluded.max_score",
                            (roll, course[1], course[2], exam, v, mx))
                        existing[roll] = (v, mx)
                    conn.commit()
                    msg = f"<p style='color:green'>Saved marks for {len(scores)} student(s).</p>"
    conn.close()

    html = STYLE + "<h1>Enter Marks</h1><p><a href='/'>Home</a></p>" + msg
    if not courses:
        return html + "<p>You have no courses assigned yet.</p>"
    opts = "".join(
        f"<option value='{c[0]}'{' selected' if course and c[0] == course[0] else ''}>"
        f"{escape(c[1])} - {escape(c[2])}</option>" for c in courses)
    html += ("<form method='get'>Class: <select name='course'>" + opts + "</select> "
             f"Exam: <input name='exam' value='{escape(exam)}' size='14'> "
             "<button type='submit'>Load</button></form><br>")
    if course:
        if not roster:
            html += f"<p>No students in {escape(course[1])} yet. Ask the admin to add students.</p>"
        else:
            html += (f"<h2>{escape(course[1])} - {escape(course[2])} - {escape(exam)}</h2>"
                     "<form method='post'>"
                     f"<input type='hidden' name='course' value='{course[0]}'>"
                     f"<input type='hidden' name='exam' value='{escape(exam)}'>"
                     f"Maximum marks: <input name='max_marks' value='{escape(max_marks)}' "
                     "size='6'><br><br>"
                     "<table><tr><th>Roll</th><th>Name</th><th>Marks</th></tr>")
            for roll, name in roster:
                cur = f"{existing[roll][0]:g}" if roll in existing else ""
                html += (f"<tr><td>{escape(roll)}</td><td>{escape(name)}</td>"
                         f"<td><input name='score_{escape(roll)}' value='{cur}' size='6'></td></tr>")
            html += ("</table><button type='submit'>Save marks</button></form>"
                     "<p>Leave a box empty to skip that student.</p>")
    return html


# ---------------- Student: own marks ----------------
@bp.route("/my-marks")
def my_marks():
    blocked = need("student")
    if blocked:
        return blocked
    roll = session["user"].upper()
    conn = sqlite3.connect("college.db")
    student = conn.execute("SELECT name, section FROM students WHERE roll=?", (roll,)).fetchone()
    rows = conn.execute(
        "SELECT subject, exam, score, max_score FROM marks WHERE roll=? ORDER BY subject, exam",
        (roll,)).fetchall()
    conn.close()

    html = STYLE + "<h1>My Marks</h1><p><a href='/'>Home</a></p>"
    if not student:
        return html + ("<p>This login is not linked to a student record. Personal marks are "
                       "available to logins created from Manage students.</p>")
    html += f"<p>{escape(student[0])} ({escape(roll)}), section {escape(student[1])}</p>"
    if not rows:
        return html + "<p>No marks entered yet.</p>"
    html += "<table><tr><th>Subject</th><th>Exam</th><th>Marks</th><th>Percentage</th></tr>"
    total = total_max = 0
    for subject, exam, score, mx in rows:
        p = pct(score, mx)
        html += (f"<tr><td>{escape(subject)}</td><td>{escape(exam)}</td>"
                 f"<td>{score:g} / {mx:g}</td>"
                 f"<td style='color:{color(p)}'><b>{p:.0f}%</b></td></tr>")
        total += score
        total_max += mx
    overall = pct(total, total_max)
    html += (f"<tr><th colspan='2'>Overall</th><th>{total:g} / {total_max:g}</th>"
             f"<th style='color:{color(overall)}'>{overall:.0f}%</th></tr></table>"
             f"<p>Red means below {PASS_PERCENT}%.</p>")
    return html


# ---------------- Admin and faculty: section report ----------------
@bp.route("/marks-report")
def marks_report():
    blocked = need("admin", "faculty")
    if blocked:
        return blocked
    conn = sqlite3.connect("college.db")
    own = None   # subjects the faculty member may see, per section
    if session["role"] == "admin":
        allowed = [r[0] for r in conn.execute("SELECT name FROM sections ORDER BY name")]
    else:
        allowed = [r[0] for r in conn.execute(
            "SELECT DISTINCT section FROM courses WHERE faculty_id=? ORDER BY section",
            (session["faculty_id"],))]
    section = request.args.get("section")

    html = STYLE + "<h1>Marks Report</h1><p><a href='/'>Home</a></p>"
    if not allowed:
        conn.close()
        return html + "<p>No sections available.</p>"
    opts = "".join(f"<option{' selected' if s == section else ''}>{escape(s)}</option>" for s in allowed)
    html += (f"<form method='get'>Section: <select name='section'>{opts}</select> "
             "<button type='submit'>Show</button></form><br>")

    if section in allowed:
        if session["role"] == "faculty":
            own = {r[0] for r in conn.execute(
                "SELECT subject FROM courses WHERE faculty_id=? AND section=?",
                (session["faculty_id"], section))}
        studs = conn.execute("SELECT roll, name FROM students WHERE section=? ORDER BY roll",
                             (section,)).fetchall()
        stats, subjects = {}, set()
        for roll, subject, s, m in conn.execute(
                "SELECT roll, subject, SUM(score), SUM(max_score) FROM marks "
                "WHERE section=? GROUP BY roll, subject", (section,)):
            if own is not None and subject not in own:
                continue
            stats[(roll, subject)] = (s, m)
            subjects.add(subject)
        subjects = sorted(subjects)
        if not studs:
            html += "<p>No students in this section yet.</p>"
        elif not subjects:
            html += "<p>No marks entered for this section yet.</p>"
        else:
            html += (f"<h2>{escape(section)}</h2><p>Average percentage per subject.</p>"
                     "<table><tr><th>Roll</th><th>Name</th>")
            html += "".join(f"<th>{escape(s)}</th>" for s in subjects) + "</tr>"
            for roll, name in studs:
                html += f"<tr><td>{escape(roll)}</td><td>{escape(name)}</td>"
                for s in subjects:
                    if (roll, s) in stats:
                        p = pct(*stats[(roll, s)])
                        html += f"<td style='color:{color(p)}'>{p:.0f}%</td>"
                    else:
                        html += "<td>-</td>"
                html += "</tr>"
            html += f"</table><p>Red means below {PASS_PERCENT}%.</p>"
    conn.close()
    return html