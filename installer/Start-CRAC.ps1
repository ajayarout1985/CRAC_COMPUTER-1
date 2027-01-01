$ErrorActionPreference = 'Stop'
$installRoot = Join-Path $env:LOCALAPPDATA 'CRAC COMPUTER'
$python = Join-Path $installRoot 'runtime\venv\Scripts\python.exe'
$backendDirectory = Join-Path $installRoot 'backend'
$frontendDirectory = Join-Path $installRoot 'frontend'
$dataDirectory = Join-Path $installRoot 'data'
$logsDirectory = Join-Path $dataDirectory 'logs'
$portsPath = Join-Path $dataDirectory 'local-ports.json'

if (-not (Test-Path -LiteralPath $python)) {
    throw 'CRAC COMPUTER is not fully installed. Run the setup executable again.'
}
if (-not (Test-Path -LiteralPath $portsPath)) {
    throw 'The local port settings are missing. Run the setup executable again.'
}
$ports = Get-Content -LiteralPath $portsPath -Raw | ConvertFrom-Json
$apiPort = [int]$ports.apiPort
$frontendPort = [int]$ports.frontendPort

foreach ($name in @(
    'APP_ENV', 'API_HOST', 'API_PORT', 'DATABASE_URL', 'SECRET_KEY',
    'JWT_ACCESS_TOKEN_MINUTES', 'JWT_REFRESH_TOKEN_DAYS', 'CORS_ORIGINS',
    'FRONTEND_BASE_URL', 'STORAGE_ROOT', 'PUBLIC_ASSET_BASE_URL',
    'INSTITUTE_NAME', 'INSTITUTE_ADDRESS', 'DEFAULT_CURRENCY', 'LOG_LEVEL'
)) {
    Remove-Item "Env:$name" -ErrorAction SilentlyContinue
}

function Test-LocalEndpoint([string]$url) {
    try {
        $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
        return $response.StatusCode -eq 200
    }
    catch {
        return $false
    }
}

function Test-OwnedService([string]$name, [string]$commandPattern) {
    $pidPath = Join-Path $dataDirectory "$name.pid"
    if (-not (Test-Path -LiteralPath $pidPath)) {
        return $false
    }

    $processId = 0
    if (-not [int]::TryParse((Get-Content -LiteralPath $pidPath -Raw), [ref]$processId)) {
        return $false
    }
    $process = Get-CimInstance Win32_Process -Filter "ProcessId = $processId" -ErrorAction SilentlyContinue
    return [bool](
        $process -and $process.ExecutablePath -and $process.CommandLine -and
        $process.ExecutablePath.StartsWith($installRoot, [StringComparison]::OrdinalIgnoreCase) -and
        $process.CommandLine -match $commandPattern
    )
}

$backendUrl = "http://127.0.0.1:$apiPort"
$frontendUrl = "http://127.0.0.1:$frontendPort"
$backendEndpointResponding = Test-LocalEndpoint "$backendUrl/api/v1/health"
$backendOwned = Test-OwnedService 'backend' '-m\s+uvicorn\s+app\.main:app'
if ($backendEndpointResponding -and -not $backendOwned) {
    throw "Port $apiPort is already serving another application. Rerun setup to select another port."
}
$backendReady = $false
if ($backendOwned) {
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        if (Test-LocalEndpoint "$backendUrl/api/v1/health") {
            $backendReady = $true
            break
        }
        Start-Sleep -Milliseconds 500
    }
    if (-not $backendReady) {
        throw 'The previously started local API is not responding. Check the backend log before retrying.'
    }
}
$frontendEndpointResponding = Test-LocalEndpoint "$frontendUrl/__local_health"
$frontendOwned = Test-OwnedService 'frontend' 'local_server\.py'
if ($frontendEndpointResponding -and -not $frontendOwned) {
    throw "Port $frontendPort is already serving another application. Rerun setup to select another port."
}
$frontendReady = $false
if ($frontendOwned) {
    for ($attempt = 0; $attempt -lt 40; $attempt++) {
        if (Test-LocalEndpoint "$frontendUrl/__local_health") {
            $frontendReady = $true
            break
        }
        Start-Sleep -Milliseconds 250
    }
    if (-not $frontendReady) {
        throw 'The previously started local website is not responding. Check the frontend log before retrying.'
    }
}

if (-not $backendReady) {
    $backendLog = Join-Path $logsDirectory 'backend.log'
    $backendError = Join-Path $logsDirectory 'backend-error.log'
    $process = Start-Process -FilePath $python `
        -ArgumentList @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', "$apiPort", '--no-access-log') `
        -WorkingDirectory $backendDirectory -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput $backendLog -RedirectStandardError $backendError
    Set-Content -LiteralPath (Join-Path $dataDirectory 'backend.pid') -Value $process.Id

    $backendReady = $false
    for ($attempt = 0; $attempt -lt 60; $attempt++) {
        Start-Sleep -Milliseconds 500
        if (Test-LocalEndpoint "$backendUrl/api/v1/health") {
            $backendReady = $true
            break
        }
        if ($process.HasExited) {
            break
        }
    }
    if (-not $backendReady) {
        throw "The local API did not start. See '$backendError'."
    }
}

if (-not $frontendReady) {
    $frontendLog = Join-Path $logsDirectory 'frontend.log'
    $frontendError = Join-Path $logsDirectory 'frontend-error.log'
    $serverScript = '"' + (Join-Path $installRoot 'local_server.py') + '"'
    $browserRoot = '"' + (Join-Path $frontendDirectory 'browser') + '"'
    $process = Start-Process -FilePath $python `
        -ArgumentList @($serverScript, '--root', $browserRoot, '--api-port', "$apiPort", '--port', "$frontendPort") `
        -WorkingDirectory $installRoot -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput $frontendLog -RedirectStandardError $frontendError
    Set-Content -LiteralPath (Join-Path $dataDirectory 'frontend.pid') -Value $process.Id

    $frontendReady = $false
    for ($attempt = 0; $attempt -lt 40; $attempt++) {
        Start-Sleep -Milliseconds 250
        if (Test-LocalEndpoint "$frontendUrl/__local_health") {
            $frontendReady = $true
            break
        }
        if ($process.HasExited) {
            break
        }
    }
    if (-not $frontendReady) {
        throw "The local website did not start. See '$frontendError'."
    }
}

Start-Process "$frontendUrl/"
