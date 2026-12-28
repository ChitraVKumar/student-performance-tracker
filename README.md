# TutorLens

**Which students need help, what should they practise, and how do you tell their parents?**

TutorLens turns a tutor's raw test scores into a trend analysis, an interactive dashboard and a
progress report for each student's parents.

> Independent case study built on simulated data. The 12 student IDs (S01–S12) do not refer to real people.

**[Read the full report](REPORT.md)** · [See a parent report](reports/students/S08.md) · [See the code](python/analysis.py)

![Dashboard overview](images/dashboard.png)

## Key results

| | |
|---|---|
| **2 of 12 students need attention** | S07 and S08 both show a clear fall in scores. S08 also has the lowest average, at 45.4%. |
| **S08 fell from 52.5% to 38.4%** | But classmates also dropped on the same topics. S08 trailed them by 10.5 points in October and 14.7 in December, which is not a clear widening. |
| **7 of 17 weak topics rest on one assessment** | They include S08's three lowest: word problems, area of polygons and surface area. The reports say so and suggest checking again. |
| **12 parent reports from one command** | Each uses only that student's figures and never mentions another student. |

## How it works

1. **Collect.** Scores are entered in an Excel workbook that checks each entry, then exported to CSV.
2. **Store.** A SQLite database links students, topics and scores, and rejects impossible marks.
3. **Analyse.** SQL and pandas work out averages, trends, weak topics and the gap to classmates on the same topics.
4. **Show.** A dashboard in HTML, CSS and JavaScript lets the tutor filter by class and open any student.
5. **Report.** A template writes each parent report. Gemini AI can write them instead, and any report with a percentage that is not in the data is rejected.

![A student's page in the dashboard](images/student-page.png)

## Run it

You need Python 3.11 or newer. To see the dashboard, just open `dashboard/index.html` in a browser.

```bash
git clone https://github.com/ChitraVKumar/student-performance-tracker.git
cd student-performance-tracker
pip install -r python/requirements.txt

python python/report.py                 # a report for every student, in reports/students/
python python/report.py --student S08   # one student
python python/build_dashboard.py        # refresh the dashboard's figures
python -m pytest                        # run the tests
```

**To have Gemini write the reports,** set your own key in `GEMINI_API_KEY` and add `--ai`. The
reports go to `reports/ai/`. This sends the student's ID, scores and topic names to Google.

**To add new scores,** update the CSV files in `data/`, then run `python python/build_database.py`
followed by the report and dashboard commands.

## What is in the repository

| Path | Contents |
|---|---|
| `REPORT.md` | Findings, method and limits |
| `dashboard/` | The interactive dashboard |
| `reports/students/` | A parent report for each student |
| `python/` | Analysis, reports, and scripts that build the dashboard data and database |
| `sql/` | Table design and six analysis queries |
| `data/` | Excel workbook and CSV exports |
| `database/` | SQLite database |
| `tests/` | Checks that SQL, Python, the workbook export and the reports agree |

## Skills shown

- **Data analysis:** fair comparisons, trend testing, knowing when there is too little data
- **SQL:** relational design, constraints, joins, common table expressions, window functions
- **Python:** pandas, NumPy, command-line tools, pytest
- **Web development:** HTML, CSS and JavaScript, with SVG charts, keyboard access, dark mode and a phone layout
- **AI integration:** prompt design and automatic checks on the output
