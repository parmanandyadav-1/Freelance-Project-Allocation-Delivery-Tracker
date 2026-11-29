"""Reviewer feedback domain model."""

from dataclasses import dataclass


@dataclass
class Review:
    review_id: int
    allocation_id: int
    reviewer_name: str
    feedback: str
    rating: int
    review_status: str
    review_date: str

    @classmethod
    def from_row(cls, row):
        """Create a review using values from a database row."""
        return cls(
            review_id=row["review_id"],
            allocation_id=row["allocation_id"],
            reviewer_name=row["reviewer_name"],
            feedback=row["feedback"],
            rating=row["rating"],
            review_status=row["review_status"],
            review_date=row["review_date"],
        )
