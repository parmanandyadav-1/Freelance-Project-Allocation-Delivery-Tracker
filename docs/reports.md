# Dashboard and reports

The dashboard summarizes learner and project counts, active and completed allocations, milestone completion, and overdue milestones. It also lists recent allocations and a learner-wise progress tracker.

The Reports page contains:

- Project completion and slot usage
- Overdue milestones, including days overdue
- Allocation and submission register
- Learner-wise assigned projects, completed projects, and average progress
- Milestone status register
- Reviewer feedback history

Each report has a CSV download. CSV exports are generated from the current database records. Sample CSV files are stored under `data/sample_reports/`.

Report data generation is split into feature-specific modules under `src/alloctrack/reports/`. Each module exposes a `generate_report` function; allocation and project completion modules also provide CSV-ready rows.
