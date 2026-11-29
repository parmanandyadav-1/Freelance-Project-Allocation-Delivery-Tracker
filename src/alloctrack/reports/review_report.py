"""Reviewer feedback report."""

from ..repository import reviews_repository


def generate_report(conn):
    """Return review records with the associated learner and project."""
    return [dict(row) for row in reviews_repository.list_with_learner_and_project(conn)]
