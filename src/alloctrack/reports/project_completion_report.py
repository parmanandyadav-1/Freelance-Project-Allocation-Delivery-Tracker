"""Project allocation and completion summary report."""

from ..repository import allocation_repository


def generate_report(conn):
    """Return allocation counts and average progress for each project."""
    return [dict(row) for row in allocation_repository.list_project_summary(conn)]


def generate_csv_rows(conn):
    """Return project completion rows in CSV column order."""
    return [list(row) for row in allocation_repository.list_project_export(conn)]
