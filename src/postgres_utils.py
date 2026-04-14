from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import psycopg


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
SQL_DIR = BASE_DIR / "sql"
REQUIRED_TABLES = ("users", "cases", "sessions", "feature_events")


def get_connection_string() -> str:
    database_url = os.getenv("LEXINSIGHTS_DATABASE_URL") or os.getenv("DATABASE_URL")
    if database_url:
        return database_url

    host = os.getenv("LEXINSIGHTS_PGHOST", "localhost")
    port = os.getenv("LEXINSIGHTS_PGPORT", "5432")
    dbname = os.getenv("LEXINSIGHTS_PGDATABASE", "lexinsights")
    user = os.getenv("LEXINSIGHTS_PGUSER", "postgres")
    password = os.getenv("LEXINSIGHTS_PGPASSWORD", "postgres")
    sslmode = os.getenv("LEXINSIGHTS_PGSSLMODE", "prefer")
    return f"host={host} port={port} dbname={dbname} user={user} password={password} sslmode={sslmode}"


def get_connection() -> psycopg.Connection:
    return psycopg.connect(get_connection_string())


def fetch_dataframe(query: str) -> pd.DataFrame:
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()
            columns = [column.name for column in cursor.description] if cursor.description else []
    return pd.DataFrame(rows, columns=columns)


def fetch_table(table_name: str) -> pd.DataFrame:
    return fetch_dataframe(f"SELECT * FROM {table_name}")


def table_exists(table_name: str) -> bool:
    query = """
    SELECT EXISTS (
        SELECT 1
        FROM information_schema.tables
        WHERE table_schema = 'public' AND table_name = %s
    )
    """
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, (table_name,))
            result = cursor.fetchone()
    return bool(result and result[0])


def database_is_ready() -> bool:
    try:
        return all(table_exists(table_name) for table_name in REQUIRED_TABLES)
    except psycopg.Error:
        return False


def load_data_from_postgres() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    users = fetch_table("users")
    cases = fetch_table("cases")
    sessions = fetch_table("sessions")
    feature_events = fetch_table("feature_events")

    if not users.empty:
        users["signup_date"] = pd.to_datetime(users["signup_date"])
    if not cases.empty:
        cases["filed_date"] = pd.to_datetime(cases["filed_date"])
    if not sessions.empty:
        for column in ["session_start", "session_end", "week_start", "month_start"]:
            sessions[column] = pd.to_datetime(sessions[column])
    if not feature_events.empty:
        feature_events["event_ts"] = pd.to_datetime(feature_events["event_ts"])
    return users, cases, sessions, feature_events


def execute_sql_file(sql_path: Path) -> None:
    sql_text = sql_path.read_text(encoding="utf-8")
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(sql_text)
        connection.commit()


def copy_csv_to_table(table_name: str, csv_path: Path, columns: list[str]) -> None:
    column_list = ", ".join(columns)
    copy_statement = f"COPY {table_name} ({column_list}) FROM STDIN WITH (FORMAT csv, HEADER true)"
    with get_connection() as connection:
        with connection.cursor() as cursor:
            with cursor.copy(copy_statement) as copy:
                with csv_path.open("r", encoding="utf-8") as file_handle:
                    while True:
                        data = file_handle.read(1024 * 1024)
                        if not data:
                            break
                        copy.write(data)
        connection.commit()
