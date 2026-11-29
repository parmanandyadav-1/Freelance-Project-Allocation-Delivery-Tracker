"""Project allocation domain model."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Allocation:
    allocation_id: int
    learner_id: int
    project_id: int
    allocation_date: str
    due_date: str
    status: str
    submission_link: Optional[str]
    submission_date: Optional[str]
    completion_pct: float

    @classmethod
    def from_row(cls, row):
        """Create an allocation using values from a database row."""
        return cls(
            allocation_id=row["allocation_id"],
            learner_id=row["learner_id"],
            project_id=row["project_id"],
            allocation_date=row["allocation_date"],
            due_date=row["due_date"],
            status=row["status"],
            submission_link=row["submission_link"],
            submission_date=row["submission_date"],
            completion_pct=row["completion_pct"],
        )
