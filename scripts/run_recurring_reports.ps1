$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'

if (-not (Test-Path $python)) {
    throw "Python virtual environment not found at $python"
}

Set-Location $root
& $python 'src/run_pipeline.py'

Write-Host "Reports refreshed under outputs/reports and dashboard rebuilt at outputs/dashboard.html"