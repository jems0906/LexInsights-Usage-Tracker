from __future__ import annotations

from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
import pandas as pd


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import app
import generate_mock_data
import run_sql_reports


class AppAndSqlTests(unittest.TestCase):
    def setUp(self) -> None:
        random.seed(generate_mock_data.RANDOM_SEED)
        np.random.seed(generate_mock_data.RANDOM_SEED)

    def test_prepare_filtered_frames_respects_filters(self) -> None:
        users = generate_mock_data.generate_users()
        cases = generate_mock_data.generate_cases()
        sessions = generate_mock_data.generate_sessions(users)
        feature_events = generate_mock_data.generate_feature_events(users, cases, sessions)

        sessions = sessions.copy()
        sessions["session_start"] = pd.to_datetime(sessions["session_start"], format="mixed")

        selected_segments = ["BigLaw"]
        selected_practice_areas = ["IP"]
        selected_features = ["motion_analytics"]
        filtered_users, filtered_cases, filtered_sessions, filtered_events = app.prepare_filtered_frames(
            users,
            cases,
            sessions,
            feature_events,
            selected_segments,
            selected_practice_areas,
            selected_features,
            (sessions["session_start"].min().normalize(), sessions["session_start"].max().normalize()),
        )

        self.assertTrue(filtered_users["segment"].isin(selected_segments).all())
        self.assertTrue(filtered_users["practice_area"].isin(selected_practice_areas).all())
        self.assertTrue(filtered_cases["practice_area"].isin(selected_practice_areas).all())
        self.assertTrue(filtered_sessions["primary_feature"].isin(selected_features).all())
        self.assertTrue(filtered_sessions["user_id"].isin(filtered_users["user_id"]).all())
        self.assertTrue(filtered_events["session_id"].isin(filtered_sessions["session_id"]).all())
        self.assertTrue(filtered_events["user_id"].isin(filtered_users["user_id"]).all())
        self.assertTrue(filtered_events["feature_name"].isin(selected_features).all())

    def test_parse_analytics_queries_extracts_named_queries(self) -> None:
        sql_text = """
-- 1. First report.
SELECT 1 AS value;

-- 2. Second report.
SELECT 2 AS value;
"""
        parsed = run_sql_reports.parse_analytics_queries(sql_text)

        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0][0], "1_first_report")
        self.assertEqual(parsed[0][1], "SELECT 1 AS value")
        self.assertEqual(parsed[1][0], "2_second_report")

    def test_run_sql_reports_main_writes_csv_outputs(self) -> None:
        fake_queries = [("sample_report", "SELECT 1 AS value")]
        fake_frame = pd.DataFrame([{"value": 1}])

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_output = Path(temp_dir)
            with mock.patch.object(run_sql_reports, "OUTPUT_DIR", temp_output), mock.patch.object(
                run_sql_reports, "parse_analytics_queries", return_value=fake_queries
            ), mock.patch.object(run_sql_reports, "fetch_dataframe", return_value=fake_frame), mock.patch(
                "pathlib.Path.read_text", return_value="-- ignored in test"
            ):
                run_sql_reports.main()

            output_file = temp_output / "sample_report.csv"
            self.assertTrue(output_file.exists())
            self.assertIn("value", output_file.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()