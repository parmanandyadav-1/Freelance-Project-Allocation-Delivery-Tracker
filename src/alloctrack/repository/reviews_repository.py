"""Queries and writes for reviewer feedback."""

from ..models.reviews import Review

def list_all(conn):
    rows = conn.execute("SELECT * FROM reviews ORDER BY review_id ASC").fetchall()
    return [Review.from_row(row) for row in rows]

def list_with_learner_and_project(conn):
    return conn.execute("""
        SELECT rev.*, a.status AS allocation_status, l.full_name AS learner_name, p.code AS project_code
        FROM reviews rev JOIN allocations a ON rev.allocation_id = a.allocation_id
        JOIN learners l ON a.learner_id = l.learner_id JOIN projects p ON a.project_id = p.project_id
        ORDER BY rev.review_id ASC
    """).fetchall()

def create(conn, allocation_id, reviewer_name, feedback, rating, review_status, review_date):
    cur = conn.execute("""
        INSERT INTO reviews (allocation_id, reviewer_name, feedback, rating, review_status, review_date)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (allocation_id, reviewer_name, feedback, rating, review_status, review_date))
    return cur.lastrowid

def create_many(conn, reviews):
    conn.executemany("""
        INSERT INTO reviews (allocation_id, reviewer_name, feedback, rating, review_status, review_date)
        VALUES (?, ?, ?, ?, ?, ?)
    """, reviews)

def get_by_id(conn, review_id):
    row = conn.execute("SELECT * FROM reviews WHERE review_id = ?", (review_id,)).fetchone()
    return Review.from_row(row) if row else None

def update(conn, review_id, reviewer_name, feedback, rating, review_status, review_date):
    conn.execute("""
        UPDATE reviews SET reviewer_name = ?, feedback = ?, rating = ?, review_status = ?, review_date = ?
        WHERE review_id = ?
    """, (reviewer_name, feedback, rating, review_status, review_date, review_id))

def delete(conn, review_id):
    conn.execute("DELETE FROM reviews WHERE review_id = ?", (review_id,))
