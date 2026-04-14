from __future__ import annotations

import subprocess
import sys
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]


def run_script(script_name: str) -> None:
    script_path = BASE_DIR / "src" / script_name
    result = subprocess.run([sys.executable, str(script_path)], cwd=BASE_DIR, check=False)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def main() -> None:
    run_script("generate_mock_data.py")
    run_script("build_dashboard.py")
    print("LexInsights pipeline completed successfully.")


if __name__ == "__main__":
    main()