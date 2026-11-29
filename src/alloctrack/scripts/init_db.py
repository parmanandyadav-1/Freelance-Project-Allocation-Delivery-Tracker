"""Create the application database schema and optionally add sample data."""

from datetime import datetime, date, timedelta

from ..database import DB_PATH, get_connection
from ..repository import allocation_repository as allocation_repo
from ..repository import learner_repository as learner_repo
from ..repository import milestone_repository as milestone_repo
from ..repository import reviews_repository as reviews_repo

def init_db(db_path=None, seed=True):
    conn = get_connection(db_path)
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS learners (
        learner_id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        batch TEXT NOT NULL DEFAULT '6:00 PM - 7:30 PM',
        skills TEXT NOT NULL,
        attendance_pct REAL NOT NULL DEFAULT 0.0,
        assessment_score REAL NOT NULL DEFAULT 0.0,
        status TEXT NOT NULL DEFAULT 'Active',
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS projects (
        project_id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT NOT NULL UNIQUE,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'Python & SQL',
        difficulty TEXT NOT NULL DEFAULT 'Intermediate',
        max_slots INTEGER NOT NULL DEFAULT 3,
        availability TEXT NOT NULL DEFAULT 'Available',
        required_skill TEXT DEFAULT '',
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS eligibility_rules (
        rule_id INTEGER PRIMARY KEY AUTOINCREMENT,
        rule_name TEXT NOT NULL,
        min_attendance REAL NOT NULL DEFAULT 75.0,
        min_score REAL NOT NULL DEFAULT 60.0,
        required_status TEXT NOT NULL DEFAULT 'Active',
        enforce_skill_match INTEGER NOT NULL DEFAULT 0,
        allow_multiple_active INTEGER NOT NULL DEFAULT 0,
        is_active INTEGER NOT NULL DEFAULT 1,
        updated_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS allocations (
        allocation_id INTEGER PRIMARY KEY AUTOINCREMENT,
        learner_id INTEGER NOT NULL,
        project_id INTEGER NOT NULL,
        allocation_date TEXT NOT NULL,
        due_date TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'Active',
        submission_link TEXT DEFAULT '',
        submission_date TEXT DEFAULT '',
        completion_pct REAL NOT NULL DEFAULT 0.0,
        FOREIGN KEY (learner_id) REFERENCES learners(learner_id) ON DELETE CASCADE,
        FOREIGN KEY (project_id) REFERENCES projects(project_id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS milestones (
        milestone_id INTEGER PRIMARY KEY AUTOINCREMENT,
        allocation_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        description TEXT DEFAULT '',
        due_date TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'Pending',
        completed_at TEXT DEFAULT '',
        FOREIGN KEY (allocation_id) REFERENCES allocations(allocation_id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS reviews (
        review_id INTEGER PRIMARY KEY AUTOINCREMENT,
        allocation_id INTEGER NOT NULL,
        reviewer_name TEXT NOT NULL DEFAULT 'Project Mentor',
        feedback TEXT NOT NULL,
        rating INTEGER NOT NULL DEFAULT 4,
        review_status TEXT NOT NULL DEFAULT 'Approved',
        review_date TEXT NOT NULL,
        FOREIGN KEY (allocation_id) REFERENCES allocations(allocation_id) ON DELETE CASCADE
    );
    """)

    cur.execute("SELECT COUNT(*) FROM eligibility_rules")
    if cur.fetchone()[0] == 0:
        cur.execute("""
            INSERT INTO eligibility_rules (rule_name, min_attendance, min_score, required_status, enforce_skill_match, allow_multiple_active, is_active, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?)
        """, ("Standard Intermediate Cohort Rule", 75.0, 60.0, "Active", 0, 0, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))

    if seed:
        if learner_repo.count(conn) == 0:
            seed_synthetic_data(conn)

    conn.commit()
    conn.close()

def seed_synthetic_data(conn):
    today = date.today()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur = conn.cursor()

    learners = [
        ("Aarav Sharma", "aarav.sharma.demo@example.org", "6:00 PM - 7:30 PM", "Python, SQL, Pandas, SQLite", 92.0, 84.5, "Active", now_str),
        ("Priya Nair", "priya.nair.demo@example.org", "6:00 PM - 7:30 PM", "Python, SQL, Flask, HTML", 88.0, 79.0, "Active", now_str),
        ("Rohan Verma", "rohan.verma.demo@example.org", "6:00 PM - 7:30 PM", "Python, SQL, Data Analysis", 81.5, 72.0, "Active", now_str),
        ("Ananya Iyer", "ananya.iyer.demo@example.org", "6:00 PM - 7:30 PM", "Python, SQL, Git, APIs", 95.0, 91.0, "Active", now_str),
        ("Vikram Patel", "vikram.patel.demo@example.org", "6:00 PM - 7:30 PM", "Python, Excel", 64.0, 55.0, "Active", now_str),
        ("Meera Krishnan", "meera.krishnan.demo@example.org", "6:00 PM - 7:30 PM", "SQL, Python", 78.0, 68.0, "Inactive", now_str),
    ]
    learner_repo.create_many(conn, learners)

    projects = [
        ("PRJ-39", "Freelance Project Allocation & Delivery Tracker", "End-to-end Python & SQLite tracker for learner eligibility, project allocation, milestones, submissions, and mentor reviews.", "Python & SQL", "Intermediate", 4, "Available", "Python", now_str),
        ("PRJ-40", "Inventory & Vendor Reorder Analytics Engine", "SQL-backed stock movement tracker with low-stock threshold alerts and automated CSV reporting.", "Data & SQL", "Intermediate", 3, "Available", "SQL", now_str),
        ("PRJ-41", "Support Ticket SLA & Escalation Monitor", "Rule-based SLA breach detector and resolution dashboard built with Python and SQLite.", "Backend Automation", "Intermediate", 2, "Available", "Python", now_str),
        ("PRJ-42", "Course Cohort Attendance & Quiz Insights", "Relational analytics tool tracking cohort attendance streaks and module scores.", "Analytics", "Beginner", 1, "Full", "SQL", now_str),
    ]
    cur.executemany("""
        INSERT INTO projects (code, title, description, category, difficulty, max_slots, availability, required_skill, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, projects)

    allocs = [
        (1, 1, (today - timedelta(days=5)).isoformat(), (today + timedelta(days=2)).isoformat(), "Active", "https://github.com/demo-org/prj39-aarav", (today - timedelta(days=1)).isoformat(), 66.7),
        (2, 2, (today - timedelta(days=6)).isoformat(), (today + timedelta(days=1)).isoformat(), "Active", "", "", 33.3),
        (4, 1, (today - timedelta(days=7)).isoformat(), (today - timedelta(days=1)).isoformat(), "Completed", "https://github.com/demo-org/prj39-ananya", (today - timedelta(days=1)).isoformat(), 100.0),
    ]
    allocation_repo.create_many(conn, allocs)

    milestones = [
        (1, "Database Schema & ER Design", "Create SQLite normalized tables with foreign keys", (today - timedelta(days=3)).isoformat(), "Completed", (today - timedelta(days=3)).isoformat()),
        (1, "Eligibility & Allocation Engine", "Implement rule evaluation and duplicate block", (today - timedelta(days=1)).isoformat(), "Completed", (today - timedelta(days=1)).isoformat()),
        (1, "Web Dashboard & Reports", "Connect UI and CSV export", (today + timedelta(days=2)).isoformat(), "In Progress", ""),
        (2, "SQL Schema & Seed Script", "Initialize inventory and vendor tables", (today - timedelta(days=4)).isoformat(), "Completed", (today - timedelta(days=4)).isoformat()),
        (2, "Reorder Alert Logic", "Calculate reorder points from SQL queries", (today - timedelta(days=2)).isoformat(), "In Progress", ""),
        (2, "Final Report Generation", "Export vendor summary report", (today + timedelta(days=1)).isoformat(), "Pending", ""),
        (3, "Full Application Delivery", "Complete all 13 workflow modules and tests", (today - timedelta(days=2)).isoformat(), "Completed", (today - timedelta(days=2)).isoformat()),
    ]
    milestone_repo.create_many(conn, milestones)

    reviews = [
        (1, "Mentor Desk", "Clean relational schema and solid duplicate allocation guardrails. Complete final report view.", 4, "Changes Requested", (today - timedelta(days=1)).isoformat()),
        (3, "Lead Evaluator", "All functional requirements, edge cases, and SQL constraints verified cleanly.", 5, "Approved", today.isoformat()),
    ]
    reviews_repo.create_many(conn, reviews)

if __name__ == "__main__":
    init_db(seed=True)
    print("Database initialized successfully at", DB_PATH)

