"""Feature-specific report generators."""

from .allocation_register_report import generate_report as generate_allocation_register_report
from .learner_management_report import generate_report as generate_learner_management_report
from .milestone_report import generate_report as generate_milestone_report
from .overdue_milestone_report import generate_report as generate_overdue_milestone_report
from .project_completion_report import generate_report as generate_project_completion_report
from .review_report import generate_report as generate_review_report

__all__ = [
    "generate_allocation_register_report",
    "generate_learner_management_report",
    "generate_milestone_report",
    "generate_overdue_milestone_report",
    "generate_project_completion_report",
    "generate_review_report",
]
