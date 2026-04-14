$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

docker run --rm -p 8501:8501 --name lexinsights-dashboard `
	-v "${root}/data/raw:/app/data/raw" `
	-v "${root}/outputs:/app/outputs" `
	lexinsights-dashboard:latest