"""Write the figures the dashboard reads: dashboard/data.js."""

import json

from analysis import ROOT, STRONG_FROM, WEAK_BELOW, analyse_all, load_scores
from report import template_report

OUTPUT = ROOT / "dashboard" / "data.js"


def dashboard_data(scores):
    students = analyse_all(scores)
    for student in students:
        student["report"] = template_report(student)
    return {
        "first_date": scores["date"].min(),
        "last_date": scores["date"].max(),
        "weak_below": WEAK_BELOW,
        "strong_from": STRONG_FROM,
        "students": students,
    }


def main():
    data = json.dumps(dashboard_data(load_scores()), indent=1)
    # A script file, not JSON, so the page also works when opened straight from disk
    OUTPUT.write_text(f"window.TUTORLENS = {data};\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
