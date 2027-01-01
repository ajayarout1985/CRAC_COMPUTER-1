$ErrorActionPreference = 'Stop'
$installRoot = Join-Path $env:LOCALAPPDATA 'CRAC COMPUTER'
$python = Join-Path $installRoot 'runtime\venv\Scripts\python.exe'

if (-not (Test-Path -LiteralPath $python)) {
    throw 'CRAC COMPUTER is not installed.'
}

foreach ($name in @(
    'APP_ENV', 'API_HOST', 'API_PORT', 'DATABASE_URL', 'SECRET_KEY',
    'JWT_ACCESS_TOKEN_MINUTES', 'JWT_REFRESH_TOKEN_DAYS', 'CORS_ORIGINS',
    'FRONTEND_BASE_URL', 'STORAGE_ROOT', 'PUBLIC_ASSET_BASE_URL',
    'INSTITUTE_NAME', 'INSTITUTE_ADDRESS', 'DEFAULT_CURRENCY', 'LOG_LEVEL'
)) {
    Remove-Item "Env:$name" -ErrorAction SilentlyContinue
}

Push-Location (Join-Path $installRoot 'backend')
try {
    & $python -m app.cli bootstrap-admin
    if ($LASTEXITCODE -ne 0) {
        throw 'Administrator account setup did not complete.'
    }
}
finally {
    Pop-Location
}
