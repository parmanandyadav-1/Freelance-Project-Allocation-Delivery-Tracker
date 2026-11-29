"""Business operations for learner records."""

from datetime import datetime

from ..database import get_connection
from ..repository import allocation_repository as allocation_repo
from ..repository import learner_repository as learner_repo
from .allocation_service import sync_project_availability


def register_learner(full_name, email, batch, skills, attendance_pct, assessment_score, status, db_path=None):
    conn = get_connection(db_path)
    try:
        learner_repo.create(
            conn,
            full_name.strip(),
            email.strip().lower(),
            batch.strip(),
            skills.strip(),
            float(attendance_pct),
            float(assessment_score),
            status,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )
        conn.commit()
    finally:
        conn.close()


def toggle_learner_status(learner_id, db_path=None):
    conn = get_connection(db_path)
    try:
        learner = learner_repo.get_by_id(conn, learner_id)
        if learner is None:
            return False
        new_status = "Inactive" if learner.status == "Active" else "Active"
        learner_repo.update_status(conn, learner_id, new_status)
        conn.commit()
        return True
    finally:
        conn.close()


def update_learner(learner_id, full_name, email, batch, skills, attendance_pct, assessment_score, status, db_path=None):
    conn = get_connection(db_path)
    try:
        if learner_repo.get_by_id(conn, learner_id) is None:
            return False
        learner_repo.update(
            conn,
            learner_id,
            full_name.strip(),
            email.strip().lower(),
            batch.strip(),
            skills.strip(),
            float(attendance_pct),
            float(assessment_score),
            status,
        )
        conn.commit()
        return True
    finally:
        conn.close()


def delete_learner(learner_id, db_path=None):
    conn = get_connection(db_path)
    try:
        if learner_repo.get_by_id(conn, learner_id) is None:
            return False
        project_ids = allocation_repo.list_project_ids_for_learner(conn, learner_id)
        learner_repo.delete(conn, learner_id)
        for project_id in project_ids:
            sync_project_availability(conn, project_id)
        conn.commit()
        return True
    finally:
        conn.close()
