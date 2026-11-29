"""Business rules for maintaining catalogue projects."""

from ..database import get_connection
from ..repository import allocation_repository as allocation_repo
from ..repository import project_repository as project_repo


def update_project_catalog(project_id, category, required_skill, max_slots, availability, db_path=None):
    """Update editable catalogue fields; return (updated, message)."""
    try:
        max_slots = int(max_slots)
    except (TypeError, ValueError):
        return False, "Maximum slots must be a whole number."
    if max_slots < 1:
        return False, "Maximum slots must be at least 1."
    if availability not in {"Available", "Full", "Archived"}:
        return False, "Choose a valid project status."

    conn = get_connection(db_path)
    try:
        project = project_repo.get_by_id(conn, project_id)
        if project is None:
            return False, "Project not found."
        active_slots = allocation_repo.active_count_for_project(conn, project_id)
        if max_slots < active_slots:
            return False, f"Maximum slots cannot be less than the {active_slots} active allocation(s)."
        if availability == "Available" and active_slots >= max_slots:
            return False, "A project at its active slot limit cannot be marked Available."

        project_repo.update_catalog_fields(
            conn, project_id, category.strip(), required_skill.strip(), max_slots, availability
        )
        conn.commit()
        return True, "Project catalogue details updated."
    finally:
        conn.close()


def delete_project(project_id, db_path=None):
    """Delete a catalogue project only when it has no allocation history."""
    conn = get_connection(db_path)
    try:
        if project_repo.get_by_id(conn, project_id) is None:
            return False, "Project not found."
        if project_repo.allocation_count(conn, project_id):
            return False, "This project has allocation history. Archive it instead of deleting it."
        project_repo.delete(conn, project_id)
        conn.commit()
        return True, "Project deleted from the catalogue."
    finally:
        conn.close()
