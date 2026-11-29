"""Queries and writes for delivery milestones."""

from ..models.milestone import Milestone

def count(conn, status=None):
    if status is None:
        return conn.execute("SELECT COUNT(*) FROM milestones").fetchone()[0]
    return conn.execute("SELECT COUNT(*) FROM milestones WHERE status = ?", (status,)).fetchone()[0]

def list_all(conn):
    rows = conn.execute("SELECT * FROM milestones ORDER BY milestone_id ASC").fetchall()
    return [Milestone.from_row(row) for row in rows]

def get_by_id(conn, milestone_id):
    row = conn.execute("SELECT * FROM milestones WHERE milestone_id = ?", (milestone_id,)).fetchone()
    return Milestone.from_row(row) if row else None

def list_for_allocation_counts(conn):
    return conn.execute("""
        SELECT m.allocation_id, COUNT(*) AS milestone_count,
               SUM(CASE WHEN m.status = 'Completed' THEN 1 ELSE 0 END) AS completed_milestones
        FROM milestones m GROUP BY m.allocation_id
    """).fetchall()

def list_with_learner_and_project(conn):
    return conn.execute("""
        SELECT m.*, a.status AS allocation_status, l.full_name AS learner_name, p.code AS project_code
        FROM milestones m JOIN allocations a ON m.allocation_id = a.allocation_id
        JOIN learners l ON a.learner_id = l.learner_id JOIN projects p ON a.project_id = p.project_id
        ORDER BY m.milestone_id ASC
    """).fetchall()

def list_statuses(conn, allocation_id):
    return conn.execute("SELECT status FROM milestones WHERE allocation_id = ?", (allocation_id,)).fetchall()

def get_allocation_id(conn, milestone_id):
    return conn.execute("SELECT allocation_id FROM milestones WHERE milestone_id = ?", (milestone_id,)).fetchone()

def delete(conn, milestone_id):
    conn.execute("DELETE FROM milestones WHERE milestone_id = ?", (milestone_id,))

def create(conn, allocation_id, title, description, due_date):
    cur = conn.execute("""
        INSERT INTO milestones (allocation_id, title, description, due_date, status)
        VALUES (?, ?, ?, ?, 'Pending')
    """, (allocation_id, title, description, due_date))
    return cur.lastrowid

def create_many(conn, milestones):
    conn.executemany("""
        INSERT INTO milestones (allocation_id, title, description, due_date, status, completed_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, milestones)

def update_status(conn, milestone_id, status, completed_at):
    conn.execute("UPDATE milestones SET status = ?, completed_at = ? WHERE milestone_id = ?",
                 (status, completed_at, milestone_id))

def update_due_date(conn, milestone_id, due_date):
    conn.execute("UPDATE milestones SET due_date = ? WHERE milestone_id = ?",
                 (due_date, milestone_id))

def update(conn, milestone_id, allocation_id, title, description, due_date, status, completed_at):
    conn.execute("""
        UPDATE milestones SET allocation_id = ?, title = ?, description = ?, due_date = ?, status = ?, completed_at = ?
        WHERE milestone_id = ?
    """, (allocation_id, title, description, due_date, status, completed_at, milestone_id))

def overdue(conn, today):
    return conn.execute("""
        SELECT m.*, a.learner_id, a.project_id, l.full_name AS learner_name, l.email AS learner_email,
               p.code AS project_code, p.title AS project_title
        FROM milestones m JOIN allocations a ON m.allocation_id = a.allocation_id
        JOIN learners l ON a.learner_id = l.learner_id JOIN projects p ON a.project_id = p.project_id
        WHERE a.status = 'Active' AND m.status != 'Completed' AND m.due_date < ?
        ORDER BY m.milestone_id ASC
    """, (today,)).fetchall()
