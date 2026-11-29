"""Milestone status report."""

from ..repository import milestone_repository


def generate_report(conn):
    """Return milestone records with the associated learner and project."""
    return [dict(row) for row in milestone_repository.list_with_learner_and_project(conn)]
