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