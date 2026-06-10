import sqlite3

conn = sqlite3.connect("cyberguard.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS scores(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    score INTEGER
)
""")

conn.commit()
conn.close()