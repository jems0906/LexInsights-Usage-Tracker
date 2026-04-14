from __future__ import annotations

import importlib.util
from pathlib import Path
import re

from build_dashboard import OUTPUT_DIR, RAW_DIR, REPORTS_DIR
from postgres_utils import database_is_ready, get_connection_string


BASE_DIR = Path(__file__).resolve().parents[1]


def status_line(label: str, ok: bool, detail: str) -> str:
    state = "OK" if ok else "WARN"
    return f"[{state}] {label}: {detail}"


def path_exists(path: Path) -> bool:
    return path.exists()


def package_installed(package_name: str) -> bool:
    return importlib.util.find_spec(package_name) is not None


def redact_connection_string(connection_string: str) -> str:
    return re.sub(r"password=([^\s]+)", "password=***", connection_string)


def build_status_lines() -> list[str]:
    checks: list[str] = []

    raw_files = [
        RAW_DIR / "users.csv",
        RAW_DIR / "cases.csv",
        RAW_DIR / "sessions.csv",
        RAW_DIR / "feature_events.csv",
    ]
    report_files = [
        OUTPUT_DIR / "dashboard.html",
        REPORTS_DIR / "weekly_usage_report.csv",
        REPORTS_DIR / "monthly_usage_report.csv",
        REPORTS_DIR / "feature_adoption_report.csv",
        REPORTS_DIR / "churn_risk_report.csv",
        REPORTS_DIR / "executive_summary.md",
    ]

    raw_count = sum(path_exists(path) for path in raw_files)
    report_count = sum(path_exists(path) for path in report_files)

    checks.append(status_line("Raw dataset files", raw_count == len(raw_files), f"{raw_count}/{len(raw_files)} present"))
    checks.append(status_line("Generated outputs", report_count == len(report_files), f"{report_count}/{len(report_files)} present"))
    checks.append(status_line("Python package pandas", package_installed("pandas"), "required for analytics pipeline"))
    checks.append(status_line("Python package plotly", package_installed("plotly"), "required for charts"))
    checks.append(status_line("Python package streamlit", package_installed("streamlit"), "required for live dashboard"))
    checks.append(status_line("Python package psycopg", package_installed("psycopg"), "required for PostgreSQL mode"))

    checks.append(status_line("PostgreSQL config", True, redact_connection_string(get_connection_string())))

    try:
        pg_ready = database_is_ready()
        checks.append(status_line("PostgreSQL tables", pg_ready, "database-backed mode available" if pg_ready else "tables not ready or database unavailable"))
    except Exception as error:
        checks.append(status_line("PostgreSQL tables", False, str(error)))

    return checks


def main() -> None:
    print("LexInsights project status\n")
    for line in build_status_lines():
        print(line)


if __name__ == "__main__":
    main()