[CmdletBinding()]
param([switch]$SkipInstall)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not $SkipInstall) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3.12 -m venv .venv
    } else {
        & python -m venv .venv
    }
    if ($LASTEXITCODE -ne 0) { throw "Install Python 3.12 x64 with the launcher." }
    & .\.venv\Scripts\python.exe -m pip install -e ".[test]"
    if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }
}
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Write-Host "Check .env and run scripts\Run.ps1 -Rebuild"
