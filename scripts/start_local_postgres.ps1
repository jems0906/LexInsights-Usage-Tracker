$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

docker compose up -d postgres

Write-Host "PostgreSQL container started. Wait for the health check to pass, then run scripts/load_postgres.ps1."