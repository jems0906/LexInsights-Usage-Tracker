from __future__ import annotations

from pathlib import Path
import os
import subprocess
import sys


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
REQUIRED_FILES = [
    RAW_DIR / "users.csv",
    RAW_DIR / "cases.csv",
    RAW_DIR / "sessions.csv",
    RAW_DIR / "feature_events.csv",
]


def ensure_csv_data() -> None:
    if all(path.exists() for path in REQUIRED_FILES):
        return

    print("CSV dataset not found. Running analytics pipeline to generate demo data.")
    result = subprocess.run([sys.executable, str(BASE_DIR / "src" / "run_pipeline.py")], cwd=BASE_DIR, check=False)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def main() -> None:
    if os.getenv("LEXINSIGHTS_BOOTSTRAP_DATA", "true").lower() == "true":
        ensure_csv_data()

    os.execvp(
        sys.executable,
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "src/app.py",
            "--server.address=0.0.0.0",
            "--server.port=8501",
        ],
    )


if __name__ == "__main__":
    main()