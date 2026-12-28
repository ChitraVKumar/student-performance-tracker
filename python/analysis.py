"""Load the tracker database and work out how each student is doing."""

import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATABASE = ROOT / "database" / "student_tracker.db"

# Same thresholds as the Topic_Performance sheet in the Excel workbook
WEAK_BELOW = 50
STRONG_FROM = 70

# A trend is called clear when shuffling the dates rarely produces one as steep
CLEAR_TREND_P = 0.05
SHUFFLES = 10_000


def load_scores(database=DATABASE):
    """One row per assessment, joined to its student and topic."""
    if not Path(database).exists():
        raise FileNotFoundError(f"Database not found: {database}")
    query = """
        SELECT s.score_id, s.date, s.student_id, s.topic_id, s.assessment_type,
               s.marks_obtained, s.max_marks,
               st.class, st.board, st.school_type,
               t.chapter_no, t.chapter_name, t.topic_name
        FROM scores s
        JOIN students st ON st.student_id = s.student_id
        JOIN topics t ON t.topic_id = s.topic_id
        ORDER BY s.date, s.score_id
    """
    with closing(sqlite3.connect(database)) as conn:
        scores = pd.read_sql(query, conn)
    scores["score_pct"] = scores["marks_obtained"] / scores["max_marks"] * 100
    scores["month"] = scores["date"].str[:7]
    return add_classmate_scores(scores)


def add_classmate_scores(scores):
    """Add the average that other students got on the same topic.

    Each classmate counts once, however many times they were assessed.
    The value is missing when nobody else has been assessed on the topic.
    """
    averages = scores.groupby(["topic_id", "student_id"])["score_pct"].mean()
    by_topic = averages.groupby("topic_id").agg(["sum", "count"])
    own = pd.MultiIndex.from_frame(scores[["topic_id", "student_id"]])
    totals = by_topic.loc[scores["topic_id"]]

    others = totals["count"].to_numpy() - 1
    others_sum = totals["sum"].to_numpy() - averages.loc[own].to_numpy()
    scores = scores.copy()
    scores["classmates_pct"] = np.where(others > 0, others_sum / np.maximum(others, 1), np.nan)
    scores["gap"] = scores["score_pct"] - scores["classmates_pct"]
    return scores


def topic_status(average):
    if average < WEAK_BELOW:
        return "Weak"
    if average < STRONG_FROM:
        return "Needs practice"
    return "Strong"


def trend(dates, values, seed=0):
    """Slope in points per 30 days, and how often chance alone is as steep."""
    days = pd.to_datetime(dates).map(pd.Timestamp.toordinal).to_numpy(dtype=float)
    values = np.asarray(values, dtype=float)
    if len(values) < 3 or np.ptp(days) == 0:
        return {"slope": None, "p_value": None, "direction": "Not enough data"}

    days -= days.mean()
    weights = days / (days**2).sum() * 30
    slope = weights @ values
    rng = np.random.default_rng(seed)
    shuffled = rng.permuted(np.tile(values, (SHUFFLES, 1)), axis=1) @ weights
    as_steep = np.count_nonzero(np.abs(shuffled) >= abs(slope) - 1e-9)
    p_value = (as_steep + 1) / (SHUFFLES + 1)

    direction = "No clear change"
    if p_value < CLEAR_TREND_P:
        direction = "Rising" if slope > 0 else "Falling"
    return {"slope": round(float(slope), 1), "p_value": round(float(p_value), 4), "direction": direction}


def _rounded(value):
    return None if pd.isna(value) else round(float(value), 1)


def analyse_student(scores, student_id):
    """Every figure used in a student's report and dashboard page."""
    s = scores[scores["student_id"] == student_id]
    if s.empty:
        raise ValueError(f"No scores for student {student_id}")

    months = [
        {
            "month": month,
            "average": _rounded(g["score_pct"].mean()),
            "classmates": _rounded(g["classmates_pct"].mean()),
            "gap": _rounded(g["gap"].mean()),
            "assessments": len(g),
        }
        for month, g in s.groupby("month")
    ]
    topics = [
        {
            "topic_id": topic_id,
            "chapter": g["chapter_name"].iloc[0],
            "topic": g["topic_name"].iloc[0],
            "average": _rounded(g["score_pct"].mean()),
            "status": topic_status(g["score_pct"].mean()),
            "assessments": len(g),
        }
        for topic_id, g in s.groupby("topic_id")
    ]
    topics.sort(key=lambda t: (t["average"], t["topic_id"]))

    average = s["score_pct"].mean()
    score_trend = trend(s["date"], s["score_pct"])
    compared = s.dropna(subset=["gap"])
    first = s.iloc[0]
    return {
        "student_id": student_id,
        "class": int(first["class"]),
        "board": first["board"],
        "assessments": len(s),
        "average": _rounded(average),
        "change": round(months[-1]["average"] - months[0]["average"], 1),
        "trend": score_trend,
        "gap": _rounded(s["gap"].mean()),
        "gap_trend": trend(compared["date"], compared["gap"]),
        "months": months,
        "topics": topics,
        "weak_topics": sum(t["status"] == "Weak" for t in topics),
        "needs_attention": bool(average < WEAK_BELOW or score_trend["direction"] == "Falling"),
    }


def analyse_all(scores):
    return [analyse_student(scores, sid) for sid in sorted(scores["student_id"].unique())]
