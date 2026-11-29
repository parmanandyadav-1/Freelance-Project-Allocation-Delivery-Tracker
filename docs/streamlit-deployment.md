# Streamlit Community Cloud Deployment

## Deployment files

- `.streamlit/config.toml` contains app-level Streamlit configuration.
- `requirements.txt` declares the Streamlit runtime dependency.
- `.streamlit/secrets.toml` is ignored by Git. Add it only for local secrets; enter production secrets in the Community Cloud app settings instead.

## Current compatibility status

The Streamlit Community Cloud entry point is `main.py`. It imports `streamlit_app.py`, which renders the Streamlit UI and reuses the existing services, repositories, and reports. The original standalone HTTP interface remains available locally through `http_main.py`.

## Deploy

1. Push this project to a GitHub repository that your Streamlit account can access.
2. Open [Streamlit Community Cloud](https://share.streamlit.io/) and choose **Create app**.
3. Select the repository and deployment branch.
4. Select `main.py` as the entry-point file.
5. In **Advanced settings**, select the Python version compatible with the app. The current project uses standard-library SQLite and does not need an OS package manifest.
6. Deploy and inspect the app logs if the build or startup fails.

`data/alloctrack.db` is excluded from Git to avoid publishing local records. On a fresh deployment the app initializes the schema and seed data automatically. SQLite files written on Community Cloud are not guaranteed to persist across app rebuilds/restarts; use an external database for durable data.

Community Cloud requires an entry-point file and installs dependencies declared in `requirements.txt`. See the [deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), [file organization guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization), and [dependency guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies).

## SQLite data note

The application currently stores its database in `data/alloctrack.db` by default and supports overriding the location with `ALLOCTRACK_DB`. Community Cloud does not guarantee persistence for files written while an app is running. For durable production data, configure an externally hosted database and adapt the application's database/repository layer before deployment; a local SQLite file on Cloud must not be treated as durable storage. See Streamlit's [database connection guidance](https://docs.streamlit.io/develop/concepts/connections/connecting-to-data).
