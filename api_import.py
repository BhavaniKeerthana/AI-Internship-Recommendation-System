import requests
import sqlite3

print("🌐 Importing Government Internship Data...")

API_KEY = "YOUR_REAL_KEY"
RESOURCE_ID = "YOUR_REAL_RESOURCE_ID"

url = f"https://api.data.gov.in/resource/{RESOURCE_ID}?api-key={API_KEY}&format=json"

response = requests.get(url)
print("Status Code:", response.status_code)

if response.status_code == 200:
    data = response.json()

    records = data.get("records") or data.get("result", {}).get("records", [])

    if not records:
        print("⚠ No records found")
        exit()

    conn = sqlite3.connect("internships.db")
    cursor = conn.cursor()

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

    for item in records:
        print("Sample Record:", item)

        cursor.execute("""
        INSERT INTO internships
        (company, role, location, stipend, duration, skills, internship_type, source)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            item.get("organisation_name", "Government Dept"),
            item.get("title", "Intern"),
            item.get("state", "India"),
            "N/A",
            "N/A",
            "General",
            "Government",
            "API"
        ))

    conn.commit()
    conn.close()

    print("✅ Import Successful")
else:
    print("❌ API Failed:", response.text)