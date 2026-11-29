# Freelance Project Allocation & Delivery Tracker

Freelance Project Allocation & Delivery Tracker manages learners, project allocations, delivery milestones, submissions, and reviews using Python, SQLite, and the standard library.

## Run

From the project root:

```bash
python main.py
```

Open <http://127.0.0.1:5000>. The app initializes `data/alloctrack.db` when the server starts. Set `ALLOCTRACK_DB` to use another database file.

To initialize the database without starting the server:

```bash
python -m src.alloctrack.scripts.init_db
```

## Streamlit Community Cloud deployment

Deployment configuration is in `.streamlit/config.toml`, and the Cloud dependency is listed in `requirements.txt`. See [the deployment guide](docs/streamlit-deployment.md) for the current app compatibility notes and deployment steps.

**The current application is a custom HTTP server, not a Streamlit app.** Streamlit Community Cloud requires a Streamlit script as its entry point, so these deployment files alone do not make the current UI deployable there. Do not select `main.py` as the Cloud entry point; it starts the standalone HTTP server. A Streamlit entry point/UI adapter is still required before the existing app can run on Community Cloud.

## Feature guides

- [Learners](docs/learner.md)
- [Project catalogue](docs/projects.md)
- [Eligibility and allocations](docs/allocations.md)
- [Milestones](docs/milestones.md)
- [Submissions and reviews](docs/reviews.md)
- [Dashboard and reports](docs/reports.md)
- [Database schema](docs/database-schema.md)

## Project layout

```text
.
├── main.py
├── data/
│   ├── alloctrack.db
│   └── sample_reports/
├── docs/
├── src/
│   └── alloctrack/
│       ├── app.py
│       ├── database.py
│       ├── handlers/
│       ├── models/
│       ├── reports/
│       ├── repository/
│       ├── scripts/
│       ├── services/
│       └── static/
└── tests/
```
