import sqlite3
import pandas as pd

# Connect to the database
conn = sqlite3.connect("student_tracker.db")

# Run a SQL query and load the result into a pandas table
df = pd.read_sql("SELECT * FROM scores", conn)

# Work out the percentage for each row
df["score_pct"] = df["marks_obtained"] / df["max_marks"] * 100

# Average per student, highest first
summary = df.groupby("student_id")["score_pct"].mean().round(1)
print(summary.sort_values(ascending=False))

# Add topic names to each score (same as SQL JOIN)
topics = pd.read_sql("SELECT topic_id, chapter_name, topic_name FROM topics", conn)
df = df.merge(topics, on="topic_id")

# Pick one student (same as SQL WHERE)
student = "S08"
s = df[df["student_id"] == student]

# Monthly trend: "2026-10-01" -> "2026-10"
trend = s.groupby(s["date"].str[:7])["score_pct"].mean().round(1)
print("\nMonthly trend for", student)
print(trend)

# 3 weakest topics
weak = s.groupby("topic_name")["score_pct"].mean().round(1).sort_values().head(3)
print("\nWeakest topics for", student)
print(weak)

import os
from google import genai

# Turn the numbers into plain text
trend_text = trend.to_string()
weak_text = weak.to_string()

# The instructions we send to the AI
prompt = f"""
You are a friendly maths tutor writing to a student's parents.
Write a short progress report (4-5 sentences) for student {student}.

Monthly average scores (%):
{trend_text}

Weakest topics (average %):
{weak_text}

Be honest but encouraging. Mention the trend, name the weak topics,
and suggest what to practise next. Use only the numbers given above.
"""

# Send it to Gemini and show the reply
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt
)

print("\nAI progress report for", student)
print(response.text)
