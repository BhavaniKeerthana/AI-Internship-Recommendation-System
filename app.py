from flask import Flask, render_template, request, redirect, session
import sqlite3
import pickle
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
import subprocess
import smtplib
from email.mime.text import MIMEText
import os
from groq import Groq
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)
app.secret_key = "internship_secret"
# ================= OPENAI CLIENT =================
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# ================= EMAIL FUNCTION =================
def send_email(to_email, subject, message):
    try:
        sender_email = "bhavanikeerthana19@gmail.com"
        app_password = os.getenv("EMAIL_PASSWORD")

        msg = MIMEText(message)
        msg["Subject"] = subject
        msg["From"] = sender_email
        msg["To"] = to_email

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, app_password)
        server.sendmail(sender_email, to_email, msg.as_string())
        server.quit()

        print("Email sent to:", to_email)

    except Exception as e:
        print("Email failed:", e)

# ================= RETRAIN MODEL =================
def retrain_model():
    subprocess.run(["python", "train_model.py"])

# ================= AI SCAM DETECTION =================
def ai_detect_scam(internship):

    text = f"""
    {internship['company']}
    {internship['role']}
    {internship['skills']}
    {internship['duration']}
    {internship['stipend']}
    """.lower()

    risk_score = 0

    high_risk_keywords = [
        "registration fee",
        "security deposit",
        "pay before joining",
        "limited seats pay now",
        "earn 50000 without experience"
    ]

    medium_risk_keywords = [
        "training fee",
        "unpaid internship",
        "no interview",
        "instant selection"
    ]

    for word in high_risk_keywords:
        if word in text:
            risk_score += 2

    for word in medium_risk_keywords:
        if word in text:
            risk_score += 1

    try:
        stipend_value = int(''.join(filter(str.isdigit, internship['stipend'])))
        if stipend_value > 50000:
            risk_score += 2
    except:
        pass

    if risk_score >= 3:
        return "<span style='color:red;'>🔴 High Risk</span>"
    elif risk_score == 2:
        return "<span style='color:orange;'>🟡 Medium Risk</span>"
    else:
        return "<span style='color:green;'>🟢 Low Risk</span>"

# ================= HOME =================
@app.route("/")
def home():
    return render_template("index.html")

# ================= REGISTER =================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        conn = sqlite3.connect("internships.db")
        cursor = conn.cursor()

        email = request.form["email"]

        # 🔎 ADD THIS CHECK
        cursor.execute("SELECT * FROM users WHERE email=?", (email,))
        existing_user = cursor.fetchone()

        if existing_user:
            conn.close()
            return "Email already registered! Please login."

        # ✅ THEN INSERT
        cursor.execute("""
        INSERT INTO users (name,email,password,role,skills)
        VALUES (?,?,?,?,?)
        """, (
            request.form["name"],
            email,
            request.form["password"],
            request.form["role"],
            request.form.get("skills", "")
        ))

        conn.commit()
        conn.close()
        return redirect("/login")

    return render_template("register.html")

# ================= LOGIN =================
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":

        conn = sqlite3.connect("internships.db")
        cursor = conn.cursor()

        cursor.execute("""
        SELECT * FROM users WHERE email=? AND password=?
        """, (request.form["email"], request.form["password"]))

        user = cursor.fetchone()
        conn.close()

        if user:
            session["user"] = user[1]
            session["email"] = user[2]
            session["user_id"] = user[0]
            session["role"] = user[4]
            return redirect("/dashboard")

        return "Invalid Login"

    return render_template("login.html")

# ================= DASHBOARD =================
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")

    return render_template("dashboard.html",
                           role=session["role"])

# ================= UPLOAD =================
@app.route("/upload", methods=["GET","POST"])
def upload():

    if session.get("role") != "Company":
        return "Unauthorized"

    if request.method == "POST":

        internship_skills = request.form["skills"].lower()
        internship_skill_list = [s.strip() for s in internship_skills.split(",")]

        conn = sqlite3.connect("internships.db")
        cursor = conn.cursor()

        # Insert internship as Approved
        cursor.execute("""
        INSERT INTO internships
        (company, role, location, stipend, duration, skills, internship_type, source)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session["user"],
            request.form["role"],
            request.form["location"],
            request.form["stipend"],
            request.form["duration"],
            request.form["skills"],
            request.form["internship_type"],
            "Company Upload"
            
        ))

        conn.commit()

        # Get all students with skills
        cursor.execute("SELECT email, skills FROM users WHERE LOWER(role)='student'")
        students = cursor.fetchall()

        conn.close()

        # Check skill match and send mail
        for student in students:
            student_email = student[0]
            student_skills = student[1].lower()
            student_skill_list = [s.strip() for s in student_skills.split(",")]

            # Check if at least one skill matches
            matched = set(internship_skill_list) & set(student_skill_list)

            if matched:
                send_email(
                    student_email,
                    "Matched Internship Opportunity!",
                    f"""
Good News! 🎉

A new internship matches your skills.

Company: {session['user']}
Role: {request.form['role']}
Location: {request.form['location']}
Stipend: {request.form['stipend']}
Duration: {request.form['duration']}

Matched Skills: {', '.join(matched)}

Login to check full details.
"""
                )

        retrain_model()

        return "Internship Uploaded & Emails Sent to Matched Students!"

    return render_template("upload.html")

# ================= RECOMMEND =================
@app.route("/recommend", methods=["GET","POST"])
def recommend():

    if session.get("role") != "Student":
        return "Unauthorized"

    if request.method == "POST":

        skills = request.form["skills"].strip().lower()
        location = request.form["location"].strip().lower()
        internship_type = request.form.get("internship_type", "").lower()

        conn = sqlite3.connect("internships.db")
        df = pd.read_sql_query("SELECT * FROM internships", conn)
        conn.close()

        if df.empty:
            return render_template("recommend.html",
                                   tables="No internships available")

        # Clean columns
        df["location"] = df["location"].fillna("").str.lower()
        df["skills"] = df["skills"].fillna("")
        df["internship_type"] = df["internship_type"].fillna("").str.lower()

        # LOCATION FILTER
        if location:
            df_filtered = df[df["location"].str.contains(location, case=False, na=False)]
        else:
            df_filtered = df

        # INTERNSHIP TYPE FILTER
        if internship_type:
            df_filtered = df_filtered[df_filtered["internship_type"] == internship_type]

        if df_filtered.empty:
            df_filtered = df

        # ================= SKILL SIMILARITY =================
        vectorizer = pickle.load(open("model/vectorizer.pkl","rb"))

        user_vector = vectorizer.transform([skills])
        tfidf_filtered = vectorizer.transform(df_filtered["skills"])

        similarity = cosine_similarity(user_vector, tfidf_filtered)
        df_filtered["match_score"] = similarity[0]

        results = df_filtered.sort_values(by="match_score", ascending=False)
        results = results.head(5).copy()

        # ================= SKILL ANALYSIS =================
        student_skills = [s.strip().lower() for s in skills.split(",")]

        def analyze_skills(row):
            internship_skills = [s.strip().lower() for s in str(row["skills"]).split(",")]

            matched = [skill for skill in internship_skills if skill in student_skills]
            missing = [skill for skill in internship_skills if skill not in student_skills]

            matched_html = ", ".join(matched) if matched else "None"

            if not missing:
                missing_html = "<span style='color:green;'>No Missing Skills</span>"
            else:
                missing_html = "<span style='color:red;'>" + ", ".join(missing) + "</span>"

            return pd.Series([matched_html, missing_html])

        results[["Matched Skills", "Missing Skills"]] = results.apply(analyze_skills, axis=1)

        # ================= RISK LEVEL =================
        results["Risk Level"] = results.apply(
            lambda row: ai_detect_scam({
                "company": row["company"],
                "role": row["role"],
                "skills": row["skills"],
                "duration": row["duration"],
                "stipend": row["stipend"]
            }), axis=1
        )

        # Rename skills column
        results = results.rename(columns={"skills": "Required Skills"})

        # Final Table
        results = results[[
            "company",
            "role",
            "location",
            "internship_type",
            "stipend",
            "duration",
            "Required Skills",
            "Matched Skills",
            "Missing Skills",
            "Risk Level"
        ]]

        return render_template("recommend.html",
                               tables=results.to_html(index=False, escape=False))

    return render_template("recommend.html")

# ================= SMART AI CHATBOT =================
@app.route("/smart_chatbot", methods=["GET", "POST"])
def smart_chatbot():

    response = ""
    user_message = ""

    if request.method == "POST":
        user_message = request.form["message"].strip().lower()

        try:
            # ---------- DATABASE ACCESS ----------
            conn = sqlite3.connect("internships.db")
            df = pd.read_sql_query("SELECT * FROM internships", conn)
            conn.close()

            # ==================================================
            # CASE 1: USER PROVIDES SKILLS (comma separated)
            # Example: python, sql, excel
            # ==================================================
            if "," in user_message:

                if df.empty:
                    response = "No internships available currently."
                else:
                    vectorizer = pickle.load(open("model/vectorizer.pkl", "rb"))

                    user_vector = vectorizer.transform([user_message])
                    tfidf_matrix = vectorizer.transform(df["skills"])

                    similarity = cosine_similarity(user_vector, tfidf_matrix)
                    df["match_score"] = similarity[0]

                    top = df.sort_values(
                        by="match_score",
                        ascending=False
                    ).head(3)

                    result_text = "🔎 TOP MATCHING INTERNSHIPS\n\n"

                    for _, row in top.iterrows():
                        result_text += (
                            f"Company: {row['company']}\n"
                            f"Role: {row['role']}\n"
                            f"Location: {row['location']}\n"
                            f"Stipend: {row['stipend']}\n"
                            f"Required Skills: {row['skills']}\n"
                            f"----------------------------------\n\n"
                        )

                    response = result_text

            # ==================================================
            # CASE 2: USER WANTS ROADMAP / CAREER GUIDANCE
            # ==================================================
            elif "interested" in user_message or "roadmap" in user_message:

                prompt = f"""
User career query: {user_message}

Provide response in the following format:

1. Required Technical Skills
   - Bullet points

2. Soft Skills
   - Bullet points

3. Step-by-Step Learning Roadmap
   - Clear numbered phases

4. Projects to Build
   - Bullet points

5. Internship Preparation Tips
   - Bullet points

Keep response clean, structured, and professional.
Do NOT use markdown symbols like ** or ###.
Use proper spacing.
"""

                completion = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a professional career guidance AI assistant."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    temperature=0.5,
                    max_tokens=900
                )

                response = completion.choices[0].message.content

            # ==================================================
            # DEFAULT GENERAL CHAT
            # ==================================================
            else:

                completion = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=[
                        {
                            "role": "system",
                            "content": """
You are an AI assistant for an Internship Recommendation System.

Always respond in:
- Clear bullet points
- Proper spacing
- Professional tone
- No markdown symbols
"""
                        },
                        {
                            "role": "user",
                            "content": user_message
                        }
                    ],
                    temperature=0.6,
                    max_tokens=600
                )

                response = completion.choices[0].message.content

        except Exception as e:
            response = f"Error: {str(e)}"

    return render_template(
        "smart_chatbot.html",
        response=response,
        user_message=user_message
    )
# ================= LOGOUT =================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)