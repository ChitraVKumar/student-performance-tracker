import json
import re
import shutil
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

import build_database  # noqa: E402
import report  # noqa: E402
from analysis import DATABASE, analyse_all, analyse_student, load_scores, topic_status, trend  # noqa: E402
from build_dashboard import OUTPUT, dashboard_data  # noqa: E402


@pytest.fixture(scope="module")
def scores():
    return load_scores()


@pytest.fixture(scope="module")
def students(scores):
    return {s["student_id"]: s for s in analyse_all(scores)}


def sql_results():
    """Run every query in analysis.sql, keyed by its number."""
    text = (ROOT / "sql" / "analysis.sql").read_text(encoding="utf-8")
    parts = re.split(r"-- (Q\d+):", text)[1:]
    with closing(sqlite3.connect(DATABASE)) as conn:
        return {name: pd.read_sql(f"-- {query}", conn) for name, query in zip(parts[::2], parts[1::2])}


def test_loads_from_any_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert len(load_scores()) == 326


def test_missing_database_is_reported(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_scores(tmp_path / "missing.db")


def test_s08_figures(students):
    s08 = students["S08"]
    assert [m["average"] for m in s08["months"]] == [52.5, 42.2, 38.4]
    assert [(t["topic"], t["average"]) for t in s08["topics"][:3]] == [
        ("Word problems", 32.0), ("Area of polygons", 35.0), ("Surface area", 35.0),
    ]


def test_sql_and_python_agree(students):
    results = sql_results()
    for row in results["Q1"].itertuples():
        assert students[row.student_id]["average"] == pytest.approx(row.avg_score_pct, abs=0.11)
    for student_id, rows in results["Q4"].groupby("student_id"):
        averages = [m["average"] for m in students[student_id]["months"]]
        assert averages == pytest.approx(rows["avg_score_pct"].tolist(), abs=0.11)
    for student_id, rows in results["Q5"].groupby("student_id"):
        assert [t["topic"] for t in students[student_id]["topics"][:3]] == rows["topic_name"].tolist()
    gaps = results["Q6"].set_index("student_id")["gap_pct"].to_dict()
    expected = {sid: s["gap"] for sid, s in students.items() if s["gap"] is not None}
    assert gaps == pytest.approx(expected, abs=0.11)


def test_matches_the_excel_summary(students):
    summary = pd.read_csv(ROOT / "data" / "students.csv")
    for row in summary.to_dict("records"):
        assert students[row["student_id"]]["average"] == pytest.approx(float(row["avg_score_%"].rstrip("%")), abs=0.11)


def test_no_comparison_without_classmates(students):
    assert students["S06"]["gap"] is None
    assert students["S06"]["gap_trend"]["direction"] == "Not enough data"


def test_unknown_student(scores):
    with pytest.raises(ValueError):
        analyse_student(scores, "S99")


@pytest.mark.parametrize("average, status", [
    (49.9, "Weak"), (50, "Needs practice"), (69.9, "Needs practice"), (70, "Strong"),
])
def test_topic_status(average, status):
    assert topic_status(average) == status


def test_trend_direction():
    dates = pd.Series(pd.date_range("2026-10-01", periods=10).astype(str))
    assert trend(dates, range(10))["direction"] == "Rising"
    assert trend(dates, range(10))["slope"] == 30
    assert trend(dates, range(10, 0, -1))["direction"] == "Falling"
    assert trend(dates, [50, 60] * 5)["direction"] == "No clear change"
    assert trend(dates[:2], [1, 2])["direction"] == "Not enough data"


def test_writes_a_report_for_every_student(tmp_path):
    assert report.main(["--output", str(tmp_path)]) == 0
    written = {p.name: p.read_text(encoding="utf-8") for p in tmp_path.iterdir()}
    committed = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "reports" / "students").iterdir()}
    assert len(written) == 12
    assert written == committed


def test_parent_report_names_no_other_student(students):
    for student_id, student in students.items():
        assert set(re.findall(r"S\d\d", report.template_report(student))) == {student_id}


def fake_client(text):
    return SimpleNamespace(models=SimpleNamespace(generate_content=lambda **_: SimpleNamespace(text=text)))


def test_ai_report_accepts_figures_from_the_data(students):
    text = "S08 went from 52.5% in October to 38.4% in December. Word problems scored 32%."
    assert report.ai_report(students["S08"], fake_client(text)) == text


@pytest.mark.parametrize("text", ["S08 scored 61.0% in December.", "S08 scored 61 percent.", "", None])
def test_ai_report_rejects_invented_or_empty_text(students, text):
    with pytest.raises(ValueError):
        report.ai_report(students["S08"], fake_client(text))


def test_ai_needs_a_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(SystemExit, match="GEMINI_API_KEY"):
        report.main(["--ai"])


def test_database_rebuilds_from_the_csv_files(tmp_path):
    rebuilt = tmp_path / "tracker.db"
    build_database.build(rebuilt)
    pd.testing.assert_frame_equal(load_scores(rebuilt), load_scores())


def test_bad_data_does_not_replace_the_database(tmp_path, monkeypatch):
    shutil.copytree(ROOT / "data", tmp_path / "data")
    shutil.copytree(ROOT / "sql", tmp_path / "sql")
    with open(tmp_path / "data" / "scores.csv", "a", encoding="utf-8") as f:
        f.write("2026-12-11,S01,C6-01A,Test,30,25,,,,,,,,\n")
    database = tmp_path / "tracker.db"
    database.write_text("original")
    monkeypatch.setattr(build_database, "ROOT", tmp_path)
    with pytest.raises(pd.errors.DatabaseError):
        build_database.build(database)
    assert database.read_text() == "original"


def test_dashboard_data_is_up_to_date(scores):
    text = OUTPUT.read_text(encoding="utf-8")
    saved = json.loads(text.removeprefix("window.TUTORLENS = ").removesuffix(";\n"))
    assert saved == dashboard_data(scores)
