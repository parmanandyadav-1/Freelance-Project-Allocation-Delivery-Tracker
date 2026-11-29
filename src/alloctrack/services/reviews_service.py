"""Reviewer feedback business operations."""

from datetime import date

from ..database import get_connection
from ..repository import allocation_repository as allocation_repo
from ..repository import milestone_repository as milestone_repo
from ..repository import reviews_repository as reviews_repo
from .allocation_service import sync_project_availability


def _sync_allocation_after_review_change(conn, allocation_id, previous_status, new_status, review_id):
    allocation = allocation_repo.get_status_and_project(conn, allocation_id)
    if allocation is None:
        return
    if new_status == "Approved":
        allocation_repo.mark_completed(conn, allocation_id)
    elif previous_status == "Approved":
        other_approved = conn.execute(
            "SELECT COUNT(*) FROM reviews WHERE allocation_id = ? AND review_status = 'Approved' AND review_id != ?",
            (allocation_id, review_id),
        ).fetchone()[0]
        if other_approved == 0 and allocation["status"] == "Completed":
            milestone_statuses = milestone_repo.list_statuses(conn, allocation_id)
            if milestone_statuses and all(row["status"] == "Completed" for row in milestone_statuses):
                allocation_repo.mark_completed(conn, allocation_id)
            else:
                completion_pct = 0.0
                if milestone_statuses:
                    completed_count = sum(row["status"] == "Completed" for row in milestone_statuses)
                    completion_pct = round(completed_count / len(milestone_statuses) * 100.0, 1)
                allocation_repo.update_progress(conn, allocation_id, completion_pct, "Active")
    sync_project_availability(conn, allocation["project_id"])


def add_review(allocation_id, reviewer_name, feedback, rating, review_status, db_path=None):
    conn = get_connection(db_path)
    try:
        review_id = reviews_repo.create(
            conn,
            allocation_id,
            reviewer_name.strip(),
            feedback.strip(),
            int(rating),
            review_status,
            date.today().isoformat(),
        )
        if review_status == "Approved":
            allocation_repo.mark_completed(conn, allocation_id)
            project = allocation_repo.get_project_id(conn, allocation_id)
            if project:
                sync_project_availability(conn, project["project_id"])
        conn.commit()
        return review_id
    finally:
        conn.close()


def delete_review(review_id, db_path=None):
    """Delete a review entry without changing allocation completion history."""
    conn = get_connection(db_path)
    try:
        review = reviews_repo.get_by_id(conn, review_id)
        if review is None:
            return False
        reviews_repo.delete(conn, review_id)
        _sync_allocation_after_review_change(
            conn, review.allocation_id, review.review_status, None, review_id
        )
        conn.commit()
        return True
    finally:
        conn.close()


def update_review(review_id, reviewer_name, feedback, rating, review_status, review_date, db_path=None):
    """Edit reviewer feedback and keep allocation completion consistent."""
    if not reviewer_name.strip() or not feedback.strip():
        return False, "Reviewer name and feedback are required."
    try:
        rating = int(rating)
        date.fromisoformat(review_date)
    except (TypeError, ValueError):
        return False, "Enter a rating from 1 to 5 and a valid review date."
    if rating < 1 or rating > 5:
        return False, "Rating must be between 1 and 5."
    if review_status not in {"Approved", "Changes Requested", "In Review"}:
        return False, "Choose a valid review status."

    conn = get_connection(db_path)
    try:
        review = reviews_repo.get_by_id(conn, review_id)
        if review is None:
            return False, "Review not found."
        reviews_repo.update(
            conn, review_id, reviewer_name.strip(), feedback.strip(), rating,
            review_status, review_date,
        )
        _sync_allocation_after_review_change(
            conn, review.allocation_id, review.review_status, review_status, review_id
        )
        conn.commit()
        return True, "Reviewer feedback updated."
    finally:
        conn.close()
