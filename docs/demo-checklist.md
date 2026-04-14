# Demo Checklist

## Fast local demo

1. Activate the virtual environment.
2. Run `./scripts/bootstrap_demo.ps1`.
3. Confirm status output shows raw files and generated outputs as `OK`.
4. Launch the app with `./scripts/run_streamlit.ps1`.
5. Open the dashboard and verify:
   judge/lawyer search chart renders
   motion analytics vs docket search adoption chart renders
   churn watchlist table is populated
   weekly and monthly charts render

## PostgreSQL demo

1. Ensure Docker or a local PostgreSQL instance is healthy.
2. Set environment variables from `.env.example` or create `.env`.
3. Start PostgreSQL with `./scripts/start_local_postgres.ps1` or your own database.
4. Load the generated CSVs with `./scripts/load_postgres.ps1`.
5. Export SQL analytics results with `./scripts/run_sql_exports.ps1`.
6. Launch the app and switch the sidebar mode to `PostgreSQL`.
7. Confirm the app loads without PostgreSQL warnings.

## Containerized demo stack

1. Ensure Docker runtime is healthy.
2. Run `./scripts/start_demo_stack.ps1`.
3. Wait for the app container to bootstrap and expose port `8501`.
4. Open `http://localhost:8501`.
5. Stop the stack with `./scripts/stop_demo_stack.ps1`.

## Before handoff

1. Run `./scripts/run_tests.ps1`.
2. Run `./scripts/check_project_status.ps1`.
3. Confirm `README.md` matches the intended run path.
4. Confirm generated artifacts are not being committed because `.gitignore` excludes them.