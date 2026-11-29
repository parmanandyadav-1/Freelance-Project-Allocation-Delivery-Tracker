"""Learner domain model."""

from dataclasses import dataclass


@dataclass
class Learner:
    learner_id: int
    full_name: str
    email: str
    batch: str
    skills: str
    attendance_pct: float
    assessment_score: float
    status: str
    created_at: str

    @classmethod
    def from_row(cls, row):
        """Create a learner using values from a database row."""
        return cls(
            learner_id=row["learner_id"],
            full_name=row["full_name"],
            email=row["email"],
            batch=row["batch"],
            skills=row["skills"],
            attendance_pct=row["attendance_pct"],
            assessment_score=row["assessment_score"],
            status=row["status"],
            created_at=row["created_at"],
        )
