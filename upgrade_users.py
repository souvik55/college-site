import sqlite3
from werkzeug.security import generate_password_hash

conn = sqlite3.connect("college.db")

cols = [r[1] for r in conn.execute("PRAGMA table_info(users)")]
if "section" not in cols:
    conn.execute("ALTER TABLE users ADD COLUMN section TEXT")

for (fid,) in conn.execute("SELECT id FROM faculty").fetchall():
    conn.execute(
        "INSERT OR IGNORE INTO users (username, password_hash, role, faculty_id, section) "
        "VALUES (?,?,?,?,?)",
        (fid.lower(), generate_password_hash("faculty123"), "faculty", fid, None))

for (sec,) in conn.execute("SELECT name FROM sections").fetchall():
    uname = sec.lower().replace("-", "_").replace(" ", "_")
    conn.execute(
        "INSERT OR IGNORE INTO users (username, password_hash, role, faculty_id, section) "
        "VALUES (?,?,?,?,?)",
        (uname, generate_password_hash("student123"), "student", None, sec))

conn.commit()
for role, n in conn.execute("SELECT role, COUNT(*) FROM users GROUP BY role"):
    print(f"{role}: {n} logins")
conn.close()