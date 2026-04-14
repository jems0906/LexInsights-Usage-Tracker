param(
    [switch]$EnablePostgres,
    [switch]$LaunchApp
)

$ErrorActionPreference = 'Stop'

function Import-DotEnv {
    param([string]$FilePath)

    if (-not (Test-Path $FilePath)) {
        return
    }

    Get-Content $FilePath | ForEach-Object {
        $line = $_.Trim()
        if (-not $line -or $line.StartsWith('#')) {
            return
        }

        $parts = $line -split '=', 2
        if ($parts.Count -eq 2) {
            [System.Environment]::SetEnvironmentVariable($parts[0].Trim(), $parts[1].Trim(), 'Process')
        }
    }
}

function Test-DockerAvailable {
    $null = Get-Command docker -ErrorAction Stop
    docker info | Out-Null
}

function Wait-ForPostgresHealth {
    param([int]$MaxAttempts = 30)

    for ($attempt = 1; $attempt -le $MaxAttempts; $attempt++) {
        $status = docker inspect --format='{{.State.Health.Status}}' lexinsights-postgres 2>$null
        if ($LASTEXITCODE -eq 0 -and $status -eq 'healthy') {
            return
        }
        Start-Sleep -Seconds 2
    }

    throw 'PostgreSQL container did not become healthy within the expected time window.'
}

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'

if (-not (Test-Path $python)) {
    throw "Python virtual environment not found at $python"
}

Set-Location $root
Import-DotEnv (Join-Path $root '.env')

& $python 'src/run_pipeline.py'

if ($EnablePostgres) {
    Test-DockerAvailable
    docker compose up -d postgres
    Wait-ForPostgresHealth
    & $python 'src/load_postgres.py'
    & $python 'src/run_sql_reports.py'
}

& $python 'src/check_project_status.py'

if ($LaunchApp) {
    & $python -m streamlit run 'src/app.py'
}