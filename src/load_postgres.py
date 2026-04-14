from __future__ import annotations

from pathlib import Path

from postgres_utils import RAW_DIR, SQL_DIR, copy_csv_to_table, execute_sql_file


LOAD_ORDER = {
    "users": [
        "user_id",
        "user_name",
        "organization",
        "segment",
        "role_type",
        "practice_area",
        "region",
        "signup_date",
        "activity_profile",
    ],
    "cases": [
        "case_id",
        "case_name",
        "court",
        "practice_area",
        "judge_name",
        "lead_lawyer_name",
        "filed_date",
        "status",
    ],
    "sessions": [
        "session_id",
        "user_id",
        "session_start",
        "session_end",
        "session_minutes",
        "searches_count",
        "documents_viewed",
        "engagement_score",
        "primary_feature",
        "week_start",
        "month_start",
    ],
    "feature_events": [
        "event_id",
        "session_id",
        "user_id",
        "case_id",
        "event_ts",
        "feature_name",
        "action_type",
        "search_target_type",
        "searched_entity",
        "result_count",
        "dwell_seconds",
    ],
}


def ensure_csv_inputs() -> None:
    missing = [table_name for table_name in LOAD_ORDER if not (RAW_DIR / f"{table_name}.csv").exists()]
    if missing:
        names = ", ".join(missing)
        raise SystemExit(f"Missing generated CSV files for: {names}. Run src/run_pipeline.py first.")


def main() -> None:
    ensure_csv_inputs()
    execute_sql_file(SQL_DIR / "schema.sql")
    execute_sql_file(Path(__file__).resolve().parents[1] / "sql" / "reset_tables.sql")

    for table_name, columns in LOAD_ORDER.items():
        copy_csv_to_table(table_name, RAW_DIR / f"{table_name}.csv", columns)
        print(f"Loaded {table_name}.csv into PostgreSQL table {table_name}.")

    print("PostgreSQL load completed successfully.")


if __name__ == "__main__":
    main()