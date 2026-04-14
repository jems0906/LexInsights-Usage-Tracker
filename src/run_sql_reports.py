from __future__ import annotations

from pathlib import Path
import re

from postgres_utils import BASE_DIR, SQL_DIR, fetch_dataframe


OUTPUT_DIR = BASE_DIR / "outputs" / "reports" / "sql"


def parse_analytics_queries(sql_text: str) -> list[tuple[str, str]]:
    parts = re.split(r"(?m)^--\s+", sql_text)
    parsed_queries: list[tuple[str, str]] = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        lines = part.splitlines()
        title = lines[0].strip().lower().replace(".", "")
        sql = "\n".join(lines[1:]).strip()
        if sql.endswith(";"):
            sql = sql[:-1]
        slug = re.sub(r"[^a-z0-9]+", "_", title).strip("_")
        parsed_queries.append((slug, sql))
    return parsed_queries


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    sql_text = (SQL_DIR / "analytics_queries.sql").read_text(encoding="utf-8")
    for slug, query in parse_analytics_queries(sql_text):
        frame = fetch_dataframe(query)
        output_path = OUTPUT_DIR / f"{slug}.csv"
        frame.to_csv(output_path, index=False)
        print(f"Wrote {output_path.name}")

    print("SQL report export completed successfully.")


if __name__ == "__main__":
    main()