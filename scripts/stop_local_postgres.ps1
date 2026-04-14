$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

docker compose stop postgres

Write-Host "PostgreSQL container stopped."