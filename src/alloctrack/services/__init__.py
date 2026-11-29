"""Business logic grouped by application entity."""

from .allocation_service import (
    allocate_project,
    cancel_allocation,
    delete_allocation,
    evaluate_eligibility,
    get_active_rule,
    sync_project_availability,
    save_submission,
    update_allocation_due_date,
    update_allocation_details,
    update_eligibility_rule,
)
from .learner_service import delete_learner, register_learner, toggle_learner_status, update_learner
from .milestone_service import (
    add_milestone,
    delete_milestone,
    get_overdue_milestones,
    recalculate_allocation_progress,
    update_milestone_due_date,
    update_milestone,
    update_milestone_status,
)
from .reviews_service import add_review, delete_review, update_review
from .project_service import delete_project, update_project_catalog

__all__ = [
    "add_milestone",
    "add_review",
    "allocate_project",
    "cancel_allocation",
    "delete_allocation",
    "delete_learner",
    "delete_milestone",
    "delete_project",
    "delete_review",
    "evaluate_eligibility",
    "get_active_rule",
    "get_overdue_milestones",
    "recalculate_allocation_progress",
    "register_learner",
    "save_submission",
    "sync_project_availability",
    "toggle_learner_status",
    "update_learner",
    "update_milestone_due_date",
    "update_milestone",
    "update_allocation_due_date",
    "update_allocation_details",
    "update_project_catalog",
    "update_review",
    "update_eligibility_rule",
    "update_milestone_status",
]
