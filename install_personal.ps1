$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

if (-not (Test-Path -LiteralPath ".\.venv\Scripts\python.exe")) {
    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py) {
        & py -3 -m venv .venv
    } else {
        $python = Get-Command python -ErrorAction SilentlyContinue
        if (-not $python) {
            throw "Python was not found. Install Python 3.12 or later first."
        }
        & python -m venv .venv
    }
}

$pythonExe = ".\.venv\Scripts\python.exe"
& $pythonExe -m pip install --upgrade pip
& $pythonExe -m pip install -r requirements.txt

$configPath = Join-Path $ProjectRoot ".personal-config.ps1"
if (-not (Test-Path -LiteralPath $configPath)) {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $rng.GetBytes($bytes)
    } finally {
        $rng.Dispose()
    }
    $secret = [BitConverter]::ToString($bytes).Replace("-", "").ToLowerInvariant()
    @"
`$env:DJANGO_SECRET_KEY='$secret'
`$env:DJANGO_DEBUG='0'
`$env:DJANGO_ALLOWED_HOSTS='127.0.0.1,localhost'
`$env:FINTECH_DATA_DIR=(Join-Path `$PSScriptRoot 'data')
`$env:FINTECH_BACKUP_DIR=(Join-Path `$PSScriptRoot 'backup')
"@ | Set-Content -LiteralPath $configPath -Encoding UTF8
}

. $configPath
New-Item -ItemType Directory -Force -Path $env:FINTECH_DATA_DIR | Out-Null
New-Item -ItemType Directory -Force -Path $env:FINTECH_BACKUP_DIR | Out-Null
& $pythonExe manage.py migrate
& $pythonExe manage.py collectstatic --noinput

Write-Host ""
Write-Host "Installation completed. Run .\create_admin.ps1 to create your administrator account."
