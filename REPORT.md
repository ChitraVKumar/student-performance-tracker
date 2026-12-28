# TutorLens: from test scores to parent reports

A case study on helping a tutor see who needs support and explain it clearly to parents.

## Summary

A tutor with 12 students collects hundreds of marks but has little time to study them. I
built a tool that turns those marks into a dashboard for the tutor and a short report for each
student's parents.

- **Two students need attention.** S07 and S08 show a clear fall in scores between October and December 2026.
- **A falling score is not always a student falling behind.** S08 dropped 14 points, but classmates also scored lower on the same topics.
- **Some weak topics need a second look.** 7 of the 17 were assessed only once.
- **All 12 reports come from one command,** and tests confirm that the figures match the database.

The data is simulated: 326 assessments across 60 topics, for students in Classes 6 to 9 following
the CBSE, Telangana SSC and Cambridge boards. The findings show what the tool can do. They are not
evidence about real students.

## 1. Who needs attention?

![Dashboard overview](images/dashboard.png)

A student is flagged when their average is below 50% or their scores show a clear fall. Two are flagged:

| Student | Average | October | December | Trend |
|---|---|---|---|---|
| S07 | 53.9% | 64.9% | 57.5% | Falling |
| S08 | 45.4% | 52.5% | 38.4% | Falling |

**What counts as clear.** Scores move up and down by chance, so comparing two months can mislead.
For each student I shuffled the scores across the dates 10,000 times. A trend is called clear only if
fewer than 5% of the shuffles were as steep. S04 gained 6.4 points and S09 lost 6.4, but neither
passes this test. S05 does, rising from 70.3% to 83.8%.

## 2. Did S08 fall behind, or did the topics get harder?

Students move through the chapters in order, so a December score covers different topics from an
October score. To allow for that, I compared each student with classmates **on the same topics**.

![S08 and classmates by month](images/s08-monthly.png)

| Month | S08 | Classmates, same topics | Gap in points |
|---|---|---|---|
| October | 52.5% | 63.0% | −10.5 |
| November | 42.2% | 52.3% | −10.1 |
| December | 38.4% | 53.0% | −14.7 |

*Gaps are calculated before rounding.*

Classmates dropped too. S08 was already about 10 points behind in October, and the gap shows no
clear widening since. That changes the advice: S08 seems to need steady support across the course,
and not only a fix for whatever went wrong in December.

The comparison also shows something the averages hide. S11 has a middling 55.8% and a flat trend, but
sits 13.8 points below classmates, the widest gap of anyone.

## 3. What should each student practise?

Topics below 50% are weak and topics from 70% are strong, as in the original Excel workbook. S08's
three lowest topics are word problems (32%), area of polygons (35%) and surface area (35%), but each
was assessed only once. The firmer evidence is for topics assessed four or five times: volume (39%),
long division method (42%) and prime factorisation (46%).

The reports still list the lowest topics first, because those are worth practising. They also give the
number of assessments and say when a topic should be checked again.

## 4. Writing to parents

Each report gives the average, the trend, what is going well and what to practise next.
[S08's report](reports/students/S08.md) is an example. Comparisons with classmates stay in the tutor's
dashboard, so a report never mentions another student.

The reports in this repository are written from a template, which is free and gives the same result every
time. Gemini can write them in a more natural style. Because AI can invent figures, the script compares
every percentage in the AI's text with the data it was given and rejects the report if one does not match.
That check covers percentages only, so a tutor should still read each AI report before sending it.

## 5. Limits and next steps

- **Simulated data.** Real scores would be messier, and the thresholds would need checking with tutors.
- **Small groups.** Each comparison uses only one or two classmates, so one strong student changes the gap. S12's high scores explain part of S11's. S06 is the only Cambridge student and has no comparison.
- **Many tests at once.** Testing 12 students at the 5% level can flag a trend by chance, so a flag is a reason to look closer.
- **AI reports not yet tested live.** The checks are tested with sample replies, not with the Gemini service.
- **Next:** let the tutor enter scores in the dashboard instead of the workbook.

## 6. How I built it

| Step | Tools |
|---|---|
| Enter and check scores | Excel, with dropdowns and formulas |
| Store scores and block invalid marks | SQLite, foreign keys and check constraints |
| Query trends, rankings and gaps | SQL window functions and common table expressions |
| Analyse each student and test trends | pandas, NumPy |
| Build the dashboard | HTML, CSS and JavaScript, with charts drawn in SVG and no libraries |
| Write the reports | Python template, or the Gemini API |
| Check the results | pytest |

The SQL queries and the Python analysis calculate the main figures separately, and a test confirms that they agree.
