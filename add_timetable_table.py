import sqlite3

conn = sqlite3.connect("college.db")
conn.executescript("""
CREATE TABLE IF NOT EXISTS timetable_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    section TEXT NOT NULL,
    subject TEXT NOT NULL,
    faculty_id TEXT NOT NULL,
    room TEXT NOT NULL,
    day TEXT NOT NULL,
    slot INTEGER NOT NULL
);
""")
conn.commit()
conn.close()
print("timetable_entries table created")