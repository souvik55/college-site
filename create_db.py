import sqlite3

conn = sqlite3.connect("college.db")
cur = conn.cursor()

cur.executescript("""
CREATE TABLE IF NOT EXISTS rooms (
    name TEXT PRIMARY KEY,
    capacity INTEGER NOT NULL,
    type TEXT NOT NULL            -- 'class' or 'lab'
);

CREATE TABLE IF NOT EXISTS sections (
    name TEXT PRIMARY KEY,
    strength INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS faculty (
    id TEXT PRIMARY KEY,
    name TEXT
);

CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    section TEXT NOT NULL,
    subject TEXT NOT NULL,
    faculty_id TEXT NOT NULL,
    sessions_per_week INTEGER NOT NULL,
    needs_lab INTEGER NOT NULL    -- 0 = no, 1 = yes
);

CREATE TABLE IF NOT EXISTS unavailability (
    faculty_id TEXT NOT NULL,
    day TEXT NOT NULL,
    slot INTEGER NOT NULL
);
""")

conn.commit()
conn.close()
print("Database created: college.db")