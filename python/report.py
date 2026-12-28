"""Write a progress report for the parents of each student.

    python python/report.py                 every student, written from a template
    python python/report.py --student S08   one student
    python python/report.py --ai            written by Gemini (needs GEMINI_API_KEY)
"""

import argparse
import os
import re
import sys
from datetime import date
from pathlib import Path

from analysis import ROOT, WEAK_BELOW, analyse_student, load_scores

GEMINI_MODEL = "gemini-3.5-flash-lite"
REPORTS = ROOT / "reports"


def month_name(month):
    return date.fromisoformat(f"{month}-01").strftime("%B")


def focus_topics(student, count=3):
    """The weakest topics, leaving out any the student is already strong in."""
    return [t for t in student["topics"] if t["status"] != "Strong"][:count]


def times(count):
    return "once" if count == 1 else f"{count} times"


def describe(topic):
    return f"{topic['topic']} ({topic['chapter']}): {topic['average']}%, assessed {times(topic['assessments'])}"


def template_report(student):
    """A short report built from fixed sentences, so it works without an AI key."""
    first, last = student["months"][0], student["months"][-1]
    name = student["student_id"]
    movement = f"from {first['average']}% in {month_name(first['month'])} to {last['average']}% in {month_name(last['month'])}"
    direction = student["trend"]["direction"]
    if direction == "Rising":
        trend = f"Scores are improving. The monthly average went {movement}."
    elif direction == "Falling":
        trend = f"Scores have fallen. The monthly average went {movement}, so some extra support now would help."
    else:
        trend = f"The monthly average went {movement}. Scores vary from one assessment to the next, so this is not a clear trend."

    lines = [
        f"{name} has completed {student['assessments']} maths assessments, with an average score of {student['average']}%.",
        trend,
    ]

    strengths = [t for t in reversed(student["topics"]) if t["status"] == "Strong" and t["assessments"] > 1][:2]
    if strengths:
        names = " and ".join(f"**{t['topic']}** ({t['average']}%)" for t in strengths)
        lines.append(f"Going well: {names}.")

    focus = focus_topics(student)
    paragraphs = [" ".join(lines)]
    if focus:
        paragraphs.append("**What to practise next**\n\n" + "\n".join(f"- {describe(t)}" for t in focus))
        if any(t["assessments"] == 1 for t in focus):
            paragraphs.append(
                "A topic assessed once may just have been a hard day, so it will be checked again before drawing conclusions."
            )
    else:
        paragraphs.append("Every topic so far is at a strong level, so the next step is harder problems.")
    return "\n\n".join(paragraphs)


def build_prompt(student):
    months = "\n".join(f"- {month_name(m['month'])}: {m['average']}%" for m in student["months"])
    focus = "\n".join(f"- {describe(t)}" for t in focus_topics(student)) or "- None: every topic is strong"
    return f"""You are a friendly maths tutor writing to a student's parents.
Write a short progress report (4-5 sentences) for student {student['student_id']}.

Average over all {student['assessments']} assessments: {student['average']}%

Monthly average scores:
{months}

Trend: {student['trend']['direction']}

Topics to practise:
{focus}

Be honest but encouraging. Mention the trend, name the topics to practise,
and suggest what to do next. Say so if a topic was assessed only once.
Use only the numbers given above, written exactly as shown, and do not
calculate new ones."""


def unsupported_percentages(text, prompt):
    """Percentages in the AI's text that were not in the data it was given."""
    def found(s):
        return {float(n) for n in re.findall(r"(\d+(?:\.\d+)?)\s*(?:%|per\s?cent)", s)}

    return sorted(found(text) - found(prompt))


def ai_report(student, client):
    """Ask Gemini for the report and reject it if it contains invented figures."""
    prompt = build_prompt(student)
    text = (client.models.generate_content(model=GEMINI_MODEL, contents=prompt).text or "").strip()
    if not text:
        raise ValueError("Gemini returned an empty report")
    invented = unsupported_percentages(text, prompt)
    if invented:
        raise ValueError(f"Gemini used percentages that are not in the data: {invented}")
    return text


def gemini_client():
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        sys.exit("Set GEMINI_API_KEY to use --ai, or leave out --ai to use the template.")
    from google import genai

    return genai.Client(api_key=key)


def as_markdown(student, body, author):
    return (
        f"# Maths progress report: {student['student_id']}\n\n"
        f"Class {student['class']} · {student['board']}\n\n"
        f"{body}\n\n"
        f"---\n_{author}. Based on simulated data. Topics below {WEAK_BELOW}% are treated as weak._\n"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="Write progress reports for parents.")
    parser.add_argument("--student", help="one student ID, such as S08 (default: every student)")
    parser.add_argument("--ai", action="store_true", help="have Gemini write the reports")
    parser.add_argument("--output", type=Path, help="folder to write to")
    args = parser.parse_args(argv)

    scores = load_scores()
    known = sorted(scores["student_id"].unique())
    if args.student and args.student not in known:
        parser.error(f"unknown student {args.student}; choose from {', '.join(known)}")

    client = gemini_client() if args.ai else None
    author = f"Written by {GEMINI_MODEL}" if args.ai else "Written from a template"
    folder = args.output or REPORTS / ("ai" if args.ai else "students")
    folder.mkdir(parents=True, exist_ok=True)

    failed = 0
    for student_id in [args.student] if args.student else known:
        student = analyse_student(scores, student_id)
        try:
            body = ai_report(student, client) if args.ai else template_report(student)
        except Exception as error:  # one failed AI call should not lose the other reports
            print(f"{student_id}: not written. {error}", file=sys.stderr)
            failed += 1
            continue
        path = folder / f"{student_id}.md"
        path.write_text(as_markdown(student, body, author), encoding="utf-8")
        print(f"{student_id}: {path}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
