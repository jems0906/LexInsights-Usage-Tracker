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

import build_dashboard
import generate_mock_data


class PipelineSmokeTests(unittest.TestCase):
    def setUp(self) -> None:
        random.seed(generate_mock_data.RANDOM_SEED)
        np.random.seed(generate_mock_data.RANDOM_SEED)

    def test_generate_mock_frames_have_expected_shape(self) -> None:
        users = generate_mock_data.generate_users()
        cases = generate_mock_data.generate_cases()
        sessions = generate_mock_data.generate_sessions(users)
        feature_events = generate_mock_data.generate_feature_events(users, cases, sessions)

        self.assertEqual(len(users), generate_mock_data.USER_COUNT)
        self.assertEqual(len(cases), generate_mock_data.CASE_COUNT)
        self.assertEqual(len(sessions), generate_mock_data.SESSION_COUNT)
        self.assertGreater(len(feature_events), len(sessions))
        self.assertEqual(users["user_id"].nunique(), len(users))
        self.assertEqual(cases["case_id"].nunique(), len(cases))
        self.assertEqual(sessions["session_id"].nunique(), len(sessions))
        self.assertTrue(set(sessions["user_id"]).issubset(set(users["user_id"])))
        self.assertTrue(set(feature_events["session_id"]).issubset(set(sessions["session_id"])))
        self.assertTrue(set(feature_events["case_id"]).issubset(set(cases["case_id"])))
        self.assertGreaterEqual(sessions["session_minutes"].min(), 6)
        self.assertGreaterEqual(feature_events["dwell_seconds"].min(), 15)

    def test_report_builders_and_writers_create_outputs(self) -> None:
        users = generate_mock_data.generate_users()
        cases = generate_mock_data.generate_cases()
        sessions = generate_mock_data.generate_sessions(users)
        feature_events = generate_mock_data.generate_feature_events(users, cases, sessions)

        sessions = sessions.copy()
        feature_events = feature_events.copy()
        sessions["session_start"] = pd.to_datetime(sessions["session_start"], format="mixed")
        sessions["session_end"] = pd.to_datetime(sessions["session_end"], format="mixed")
        sessions["week_start"] = pd.to_datetime(sessions["week_start"], format="mixed")
        sessions["month_start"] = pd.to_datetime(sessions["month_start"], format="mixed")
        feature_events["event_ts"] = pd.to_datetime(feature_events["event_ts"], format="mixed")

        weekly = build_dashboard.build_weekly_report(sessions)
        monthly = build_dashboard.build_monthly_report(sessions, feature_events)
        adoption = build_dashboard.build_feature_adoption_report(users, feature_events)
        churn = build_dashboard.build_churn_report(users, sessions)

        self.assertFalse(weekly.empty)
        self.assertFalse(monthly.empty)
        self.assertFalse(adoption.empty)
        self.assertFalse(churn.empty)
        self.assertIn("high_risk", set(churn["churn_risk"]))

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_reports = Path(temp_dir)
            with mock.patch.object(build_dashboard, "REPORTS_DIR", temp_reports):
                build_dashboard.write_reports(weekly, monthly, adoption, churn)
                build_dashboard.write_executive_summary(users, cases, sessions, feature_events, weekly, monthly, adoption, churn)

            self.assertTrue((temp_reports / "weekly_usage_report.csv").exists())
            self.assertTrue((temp_reports / "monthly_usage_report.csv").exists())
            self.assertTrue((temp_reports / "feature_adoption_report.csv").exists())
            self.assertTrue((temp_reports / "churn_risk_report.csv").exists())
            summary_path = temp_reports / "executive_summary.md"
            self.assertTrue(summary_path.exists())
            self.assertIn("LexInsights Usage Tracker Executive Summary", summary_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()