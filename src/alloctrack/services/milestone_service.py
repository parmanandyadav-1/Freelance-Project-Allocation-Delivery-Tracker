"""Milestone updates, progress calculation, and overdue reporting."""

from datetime import date

from ..database import get_connection
from ..repository import allocation_repository as allocation_repo
from ..repository import milestone_repository as milestone_repo
from .allocation_service import sync_project_availability


def _recalculate_progress(conn, allocation_id):
    milestones = milestone_repo.list_statuses(conn, allocation_id)
    if milestones:
        completed_count = sum(row["status"] == "Completed" for row in milestones)
        completion_pct = round(completed_count / len(milestones) * 100.0, 1)
    else:
        completion_pct = 0.0

    allocation = allocation_repo.get_status_and_project(conn, allocation_id)
    if allocation:
        if allocation["status"] == "Dropped":
            status = "Dropped"
        elif milestones and completion_pct == 100.0:
            status = "Completed"
        else:
            status = "Active"
        allocation_repo.update_progress(conn, allocation_id, completion_pct, status)
        sync_project_availability(conn, allocation["project_id"])
    return completion_pct


def recalculate_allocation_progress(allocation_id, db_path=None):
    conn = get_connection(db_path)
    try:
        completion_pct = _recalculate_progress(conn, allocation_id)
        conn.commit()
        return completion_pct
    finally:
        conn.close()


def add_milestone(allocation_id, title, description, due_date, db_path=None):
    conn = get_connection(db_path)
    try:
        allocation = allocation_repo.get_by_id(conn, allocation_id)
        if allocation is None or allocation.status != "Active":
            raise ValueError("Milestones can only be added to an active allocation.")
        milestone_id = milestone_repo.create(conn, allocation_id, title.strip(), description.strip(), due_date)
        _recalculate_progress(conn, allocation_id)
        conn.commit()
        return milestone_id
    finally:
        conn.close()


def update_milestone_status(milestone_id, status, db_path=None):
    conn = get_connection(db_path)
    try:
        milestone = milestone_repo.get_allocation_id(conn, milestone_id)
        if milestone is None:
            return None, None
        allocation = allocation_repo.get_status_and_project(conn, milestone["allocation_id"])
        if allocation is None or allocation["status"] != "Active":
            return None, None
        completed_at = date.today().isoformat() if status == "Completed" else ""
        milestone_repo.update_status(conn, milestone_id, status, completed_at)
        completion_pct = _recalculate_progress(conn, milestone["allocation_id"])
        conn.commit()
        return milestone["allocation_id"], completion_pct
    finally:
        conn.close()


def update_milestone_due_date(milestone_id, due_date, db_path=None):
    conn = get_connection(db_path)
    try:
        milestone = milestone_repo.get_allocation_id(conn, milestone_id)
        if milestone is None:
            return False
        allocation = allocation_repo.get_status_and_project(conn, milestone["allocation_id"])
        if allocation is None or allocation["status"] != "Active":
            return False
        milestone_repo.update_due_date(conn, milestone_id, due_date)
        conn.commit()
        return True
    finally:
        conn.close()


def update_milestone(milestone_id, title, description, due_date, status, db_path=None):
    """Update milestone details on an active allocation and recalculate progress."""
    if not title.strip():
        return False, "Milestone title is required."
    if status not in {"Pending", "In Progress", "Completed"}:
        return False, "Choose a valid milestone status."
    try:
        date.fromisoformat(due_date)
    except (TypeError, ValueError):
        return False, "Choose a valid due date."

    conn = get_connection(db_path)
    try:
        milestone = milestone_repo.get_by_id(conn, milestone_id)
        if milestone is None:
            return False, "Milestone not found."
        allocation = allocation_repo.get_status_and_project(conn, milestone.allocation_id)
        if allocation is None or allocation["status"] != "Active":
            return False, "Only milestones on active allocations can be edited."
        completed_at = date.today().isoformat() if status == "Completed" else ""
        milestone_repo.update(
            conn, milestone_id, milestone.allocation_id, title.strip(), description.strip(),
            due_date, status, completed_at,
        )
        completion_pct = _recalculate_progress(conn, milestone.allocation_id)
        conn.commit()
        return True, f"Milestone updated. Allocation completion is now {completion_pct}%."
    finally:
        conn.close()


def delete_milestone(milestone_id, db_path=None):
    """Delete one milestone and refresh its allocation's progress."""
    conn = get_connection(db_path)
    try:
        milestone = milestone_repo.get_allocation_id(conn, milestone_id)
        if milestone is None:
            return False
        allocation_id = milestone["allocation_id"]
        allocation = allocation_repo.get_status_and_project(conn, allocation_id)
        if allocation is None or allocation["status"] != "Active":
            return False
        milestone_repo.delete(conn, milestone_id)
        _recalculate_progress(conn, allocation_id)
        conn.commit()
        return True
    finally:
        conn.close()


def get_overdue_milestones(db_path=None):
    conn = get_connection(db_path)
    try:
        today = date.today()
        rows = milestone_repo.overdue(conn, today.isoformat())
        overdue = []
        for row in rows:
            result = dict(row)
            result["days_overdue"] = (today - date.fromisoformat(result["due_date"])).days
            overdue.append(result)
        return overdue
    finally:
        conn.close()
