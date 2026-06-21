import pandas as pd
import pickle
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

# ---------------- SAMPLE TRAINING DATA ----------------
data = {
    "text": [
        "Python developer internship 3 months 10000 stipend company verified",
        "Data science internship 6 months 15000 stipend government certified",
        "Internship registration fee required pay 5000 processing fee",
        "Work from home pay 70000 1 month no experience required",
        "Security deposit required before joining internship"
    ],
    "label": [0, 0, 1, 1, 1]  # 0 = Safe, 1 = Scam
}

df = pd.DataFrame(data)

# ---------------- VECTORIZER ----------------
vectorizer = TfidfVectorizer()
X = vectorizer.fit_transform(df["text"])
y = df["label"]

# ---------------- MODEL ----------------
model = LogisticRegression()
model.fit(X, y)

# ---------------- SAVE MODEL ----------------
pickle.dump(model, open("model/scam_model.pkl", "wb"))
pickle.dump(vectorizer, open("model/scam_vectorizer.pkl", "wb"))

print("AI Scam Model Trained Successfully!")