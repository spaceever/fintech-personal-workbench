$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$configPath = Join-Path $ProjectRoot ".personal-config.ps1"
if (-not (Test-Path -LiteralPath $configPath)) {
    throw "The app is not installed. Run .\install_personal.ps1 first."
}
if (-not (Test-Path -LiteralPath ".\.venv\Scripts\python.exe")) {
    throw "The virtual environment is missing. Run .\install_personal.ps1 first."
}

. $configPath
Write-Host "Starting the personal edition: http://127.0.0.1:8000/accounts/login/"
& ".\.venv\Scripts\python.exe" -m waitress --listen=127.0.0.1:8000 fintech_portal.wsgi:application
