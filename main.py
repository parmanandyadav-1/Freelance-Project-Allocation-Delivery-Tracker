"""Canonical project entry point."""

from src.alloctrack.app import run_server


def main():
    run_server(5000)


if __name__ == "__main__":
    main()
