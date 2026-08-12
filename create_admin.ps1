$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$configPath = Join-Path $ProjectRoot ".personal-config.ps1"
if (-not (Test-Path -LiteralPath $configPath)) {
    throw "The app is not installed. Run .\install_personal.ps1 first."
}

. $configPath
& ".\.venv\Scripts\python.exe" manage.py createsuperuser
