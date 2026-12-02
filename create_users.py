import sqlite3
from werkzeug.security import generate_password_hash

conn = sqlite3.connect("college.db")
conn.executescript("""
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    faculty_id TEXT
);
DELETE FROM users;
""")

conn.execute("INSERT INTO users VALUES (?,?,?,?)",
             ("admin", generate_password_hash("admin123"), "admin", None))

for i in range(1, 9):
    conn.execute("INSERT INTO users VALUES (?,?,?,?)",
                 (f"f{i}", generate_password_hash("faculty123"), "faculty", f"F{i}"))

conn.commit()
n = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
print(f"users created: {n}")
conn.close()