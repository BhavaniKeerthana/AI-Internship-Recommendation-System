import sqlite3
import pandas as pd
import pickle
import os
from sklearn.feature_extraction.text import TfidfVectorizer

print("🤖 Training AI Model...")

os.makedirs("model", exist_ok=True)

conn = sqlite3.connect("internships.db")
df = pd.read_sql_query("SELECT * FROM internships", conn)
conn.close()

# Combine role + skills
df["combined"] = df["role"] + " " + df["skills"]

vectorizer = TfidfVectorizer()
tfidf_matrix = vectorizer.fit_transform(df["combined"])

# Save model
pickle.dump(vectorizer, open("model/vectorizer.pkl", "wb"))
pickle.dump(tfidf_matrix, open("model/tfidf_matrix.pkl", "wb"))
df.to_pickle("model/data.pkl")

print("✅ Model Trained Successfully!")