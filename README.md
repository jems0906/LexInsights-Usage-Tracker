# LexInsights Usage Tracker

LexInsights Usage Tracker is a mock legal analytics dashboard for Lex Machina-style product usage analysis. It covers judge and lawyer search behavior, motion analytics versus docket search adoption, user segmentation, churn signals, and recurring weekly/monthly reporting.

## Core stack

- PostgreSQL SQL assets in [sql](sql)
- Python data pipeline and dashboard code in [src](src)
- Streamlit live app in [src/app.py](src/app.py)
- PowerShell operational shortcuts in [scripts](scripts)

## Fast start

1. Install dependencies.

```bash
pip install -r requirements.txt
```

2. Generate data and reports.

```bash
python src/run_pipeline.py
```

Windows PowerShell:

```powershell
./scripts/bootstrap_demo.ps1
```

3. Launch the app.

```bash
streamlit run src/app.py
```

Windows PowerShell:

```powershell
./scripts/run_streamlit.ps1
```

## Main commands

- Run demo pipeline: [scripts/bootstrap_demo.ps1](scripts/bootstrap_demo.ps1)
- Check project status: [scripts/check_project_status.ps1](scripts/check_project_status.ps1)
- Run tests: [scripts/run_tests.ps1](scripts/run_tests.ps1)
- Clean generated artifacts: [scripts/clean_project.ps1](scripts/clean_project.ps1)
- Launch app: [scripts/run_streamlit.ps1](scripts/run_streamlit.ps1)

## PostgreSQL mode

Use PostgreSQL when you want the SQL-backed workflow instead of CSV mode.

1. Set environment variables from [.env.example](.env.example), or use `LEXINSIGHTS_DATABASE_URL`.
2. Start PostgreSQL locally if needed.

```powershell
./scripts/start_local_postgres.ps1
```

3. Load generated CSV data.

```powershell
./scripts/load_postgres.ps1
```

4. Export SQL query results.

```powershell
./scripts/run_sql_exports.ps1
```

The Streamlit app can then be switched to `PostgreSQL` mode from the sidebar.

## Containers

- Build app image: [scripts/build_app_image.ps1](scripts/build_app_image.ps1)
- Run app container: [scripts/run_app_container.ps1](scripts/run_app_container.ps1)
- Start combined app plus PostgreSQL stack: [scripts/start_demo_stack.ps1](scripts/start_demo_stack.ps1)
- Stop combined stack: [scripts/stop_demo_stack.ps1](scripts/stop_demo_stack.ps1)

The standalone app container and the combined demo stack both mount host [data/raw](data/raw) and [outputs](outputs). If generated CSV data is missing, the container entrypoint bootstraps it automatically before launching Streamlit.

## Outputs

Running the pipeline generates:

- [data/raw](data/raw) CSV source data
- [outputs/dashboard.html](outputs/dashboard.html)
- [outputs/reports](outputs/reports) recurring report files

## Docs and CI

- Architecture: [docs/architecture.md](docs/architecture.md)
- Demo checklist: [docs/demo-checklist.md](docs/demo-checklist.md)
- CI workflow: [.github/workflows/ci.yml](.github/workflows/ci.yml)

The test suite covers data generation, report writing, status reporting, Streamlit filter logic, and SQL export behavior.