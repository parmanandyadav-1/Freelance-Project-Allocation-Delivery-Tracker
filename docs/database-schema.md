# Database schema

AllocTrack uses SQLite. The schema is created by `src/alloctrack/scripts/init_db.py` and database connections are configured in `src/alloctrack/database.py`.

## Database location and setup

By default, the database file is `data/alloctrack.db`. Set the `ALLOCTRACK_DB` environment variable to use a different file. Start the app with `python main.py`; the app initializes the schema before serving requests. To initialize it without starting the web server, run:

```bash
python -m src.alloctrack.scripts.init_db
```

Connections return rows that can be accessed by column name and enable SQLite foreign-key enforcement.

## Relationships

```mermaid
erDiagram
    LEARNERS ||--o{ ALLOCATIONS : receives
    PROJECTS ||--o{ ALLOCATIONS : assigned_to
    ALLOCATIONS ||--o{ MILESTONES : has
    ALLOCATIONS ||--o{ REVIEWS : receives
```

Deleting a learner or project cascades to its allocations. Deleting an allocation cascades to its milestones and reviews.

## Tables

### `learners`

| Column | Type | Rules | Purpose |
|---|---|---|---|
| `learner_id` | INTEGER | Primary key, auto-increment | Learner identifier |
| `full_name` | TEXT | Required | Learner name |
| `email` | TEXT | Required, unique | Contact email |
| `batch` | TEXT | Required, default `6:00 PM - 7:30 PM` | Learner batch |
| `skills` | TEXT | Required | Comma-separated skills |
| `attendance_pct` | REAL | Required, default `0.0` | Attendance percentage |
| `assessment_score` | REAL | Required, default `0.0` | Assessment score |
| `status` | TEXT | Required, default `Active` | Learner status |
| `created_at` | TEXT | Required | Creation timestamp |

### `projects`

| Column | Type | Rules | Purpose |
|---|---|---|---|
| `project_id` | INTEGER | Primary key, auto-increment | Project identifier |
| `code` | TEXT | Required, unique | Project code |
| `title` | TEXT | Required | Project title |
| `description` | TEXT | Required | Project details and scope |
| `category` | TEXT | Required, default `Python & SQL` | Project category |
| `difficulty` | TEXT | Required, default `Intermediate` | Difficulty level |
| `max_slots` | INTEGER | Required, default `3` | Maximum active allocations |
| `availability` | TEXT | Required, default `Available` | Availability status |
| `required_skill` | TEXT | Default empty string | Optional skill requirement |
| `created_at` | TEXT | Required | Creation timestamp |

### `eligibility_rules`

| Column | Type | Rules | Purpose |
|---|---|---|---|
| `rule_id` | INTEGER | Primary key, auto-increment | Rule identifier |
| `rule_name` | TEXT | Required | Rule profile name |
| `min_attendance` | REAL | Required, default `75.0` | Minimum attendance percentage |
| `min_score` | REAL | Required, default `60.0` | Minimum assessment score |
| `required_status` | TEXT | Required, default `Active` | Required learner status; an empty value means any status |
| `enforce_skill_match` | INTEGER | Required, default `0` | Whether to check project skill requirements |
| `allow_multiple_active` | INTEGER | Required, default `0` | Whether different active projects are allowed for one learner |
| `is_active` | INTEGER | Required, default `1` | Marks the active rule |
| `updated_at` | TEXT | Required | Rule creation/update timestamp |

The setup script inserts a default eligibility rule if the table is empty. Saving a rule deactivates existing rules and adds a new active rule.

### `allocations`

| Column | Type | Rules | Purpose |
|---|---|---|---|
| `allocation_id` | INTEGER | Primary key, auto-increment | Allocation identifier |
| `learner_id` | INTEGER | Required, foreign key to `learners.learner_id`, cascade delete | Assigned learner |
| `project_id` | INTEGER | Required, foreign key to `projects.project_id`, cascade delete | Assigned project |
| `allocation_date` | TEXT | Required | Allocation date |
| `due_date` | TEXT | Required | Target delivery date |
| `status` | TEXT | Required, default `Active` | Allocation status |
| `submission_link` | TEXT | Default empty string | Submitted project URL |
| `submission_date` | TEXT | Default empty string | Submission date |
| `completion_pct` | REAL | Required, default `0.0` | Current completion percentage |

### `milestones`

| Column | Type | Rules | Purpose |
|---|---|---|---|
| `milestone_id` | INTEGER | Primary key, auto-increment | Milestone identifier |
| `allocation_id` | INTEGER | Required, foreign key to `allocations.allocation_id`, cascade delete | Parent allocation |
| `title` | TEXT | Required | Milestone title |
| `description` | TEXT | Default empty string | Milestone details |
| `due_date` | TEXT | Required | Milestone due date |
| `status` | TEXT | Required, default `Pending` | Milestone status |
| `completed_at` | TEXT | Default empty string | Completion date when completed |

Allocation progress is recalculated from completed milestones. An approved review can also set an allocation to 100% complete.

### `reviews`

| Column | Type | Rules | Purpose |
|---|---|---|---|
| `review_id` | INTEGER | Primary key, auto-increment | Review identifier |
| `allocation_id` | INTEGER | Required, foreign key to `allocations.allocation_id`, cascade delete | Reviewed allocation |
| `reviewer_name` | TEXT | Required, default `Project Mentor` | Reviewer name |
| `feedback` | TEXT | Required | Review comments |
| `rating` | INTEGER | Required, default `4` | Review rating |
| `review_status` | TEXT | Required, default `Approved` | Review status |
| `review_date` | TEXT | Required | Review date |

## Date and status values

Dates are stored as ISO-formatted text (`YYYY-MM-DD`). Creation and update timestamps use `YYYY-MM-DD HH:MM:SS` text.

The schema defines required fields, defaults, primary keys, unique constraints, and foreign keys. It does not define `CHECK` constraints for status values, percentage ranges, or rating ranges; the application forms and business logic provide those checks.

No additional indexes are explicitly created. SQLite creates indexes for primary-key and unique constraints.
