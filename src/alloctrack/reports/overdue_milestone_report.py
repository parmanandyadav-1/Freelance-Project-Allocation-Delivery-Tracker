"""Report for milestones that are past due and incomplete."""

from ..services.milestone_service import get_overdue_milestones


def generate_report(db_path=None):
    """Return overdue milestones with learner, project, and delay details."""
    return get_overdue_milestones(db_path=db_path)
