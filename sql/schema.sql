-- =============================================
-- Student Performance Tracker: Database Schema
-- =============================================

CREATE TABLE students (
    student_id  TEXT PRIMARY KEY,
    class       INTEGER NOT NULL,
    board       TEXT NOT NULL,
    school_type TEXT
);

CREATE TABLE topics (
    topic_id     TEXT PRIMARY KEY,
    class        INTEGER NOT NULL,
    board        TEXT NOT NULL,
    chapter_no   INTEGER,
    chapter_name TEXT,
    topic_name   TEXT
);

CREATE TABLE scores (
    score_id        INTEGER PRIMARY KEY,
    date            TEXT NOT NULL,
    student_id      TEXT NOT NULL REFERENCES students(student_id),
    topic_id        TEXT NOT NULL REFERENCES topics(topic_id),
    assessment_type TEXT CHECK (assessment_type IN ('Worksheet', 'Test', 'Oral')),
    marks_obtained  INTEGER CHECK (marks_obtained >= 0),
    max_marks       INTEGER CHECK (max_marks > 0),
    CHECK (marks_obtained <= max_marks)
);

-- Data loading pattern: each CSV is imported into a staging table
-- (students_csv, topics_csv, scores_csv), then the needed columns are
-- copied across with INSERT INTO ... SELECT, e.g.:
-- INSERT INTO students (student_id, class, board, school_type)
-- SELECT student_id, class, board, school_type FROM students_csv;
