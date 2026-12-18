# TutorLens

**AI progress reports for tutors.**
TutorLens turns raw test scores into trend analysis and parent-ready progress reports written by AI.

> Independent case study built on simulated (dummy) data. Student IDs are anonymised (S01–S12).

## What it does
- Tracks maths scores for 12 students (Classes 6–9; CBSE, Telangana SSC and Cambridge)
- Finds each student's average, monthly trend and weakest topics
- Uses Gemini AI to write a short progress report for parents, based only on the student's numbers

## Example finding
Student **S08**'s average fell from **52.5% (Oct) → 42.2% (Nov) → 38.4% (Dec)**.
The weakest topics were **Word problems (32%)**, **Area of polygons (35%)** and **Surface area (35%)**, pointing to applied maths as the area to practise next.

## Tools
Excel · SQL (SQLite) · Python (pandas) · Gemini AI · Power BI *(in progress)*

## Project structure
| Folder | Contents |
|---|---|
| `data/` | Excel workbook and CSV exports (students, topics, scores) |
| `database/` | SQLite database `student_tracker.db` |
| `sql/` | `schema.sql` (table design) and `analysis.sql` (analysis queries) |
| `python/` | `report.py` (analysis + AI report) and `requirements.txt` |

## Status
🚧 In progress: next up are reports for every student, deeper analysis and a Power BI dashboard.
