# Deploy the HTTP application to Render

The original application uses Python's built-in `ThreadingHTTPServer`; it is not a Flask app. Render serves it as a Python web service and provides the public HTTPS endpoint.

## Deploy with the Blueprint

1. Push this repository to GitHub.
2. In Render, choose **New → Blueprint** and connect this repository.
3. Review the service in `render.yaml` and create it. The Blueprint uses `python http_main.py` and the app listens on Render's `PORT` at `0.0.0.0`.
4. Wait for the build and health check to complete. Render assigns the service an HTTPS URL.

The Blueprint provisions a 1 GB persistent disk mounted at `/var/data` and sets `ALLOCTRACK_DB=/var/data/alloctrack.db`. Keep this path on the persistent disk so database records survive restarts and deployments. Persistent disks may require a paid Render plan; check the current plan and pricing before creating the service.

## Deploy without a Blueprint

Create a **Web Service** from the repository, select Python, set the build command to `pip install -r requirements.txt`, and set the start command to `python http_main.py`. Add `ALLOCTRACK_DB=/var/data/alloctrack.db`, then attach a persistent disk mounted at `/var/data`.

## Local run

`python http_main.py` still defaults to port 5000. The server also reads the `PORT` environment variable provided by Render.
