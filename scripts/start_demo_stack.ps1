$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

docker compose up -d --build

Write-Host "Demo stack started. The dashboard should be available on http://localhost:8501 once the app container finishes bootstrapping data."