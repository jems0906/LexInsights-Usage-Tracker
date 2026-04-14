$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$generatedFiles = @(
    'data/raw/*.csv',
    'outputs/dashboard.html',
    'outputs/reports/*.csv',
    'outputs/reports/*.md'
)

foreach ($pattern in $generatedFiles) {
    $items = Get-ChildItem -Path $pattern -ErrorAction SilentlyContinue
    if ($items) {
        $items | Remove-Item -Force
    }
}

Get-ChildItem -Path . -Directory -Recurse -Filter '__pycache__' -ErrorAction SilentlyContinue |
    Remove-Item -Recurse -Force

Write-Host 'Removed generated data, generated outputs, and __pycache__ folders.'