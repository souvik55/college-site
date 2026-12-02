import sqlite3
from getpass import getpass
from werkzeug.security import generate_password_hash

username = input("Username to change: ").strip().lower()
conn = sqlite3.connect("college.db")

if not conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
    print("No such user.")
else:
    new = getpass("New password (min 6 characters): ")
    again = getpass("Repeat it: ")
    if len(new) < 6:
        print("Too short. Nothing changed.")
    elif new != again:
        print("The two passwords do not match. Nothing changed.")
    else:
        conn.execute("UPDATE users SET password_hash = ? WHERE username = ?",
                     (generate_password_hash(new), username))
        conn.commit()
        print(f"Password changed for {username}.")
conn.close()