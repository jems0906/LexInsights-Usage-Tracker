$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

docker build -t lexinsights-dashboard:latest .

Write-Host "Built lexinsights-dashboard:latest"