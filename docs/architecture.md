# LexInsights Usage Tracker Architecture

## Overview

LexInsights Usage Tracker is a mock legal analytics project with two analysis modes:

1. CSV-backed analytics for fast local demos
2. PostgreSQL-backed analytics for SQL-oriented reporting workflows

The project models a legal product analytics use case around:

- judge and lawyer search behavior
- feature adoption of motion analytics and docket search
- user segmentation by firm profile
- churn detection from declining usage
- recurring weekly and monthly reporting

## Data flow

1. `src/generate_mock_data.py`
   Creates mock users, cases, sessions, and feature events under `data/raw/`.

2. `src/build_dashboard.py`
   Reads generated CSV files, computes weekly/monthly/churn/adoption metrics, writes CSV reports, and renders `outputs/dashboard.html`.

3. `src/app.py`
   Runs the interactive Streamlit dashboard with filters and downloads.
   Supports `CSV` mode and `PostgreSQL` mode.

4. `src/load_postgres.py`
   Loads generated CSV data into PostgreSQL using the schema in `sql/schema.sql`.

5. `src/run_sql_reports.py`
   Executes SQL analytics queries from `sql/analytics_queries.sql` and exports their results to CSV.

## Key directories

- `src/`: application, data pipeline, and PostgreSQL utilities
- `sql/`: schema, reset, loading, and analytics SQL
- `scripts/`: Windows PowerShell operational shortcuts
- `data/raw/`: generated source CSV datasets
- `outputs/`: dashboard and report artifacts
- `tests/`: automated unittest smoke coverage
- `.github/workflows/`: CI automation

## Main entry points

- `scripts/bootstrap_demo.ps1`
  Runs the CSV demo pipeline and prints project status.

- `scripts/run_streamlit.ps1`
  Launches the interactive Streamlit app.

- `scripts/run_tests.ps1`
  Runs the automated unittest suite.

- `scripts/start_demo_stack.ps1`
  Starts the combined Docker Compose demo stack.

## Runtime modes

### CSV mode

Default and simplest mode.
Recommended for local demos and quick validation.

Requirements:

- Python environment
- generated CSV data under `data/raw/`

### PostgreSQL mode

Used when demonstrating SQL-backed dashboards and export workflows.

Requirements:

- PostgreSQL connection settings from `.env` or environment variables
- loaded tables: `users`, `cases`, `sessions`, `feature_events`

## Testing and validation

The repository includes local smoke tests and CI coverage for:

- data generation integrity
- report building and file writing
- status reporting
- Streamlit filter logic
- SQL export parsing and writing

Primary test command:

```powershell
./scripts/run_tests.ps1
```

## Deployment notes

- `Dockerfile` packages the Streamlit app
- `docker-compose.yml` defines the combined app and PostgreSQL demo stack
- `src/container_entrypoint.py` bootstraps CSV data when needed before launching Streamlit