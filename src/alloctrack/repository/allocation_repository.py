"""Queries and writes for project allocations."""

from ..models.allocation import Allocation

def count(conn, status=None):
    if status is None:
        return conn.execute("SELECT COUNT(*) FROM allocations").fetchone()[0]
    return conn.execute("SELECT COUNT(*) FROM allocations WHERE status = ?", (status,)).fetchone()[0]

def list_all(conn):
    rows = conn.execute("SELECT * FROM allocations ORDER BY allocation_id ASC").fetchall()
    return [Allocation.from_row(row) for row in rows]

def get_by_id(conn, allocation_id):
    row = conn.execute("SELECT * FROM allocations WHERE allocation_id = ?", (allocation_id,)).fetchone()
    return Allocation.from_row(row) if row else None

def has_delivery_history(conn, allocation_id):
    row = conn.execute("""
        SELECT
            (SELECT COUNT(*) FROM milestones WHERE allocation_id = ?) AS milestone_count,
            (SELECT COUNT(*) FROM reviews WHERE allocation_id = ?) AS review_count,
            (SELECT submission_link FROM allocations WHERE allocation_id = ?) AS submission_link,
            (SELECT submission_date FROM allocations WHERE allocation_id = ?) AS submission_date
    """, (allocation_id, allocation_id, allocation_id, allocation_id)).fetchone()
    return bool(row and (row["milestone_count"] or row["review_count"] or row["submission_link"] or row["submission_date"]))

def active_for_learner(conn, learner_id):
    return conn.execute("""
        SELECT a.allocation_id, p.code, p.title, a.project_id
        FROM allocations a JOIN projects p ON a.project_id = p.project_id
        WHERE a.learner_id = ? AND a.status = 'Active'
    """, (learner_id,)).fetchall()

def active_count_for_project(conn, project_id, exclude_allocation_id=None):
    if exclude_allocation_id is not None:
        return conn.execute("""SELECT COUNT(*) FROM allocations
                              WHERE project_id = ? AND status = 'Active' AND allocation_id != ?""",
                            (project_id, exclude_allocation_id)).fetchone()[0]
    return conn.execute("SELECT COUNT(*) FROM allocations WHERE project_id = ? AND status = 'Active'",
                        (project_id,)).fetchone()[0]

def list_project_ids_for_learner(conn, learner_id):
    rows = conn.execute("SELECT DISTINCT project_id FROM allocations WHERE learner_id = ?", (learner_id,)).fetchall()
    return [row["project_id"] for row in rows]

def delete(conn, allocation_id):
    conn.execute("DELETE FROM allocations WHERE allocation_id = ?", (allocation_id,))

def update_status(conn, allocation_id, status):
    conn.execute("UPDATE allocations SET status = ? WHERE allocation_id = ?", (status, allocation_id))

def cancel(conn, allocation_id):
    conn.execute("UPDATE allocations SET status = 'Dropped' WHERE allocation_id = ?", (allocation_id,))

def update_due_date(conn, allocation_id, due_date):
    conn.execute("UPDATE allocations SET due_date = ? WHERE allocation_id = ?", (due_date, allocation_id))

def update(conn, allocation_id, learner_id, project_id, allocation_date, due_date, status,
           submission_link, submission_date, completion_pct):
    conn.execute("""
        UPDATE allocations SET learner_id = ?, project_id = ?, allocation_date = ?, due_date = ?,
                               status = ?, submission_link = ?, submission_date = ?, completion_pct = ?
        WHERE allocation_id = ?
    """, (learner_id, project_id, allocation_date, due_date, status,
          submission_link, submission_date, completion_pct, allocation_id))

def list_project_summary(conn):
    return conn.execute("""
        SELECT p.project_id, p.code, p.title, p.availability, p.max_slots,
               COUNT(a.allocation_id) AS total_allocated,
               SUM(CASE WHEN a.status = 'Active' THEN 1 ELSE 0 END) AS active_count,
               SUM(CASE WHEN a.status = 'Completed' THEN 1 ELSE 0 END) AS completed_count,
               COALESCE(ROUND(AVG(a.completion_pct), 1), 0) AS avg_progress
        FROM projects p LEFT JOIN allocations a ON p.project_id = a.project_id
        GROUP BY p.project_id ORDER BY p.project_id ASC
    """).fetchall()

def list_project_catalog(conn):
    return conn.execute("""
        SELECT p.*,
               (SELECT COUNT(*) FROM allocations a WHERE a.project_id = p.project_id AND a.status = 'Active') AS active_slots,
               (SELECT COUNT(*) FROM allocations a WHERE a.project_id = p.project_id AND a.status = 'Completed') AS completed_slots,
               (SELECT COUNT(*) FROM allocations a WHERE a.project_id = p.project_id) AS total_allocations
        FROM projects p ORDER BY p.project_id ASC
    """).fetchall()

def list_project_export(conn):
    return conn.execute("""
        SELECT p.code, p.title, p.availability, p.max_slots, COUNT(a.allocation_id),
               SUM(CASE WHEN a.status = 'Active' THEN 1 ELSE 0 END),
               SUM(CASE WHEN a.status = 'Completed' THEN 1 ELSE 0 END),
               COALESCE(ROUND(AVG(a.completion_pct), 1), 0)
        FROM projects p LEFT JOIN allocations a ON p.project_id = a.project_id
        GROUP BY p.project_id ORDER BY p.project_id ASC
    """).fetchall()

def list_dashboard(conn):
    return conn.execute("""
        SELECT a.*, l.full_name AS learner_name, p.code AS project_code, p.title AS project_title
        FROM allocations a JOIN learners l ON a.learner_id = l.learner_id
        JOIN projects p ON a.project_id = p.project_id
        ORDER BY a.allocation_id ASC LIMIT 8
    """).fetchall()

def list_for_management(conn):
    return conn.execute("""
        SELECT a.*, l.full_name AS learner_name, l.email AS learner_email,
               p.code AS project_code, p.title AS project_title,
               (SELECT COUNT(*) FROM milestones m WHERE m.allocation_id = a.allocation_id) AS milestone_count,
               (SELECT COUNT(*) FROM milestones m WHERE m.allocation_id = a.allocation_id AND m.status = 'Completed') AS completed_milestones
        FROM allocations a JOIN learners l ON a.learner_id = l.learner_id
        JOIN projects p ON a.project_id = p.project_id ORDER BY a.allocation_id ASC
    """).fetchall()

def list_with_project(conn):
    return conn.execute("""
        SELECT a.*, l.full_name AS learner_name, p.code AS project_code, p.title AS project_title
        FROM allocations a JOIN learners l ON a.learner_id = l.learner_id
        JOIN projects p ON a.project_id = p.project_id ORDER BY a.allocation_id ASC
    """).fetchall()

def list_report(conn):
    return conn.execute("""
        SELECT a.allocation_id, l.full_name AS learner_name, p.code AS project_code, p.title AS project_title,
               a.allocation_date, a.due_date, a.status, a.completion_pct, a.submission_link
        FROM allocations a JOIN learners l ON a.learner_id = l.learner_id
        JOIN projects p ON a.project_id = p.project_id ORDER BY a.allocation_id ASC
    """).fetchall()

def list_export(conn):
    return conn.execute("""
        SELECT a.allocation_id, l.full_name, l.email, p.code, p.title, a.allocation_date, a.due_date,
               a.status, a.completion_pct, a.submission_link, a.submission_date
        FROM allocations a JOIN learners l ON a.learner_id = l.learner_id
        JOIN projects p ON a.project_id = p.project_id ORDER BY a.allocation_id ASC
    """).fetchall()

def get_status_and_project(conn, allocation_id):
    return conn.execute("SELECT status, project_id FROM allocations WHERE allocation_id = ?", (allocation_id,)).fetchone()

def get_project_id(conn, allocation_id):
    return conn.execute("SELECT project_id FROM allocations WHERE allocation_id = ?", (allocation_id,)).fetchone()

def create(conn, learner_id, project_id, allocation_date, due_date):
    cur = conn.execute("""
        INSERT INTO allocations (learner_id, project_id, allocation_date, due_date, status, completion_pct)
        VALUES (?, ?, ?, ?, 'Active', 0.0)
    """, (learner_id, project_id, allocation_date, due_date))
    return cur.lastrowid

def create_many(conn, allocations):
    conn.executemany("""
        INSERT INTO allocations (learner_id, project_id, allocation_date, due_date, status, submission_link, submission_date, completion_pct)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, allocations)

def update_progress(conn, allocation_id, completion_pct, status):
    conn.execute("UPDATE allocations SET completion_pct = ?, status = ? WHERE allocation_id = ?",
                 (completion_pct, status, allocation_id))

def update_submission(conn, allocation_id, submission_link, submission_date):
    conn.execute("UPDATE allocations SET submission_link = ?, submission_date = ? WHERE allocation_id = ?",
                 (submission_link, submission_date, allocation_id))

def mark_completed(conn, allocation_id):
    conn.execute("UPDATE allocations SET status = 'Completed', completion_pct = 100.0 WHERE allocation_id = ?",
                 (allocation_id,))
