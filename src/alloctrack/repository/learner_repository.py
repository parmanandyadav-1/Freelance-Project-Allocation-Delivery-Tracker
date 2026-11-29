"""Queries and writes for learner records."""

from ..models.learner import Learner

def list_all(conn):
    rows = conn.execute("SELECT * FROM learners ORDER BY learner_id ASC").fetchall()
    return [Learner.from_row(row) for row in rows]

def get_by_id(conn, learner_id):
    row = conn.execute("SELECT * FROM learners WHERE learner_id = ?", (learner_id,)).fetchone()
    return Learner.from_row(row) if row else None

def update(conn, learner_id, full_name, email, batch, skills, attendance_pct, assessment_score, status):
    conn.execute("""
        UPDATE learners SET full_name = ?, email = ?, batch = ?, skills = ?, attendance_pct = ?,
                            assessment_score = ?, status = ? WHERE learner_id = ?
    """, (full_name, email, batch, skills, attendance_pct, assessment_score, status, learner_id))

def delete(conn, learner_id):
    conn.execute("DELETE FROM learners WHERE learner_id = ?", (learner_id,))

def count(conn, status=None):
    if status is None:
        return conn.execute("SELECT COUNT(*) FROM learners").fetchone()[0]
    return conn.execute("SELECT COUNT(*) FROM learners WHERE status = ?", (status,)).fetchone()[0]

def create(conn, full_name, email, batch, skills, attendance_pct, assessment_score, status, created_at):
    cur = conn.execute("""
        INSERT INTO learners (full_name, email, batch, skills, attendance_pct, assessment_score, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (full_name, email, batch, skills, attendance_pct, assessment_score, status, created_at))
    return cur.lastrowid

def create_many(conn, learners):
    conn.executemany("""
        INSERT INTO learners (full_name, email, batch, skills, attendance_pct, assessment_score, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, learners)

def update_status(conn, learner_id, status):
    conn.execute("UPDATE learners SET status = ? WHERE learner_id = ?", (status, learner_id))

def progress_report(conn):
    return conn.execute("""
        SELECT l.learner_id, l.full_name, l.email, l.batch, l.attendance_pct, l.assessment_score, l.status,
               COUNT(a.allocation_id) AS assigned_projects,
               SUM(CASE WHEN a.status = 'Completed' THEN 1 ELSE 0 END) AS completed_projects,
               COALESCE(ROUND(AVG(a.completion_pct), 1), 0) AS avg_completion
        FROM learners l LEFT JOIN allocations a ON l.learner_id = a.learner_id
        GROUP BY l.learner_id ORDER BY l.learner_id ASC
    """).fetchall()

def dashboard_tracker(conn):
    return conn.execute("""
        SELECT l.learner_id, l.full_name, l.email, l.attendance_pct, l.assessment_score,
               COUNT(a.allocation_id) AS total_projects,
               SUM(CASE WHEN a.status = 'Completed' THEN 1 ELSE 0 END) AS completed_count,
               COALESCE(ROUND(AVG(a.completion_pct), 1), 0) AS avg_completion
        FROM learners l LEFT JOIN allocations a ON l.learner_id = a.learner_id
        GROUP BY l.learner_id ORDER BY l.learner_id ASC
    """).fetchall()
