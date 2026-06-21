import sqlite3

conn = sqlite3.connect("internships.db")
cursor = conn.cursor()

# Internship Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS internships (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT,
    role TEXT,
    location TEXT,
    stipend TEXT,
    duration TEXT,
    skills TEXT,
    internship_type TEXT,
    source TEXT
          
)
""")

# Users Table (Skills Added)
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT UNIQUE,
    password TEXT,
    role TEXT,
    skills TEXT
)
""")

# Notification Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    message TEXT
)
""")

conn.commit()
conn.close()

print("✅ Database Created Successfully!")