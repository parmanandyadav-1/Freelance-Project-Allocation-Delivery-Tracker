"""Allocation and submission register report."""

from ..repository import allocation_repository


def generate_report(conn):
    """Return allocation records with learner and project details."""
    return [dict(row) for row in allocation_repository.list_report(conn)]


def generate_csv_rows(conn):
    """Return allocation register rows in CSV column order."""
    return [list(row) for row in allocation_repository.list_export(conn)]
