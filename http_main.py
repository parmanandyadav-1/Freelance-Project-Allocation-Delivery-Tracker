"""Run the original standalone HTTP interface locally."""

from src.alloctrack.app import run_server


if __name__ == "__main__":
    run_server(5000)
