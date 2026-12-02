import sqlite3
conn = sqlite3.connect("college.db")
conn.execute("UPDATE rooms SET capacity = 70 WHERE name = 'R101'")
conn.commit()
print("R101 capacity is now 70")