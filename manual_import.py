import pandas as pd
import sqlite3

print("📥 Importing Manual Internship Data...")

# Load CSV
df = pd.read_csv("data/manual_data.csv")

# Rename columns
df = df.rename(columns={
    "Company Name": "company",
    "Role": "role",
    "Location": "location",
    "Stipend": "stipend",
    "Duration": "duration",
    "Skills": "skills",
    "Internship Type": "internship_type",
    "Source": "source"
})

conn = sqlite3.connect("internships.db")

df.to_sql("internships", conn, if_exists="append", index=False)

conn.close()

print("✅ Manual Data Imported Successfully!")