"""Delivery milestone domain model."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Milestone:
    milestone_id: int
    allocation_id: int
    title: str
    description: Optional[str]
    due_date: str
    status: str
    completed_at: Optional[str]

    @classmethod
    def from_row(cls, row):
        """Create a milestone using values from a database row."""
        return cls(
            milestone_id=row["milestone_id"],
            allocation_id=row["allocation_id"],
            title=row["title"],
            description=row["description"],
            due_date=row["due_date"],
            status=row["status"],
            completed_at=row["completed_at"],
        )
