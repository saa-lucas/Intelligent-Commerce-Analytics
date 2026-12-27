[CmdletBinding()]
param([switch]$Rebuild,[switch]$UsePgpass)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
$python = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Run Setup.ps1 first." }
$previous = $env:PGPASSWORD
try {
    if (-not $UsePgpass -and -not $previous) {
        $secret = Read-Host "ICA database password" -AsSecureString
        $env:PGPASSWORD = [System.Net.NetworkCredential]::new("",$secret).Password
    }
    if ($Rebuild) {
        & $python -m ica.pipeline --rebuild
        if ($LASTEXITCODE -ne 0) { throw "Build failed." }
    }
    & $python -m pytest -v
    if ($LASTEXITCODE -ne 0) { throw "Validation failed." }
} finally {
    $env:PGPASSWORD = $previous
}
