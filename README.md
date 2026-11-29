# Freelance Project Allocation & Delivery Tracker

Freelance Project Allocation & Delivery Tracker manages learners, project allocations, delivery milestones, submissions, and reviews using Python, Streamlit, and SQLite. The project also retains a standalone HTTP interface for local use.

## Run

Start the Streamlit app from the project root:

```bash
streamlit run main.py
```

Open the URL printed by Streamlit (usually <http://localhost:8501>). The app initializes `data/alloctrack.db` when it starts. Set `ALLOCTRACK_DB` to use another database file.

To run the original standalone HTTP interface locally instead:

```bash
python http_main.py
```

Open <http://127.0.0.1:5000>.

To initialize the database without starting the server:

```bash
python -m src.alloctrack.scripts.init_db
```

## Streamlit Community Cloud deployment

Deployment configuration is in `.streamlit/config.toml`, and the Cloud dependency is listed in `requirements.txt`. See [the deployment guide](docs/streamlit-deployment.md) for deployment steps.

Select `main.py` as the Community Cloud entry point. `http_main.py` keeps the original standalone HTTP interface available for local use.

## Render deployment for the original HTTP app

The original HTTP interface uses Python's standard-library `ThreadingHTTPServer`, not Flask. To deploy that interface, create a Render Blueprint from `render.yaml`. Render runs `python http_main.py`, binds to its assigned port, and provides HTTPS. The Blueprint attaches a persistent disk for the SQLite database. See [Render deployment instructions](docs/render-deployment.md).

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
