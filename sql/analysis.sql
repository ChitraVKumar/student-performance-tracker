-- =============================================
-- Student Performance Tracker: Analysis Queries
-- =============================================

-- Q1: Average score per student (highest first)
SELECT student_id,
       COUNT(*) AS assessments,
       ROUND(AVG(marks_obtained * 100.0 / max_marks), 1) AS avg_score_pct
FROM scores
GROUP BY student_id
ORDER BY avg_score_pct DESC;

-- Q2: S08's monthly trend (is the student improving or declining?)
SELECT strftime('%Y-%m', date) AS month,
       COUNT(*) AS assessments,
       ROUND(AVG(marks_obtained * 100.0 / max_marks), 1) AS avg_score_pct
FROM scores
WHERE student_id = 'S08'
GROUP BY month
ORDER BY month;

-- Q3: S08's 3 weakest topics
SELECT t.chapter_name,
       t.topic_name,
       ROUND(AVG(s.marks_obtained * 100.0 / s.max_marks), 1) AS avg_score_pct
FROM scores s
JOIN topics t ON s.topic_id = t.topic_id
WHERE s.student_id = 'S08'
GROUP BY t.topic_id
ORDER BY avg_score_pct
LIMIT 3;

-- Q4: Every student's monthly average and the change from the month before
WITH monthly AS (
    SELECT student_id,
           strftime('%Y-%m', date) AS month,
           COUNT(*) AS assessments,
           AVG(marks_obtained * 100.0 / max_marks) AS avg_pct
    FROM scores
    GROUP BY student_id, month
)
SELECT student_id,
       month,
       assessments,
       ROUND(avg_pct, 1) AS avg_score_pct,
       ROUND(avg_pct - LAG(avg_pct) OVER (PARTITION BY student_id ORDER BY month), 1) AS change_pct
FROM monthly
ORDER BY student_id, month;

-- Q5: Every student's 3 weakest topics, with how often each was assessed
WITH ranked AS (
    SELECT s.student_id,
           t.topic_name,
           COUNT(*) AS assessments,
           AVG(s.marks_obtained * 100.0 / s.max_marks) AS avg_pct,
           ROW_NUMBER() OVER (
               PARTITION BY s.student_id
               ORDER BY AVG(s.marks_obtained * 100.0 / s.max_marks), t.topic_id
           ) AS weakness_rank
    FROM scores s
    JOIN topics t ON s.topic_id = t.topic_id
    GROUP BY s.student_id, t.topic_id
)
SELECT student_id, weakness_rank, topic_name, assessments, ROUND(avg_pct, 1) AS avg_score_pct
FROM ranked
WHERE weakness_rank <= 3
ORDER BY student_id, weakness_rank;

-- Q6: How far each student is from classmates on the same topics.
-- This separates "the topics got harder" from "the student fell behind".
WITH topic_avg AS (
    SELECT student_id, topic_id, AVG(marks_obtained * 100.0 / max_marks) AS avg_pct
    FROM scores
    GROUP BY student_id, topic_id
),
classmates AS (
    SELECT a.student_id, a.topic_id, AVG(b.avg_pct) AS avg_pct
    FROM topic_avg a
    JOIN topic_avg b ON b.topic_id = a.topic_id AND b.student_id <> a.student_id
    GROUP BY a.student_id, a.topic_id
)
SELECT s.student_id,
       COUNT(*) AS assessments_compared,
       ROUND(AVG(s.marks_obtained * 100.0 / s.max_marks - c.avg_pct), 1) AS gap_pct
FROM scores s
JOIN classmates c ON c.student_id = s.student_id AND c.topic_id = s.topic_id
GROUP BY s.student_id
ORDER BY gap_pct;
