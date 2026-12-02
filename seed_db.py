import sqlite3

conn = sqlite3.connect("college.db")
cur = conn.cursor()

# Clear old data so you can run this file again safely
for t in ["rooms", "sections", "faculty", "courses", "unavailability"]:
    cur.execute(f"DELETE FROM {t}")

rooms = [("R101", 70, "class"), ("R102", 70, "class"), ("R103", 60, "class"),
         ("R104", 60, "class"), ("LAB1", 40, "lab"), ("LAB2", 40, "lab")]
cur.executemany("INSERT INTO rooms VALUES (?,?,?)", rooms)

sections = [("CSE-A", 60), ("CSE-B", 58), ("ECE-A", 55)]
cur.executemany("INSERT INTO sections VALUES (?,?)", sections)

faculty = [(f"F{i}", f"Faculty {i}") for i in range(1, 9)]
cur.executemany("INSERT INTO faculty VALUES (?,?)", faculty)

courses = [
    ("CSE-A", "DSA", "F1", 4, 0), ("CSE-A", "DBMS", "F2", 3, 0),
    ("CSE-A", "OS", "F3", 3, 0), ("CSE-A", "DSA-Lab", "F4", 2, 1),
    ("CSE-A", "Maths", "F5", 3, 0),
    ("CSE-B", "DSA", "F1", 4, 0), ("CSE-B", "DBMS", "F2", 3, 0),
    ("CSE-B", "OS", "F3", 3, 0), ("CSE-B", "DBMS-Lab", "F4", 2, 1),
    ("CSE-B", "Maths", "F5", 3, 0),
    ("ECE-A", "Signals", "F6", 4, 0), ("ECE-A", "Circuits", "F7", 3, 0),
    ("ECE-A", "Maths", "F5", 3, 0), ("ECE-A", "EC-Lab", "F8", 2, 1),
    ("ECE-A", "EM", "F7", 3, 0),
]
cur.executemany(
    "INSERT INTO courses (section, subject, faculty_id, sessions_per_week, needs_lab) "
    "VALUES (?,?,?,?,?)", courses)

unavail = [("F1", "Wed", s) for s in range(6)] + [("F6", "Fri", 4), ("F6", "Fri", 5)]
cur.executemany("INSERT INTO unavailability VALUES (?,?,?)", unavail)

conn.commit()

for t in ["rooms", "sections", "faculty", "courses", "unavailability"]:
    n = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"{t}: {n} rows")
conn.close()