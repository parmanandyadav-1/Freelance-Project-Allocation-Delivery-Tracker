"""Eligibility and project allocation business rules."""

from datetime import date, datetime

from ..database import get_connection
from ..repository import allocation_repository as allocation_repo
from ..repository import learner_repository as learner_repo


def get_active_rule(conn):
    row = conn.execute(
        "SELECT * FROM eligibility_rules WHERE is_active = 1 ORDER BY rule_id DESC LIMIT 1"
    ).fetchone()
    if row:
        return dict(row)
    return {
        "rule_id": 0,
        "rule_name": "Default Rule",
        "min_attendance": 75.0,
        "min_score": 60.0,
        "required_status": "Active",
        "enforce_skill_match": 0,
        "allow_multiple_active": 0,
    }


def evaluate_eligibility(learner_id, project_id=None, db_path=None, exclude_allocation_id=None):
    conn = get_connection(db_path)
    try:
        learner = learner_repo.get_by_id(conn, learner_id)
        if learner is None:
            return {"eligible": False, "reasons": ["Learner record not found."]}

        rule = get_active_rule(conn)
        reasons = []
        if rule["required_status"] and learner.status.lower() != rule["required_status"].lower():
            reasons.append(f"Learner status is '{learner.status}' (requires '{rule['required_status']}').")
        if learner.attendance_pct < float(rule["min_attendance"]):
            reasons.append(f"Attendance {learner.attendance_pct}% is below minimum {rule['min_attendance']}%.")
        if learner.assessment_score < float(rule["min_score"]):
            reasons.append(f"Assessment score {learner.assessment_score} is below minimum {rule['min_score']}.")

        active_allocs = [
            row for row in allocation_repo.active_for_learner(conn, learner_id)
            if row["allocation_id"] != exclude_allocation_id
        ]
        if not int(rule["allow_multiple_active"]) and active_allocs:
            existing = ", ".join(f"{row['code']} ({row['title']})" for row in active_allocs)
            reasons.append(f"Duplicate active allocation blocked: learner already has active project [{existing}].")

        if project_id:
            project = conn.execute("SELECT * FROM projects WHERE project_id = ?", (project_id,)).fetchone()
            if project is None:
                reasons.append("Selected project not found.")
            else:
                current_allocation = (
                    allocation_repo.get_by_id(conn, exclude_allocation_id)
                    if exclude_allocation_id is not None else None
                )
                replacing_in_same_project = (
                    current_allocation is not None
                    and current_allocation.status == "Active"
                    and current_allocation.project_id == int(project_id)
                )
                if project["availability"] != "Available" and not (
                    project["availability"] == "Full" and replacing_in_same_project
                ):
                    reasons.append(f"Project {project['code']} is currently '{project['availability']}'.")
                for allocation in active_allocs:
                    if int(allocation["project_id"]) == int(project_id):
                        reasons.append(f"Learner is already actively allocated to {project['code']}.")
                active_count = allocation_repo.active_count_for_project(conn, project_id, exclude_allocation_id)
                if active_count >= int(project["max_slots"]):
                    reasons.append(f"Project {project['code']} has reached max capacity ({project['max_slots']} active slots).")
                required_skill = project["required_skill"]
                if int(rule["enforce_skill_match"]) and required_skill:
                    required = required_skill.strip().lower()
                    skills = [skill.strip().lower() for skill in learner.skills.split(",")]
                    if required and not any(required in skill for skill in skills):
                        reasons.append(f"Skill mismatch: project requires '{required_skill}'.")

        return {
            "eligible": not reasons,
            "reasons": reasons or ["Meets all configured cohort eligibility & capacity rules."],
            "rule_applied": rule["rule_name"],
        }
    finally:
        conn.close()


def allocate_project(learner_id, project_id, due_date, db_path=None):
    eligibility = evaluate_eligibility(learner_id, project_id, db_path)
    if not eligibility["eligible"]:
        return False, " | ".join(eligibility["reasons"]), None

    conn = get_connection(db_path)
    try:
        allocation_id = allocation_repo.create(conn, learner_id, project_id, date.today().isoformat(), due_date)
        sync_project_availability(conn, project_id)
        conn.commit()
        return True, f"Project allocated successfully (Allocation {allocation_id}).", allocation_id
    finally:
        conn.close()


def sync_project_availability(conn, project_id):
    project = conn.execute(
        "SELECT max_slots, availability FROM projects WHERE project_id = ?", (project_id,)
    ).fetchone()
    if project is None or project["availability"] == "Archived":
        return
    active_count = allocation_repo.active_count_for_project(conn, project_id)
    availability = "Full" if active_count >= int(project["max_slots"]) else "Available"
    conn.execute("UPDATE projects SET availability = ? WHERE project_id = ?", (availability, project_id))


def update_eligibility_rule(rule_name, min_attendance, min_score, required_status,
                            enforce_skill_match, allow_multiple_active, db_path=None):
    conn = get_connection(db_path)
    try:
        conn.execute("UPDATE eligibility_rules SET is_active = 0")
        conn.execute("""
            INSERT INTO eligibility_rules
                (rule_name, min_attendance, min_score, required_status, enforce_skill_match,
                 allow_multiple_active, is_active, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?)
        """, (rule_name.strip(), float(min_attendance), float(min_score), required_status,
              int(enforce_skill_match), int(allow_multiple_active),
              datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()
    finally:
        conn.close()


def save_submission(allocation_id, submission_link, submission_date, db_path=None):
    conn = get_connection(db_path)
    try:
        allocation_repo.update_submission(conn, allocation_id, submission_link.strip(), submission_date)
        conn.commit()
    finally:
        conn.close()


def update_allocation_due_date(allocation_id, due_date, db_path=None):
    conn = get_connection(db_path)
    try:
        if allocation_repo.get_by_id(conn, allocation_id) is None:
            return False
        allocation_repo.update_due_date(conn, allocation_id, due_date)
        conn.commit()
        return True
    finally:
        conn.close()


def delete_allocation(allocation_id, db_path=None):
    """Delete an allocation and its linked delivery records."""
    conn = get_connection(db_path)
    try:
        allocation = allocation_repo.get_by_id(conn, allocation_id)
        if allocation is None:
            return False, "Allocation not found."
        allocation_repo.delete(conn, allocation_id)
        sync_project_availability(conn, allocation.project_id)
        conn.commit()
        return True, "Allocation and its linked milestones and reviews were deleted."
    finally:
        conn.close()


def cancel_allocation(allocation_id, db_path=None):
    """End an active allocation and preserve its delivery history."""
    conn = get_connection(db_path)
    try:
        allocation = allocation_repo.get_by_id(conn, allocation_id)
        if allocation is None:
            return False, "Allocation not found."
        if allocation.status != "Active":
            return False, "Only active allocations can be cancelled."
        allocation_repo.cancel(conn, allocation_id)
        sync_project_availability(conn, allocation.project_id)
        conn.commit()
        return True, "Allocation cancelled. Its slot is free, and delivery history is kept."
    finally:
        conn.close()


def update_allocation_details(allocation_id, learner_id, project_id, allocation_date,
                              due_date, status, submission_link, submission_date, db_path=None):
    """Update allocation details; only learner reassignment is restricted after delivery starts."""
    submission_link = submission_link.strip()
    if submission_link and not submission_date:
        return False, "Enter a submission date when a submission URL is saved."
    if not submission_link:
        submission_date = ""
    if status not in {"Active", "Completed", "Dropped"}:
        return False, "Choose a valid allocation status."
    try:
        learner_id = int(learner_id)
        project_id = int(project_id)
        date.fromisoformat(allocation_date)
        date.fromisoformat(due_date)
        if submission_date:
            date.fromisoformat(submission_date)
    except (TypeError, ValueError):
        return False, "Choose valid learners, projects, and dates."

    conn = get_connection(db_path)
    try:
        allocation = allocation_repo.get_by_id(conn, allocation_id)
        if allocation is None:
            return False, "Allocation not found."

        has_history = allocation_repo.has_delivery_history(conn, allocation_id)
        learner_changed = learner_id != allocation.learner_id
        project_changed = project_id != allocation.project_id
        status_changed_to_active = status == "Active" and allocation.status != "Active"
        if learner_changed and has_history:
            return False, "Learner cannot be changed after delivery history exists."
        if status == "Completed" and allocation.completion_pct < 100:
            return False, "Complete the remaining milestones or record an approved review before marking this allocation Completed."
        if learner_changed or project_changed or status_changed_to_active:
            eligibility = evaluate_eligibility(learner_id, project_id, db_path, allocation_id)
            if not eligibility["eligible"]:
                return False, "Update blocked: " + " ".join(eligibility["reasons"])

        old_project_id = allocation.project_id
        allocation_repo.update(
            conn, allocation_id, learner_id, project_id, allocation_date, due_date,
            status, submission_link.strip(), submission_date,
            allocation.completion_pct,
        )
        sync_project_availability(conn, old_project_id)
        if project_id != old_project_id:
            sync_project_availability(conn, project_id)
        conn.commit()
        return True, "Allocation details updated."
    finally:
        conn.close()
