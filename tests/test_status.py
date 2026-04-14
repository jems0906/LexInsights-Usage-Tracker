from __future__ import annotations

from pathlib import Path
import sys
import unittest
from unittest import mock


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import check_project_status


class StatusTests(unittest.TestCase):
    def test_redact_connection_string_masks_password(self) -> None:
        connection = "host=localhost port=5432 dbname=lexinsights user=postgres password=supersecret sslmode=prefer"
        redacted = check_project_status.redact_connection_string(connection)

        self.assertNotIn("supersecret", redacted)
        self.assertIn("password=***", redacted)

    def test_build_status_lines_reports_postgres_warning(self) -> None:
        with mock.patch.object(check_project_status, "database_is_ready", return_value=False), mock.patch.object(
            check_project_status, "get_connection_string", return_value="host=localhost password=postgres"
        ):
            status_lines = check_project_status.build_status_lines()

        self.assertGreaterEqual(len(status_lines), 8)
        self.assertTrue(any("Raw dataset files" in line for line in status_lines))
        self.assertTrue(any("PostgreSQL config" in line and "password=***" in line for line in status_lines))
        self.assertTrue(any("PostgreSQL tables" in line and "WARN" in line for line in status_lines))


if __name__ == "__main__":
    unittest.main()