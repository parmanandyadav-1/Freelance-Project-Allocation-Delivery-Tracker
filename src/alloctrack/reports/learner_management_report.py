"""Learner progress and management report."""

from ..repository import learner_repository


def generate_report(conn):
    """Return learner progress records for report views and exports."""
    return [dict(row) for row in learner_repository.progress_report(conn)]
