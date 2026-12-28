"""Rebuild the SQLite database from the CSV files in data/."""

import sqlite3
from contextlib import closing

import pandas as pd

from analysis import DATABASE, ROOT

COLUMNS = {
    "students": ["student_id", "class", "board", "school_type"],
    "topics": ["topic_id", "class", "board", "chapter_no", "chapter_name", "topic_name"],
    "scores": ["date", "student_id", "topic_id", "assessment_type", "marks_obtained", "max_marks"],
}


def build(database=DATABASE):
    """Load into a temporary file first, so bad data never replaces a good database."""
    temporary = database.with_suffix(".tmp")
    temporary.unlink(missing_ok=True)
    try:
        with closing(sqlite3.connect(temporary)) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.executescript((ROOT / "sql" / "schema.sql").read_text(encoding="utf-8"))
            for table, columns in COLUMNS.items():
                rows = pd.read_csv(ROOT / "data" / f"{table}.csv")[columns]
                rows.to_sql(table, conn, if_exists="append", index=False)
            conn.commit()
        temporary.replace(database)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    build()
    print(f"Wrote {DATABASE}")
