"""Queries and writes for catalogue projects."""


def get_by_id(conn, project_id):
    return conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()


def update_catalog_fields(conn, project_id, category, required_skill, max_slots, availability):
    conn.execute(
        """UPDATE projects
           SET category = ?, required_skill = ?, max_slots = ?, availability = ?
           WHERE project_id = ?""",
        (category, required_skill, max_slots, availability, project_id),
    )


def allocation_count(conn, project_id):
    return conn.execute(
        "SELECT COUNT(*) FROM allocations WHERE project_id = ?", (project_id,)
    ).fetchone()[0]


def list_catalog(conn):
    return conn.execute("""
        SELECT p.*,
               (SELECT COUNT(*) FROM allocations a WHERE a.project_id = p.project_id AND a.status = 'Active') AS active_slots,
               (SELECT COUNT(*) FROM allocations a WHERE a.project_id = p.project_id AND a.status = 'Completed') AS completed_slots,
               (SELECT COUNT(*) FROM allocations a WHERE a.project_id = p.project_id) AS total_allocations
        FROM projects p ORDER BY p.project_id ASC
    """).fetchall()


def delete(conn, project_id):
    conn.execute("DELETE FROM projects WHERE project_id = ?", (project_id,))
