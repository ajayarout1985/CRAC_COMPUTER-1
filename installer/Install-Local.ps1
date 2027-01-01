$ErrorActionPreference = 'Stop'
$script:installLogPath = $null

function Clear-AppEnvironment {
    $names = @(
        'APP_ENV', 'API_HOST', 'API_PORT', 'DATABASE_URL', 'SECRET_KEY',
        'JWT_ACCESS_TOKEN_MINUTES', 'JWT_REFRESH_TOKEN_DAYS', 'CORS_ORIGINS',
        'FRONTEND_BASE_URL', 'STORAGE_ROOT', 'PUBLIC_ASSET_BASE_URL',
        'INSTITUTE_NAME', 'INSTITUTE_ADDRESS', 'DEFAULT_CURRENCY', 'LOG_LEVEL'
    )
    foreach ($name in $names) {
        Remove-Item "Env:$name" -ErrorAction SilentlyContinue
    }
}

function Write-InstallLog([string]$message) {
    Write-Host $message
    if ($script:installLogPath) {
        Add-Content -LiteralPath $script:installLogPath -Value ("{0:o} {1}" -f [DateTime]::Now, $message)
    }
}

function Test-LoopbackPortAvailable([int]$port) {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $port)
    try {
        $listener.Start()
        return $true
    }
    catch [System.Net.Sockets.SocketException] {
        return $false
    }
    finally {
        $listener.Stop()
    }
}

function Get-FreeLoopbackPort {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 0)
    try {
        $listener.Start()
        return [int]$listener.LocalEndpoint.Port
    }
    finally {
        $listener.Stop()
    }
}

function Write-ApplicationSettings([string]$path, [System.Collections.IDictionary]$updates) {
    $lines = New-Object 'System.Collections.Generic.List[string]'
    $written = @{}
    if (Test-Path -LiteralPath $path) {
        foreach ($line in [System.IO.File]::ReadAllLines($path)) {
            $separator = $line.IndexOf('=')
            if ($separator -gt 0) {
                $key = $line.Substring(0, $separator)
                if ($updates.Contains($key)) {
                    if (-not $written.ContainsKey($key)) {
                        $lines.Add("$key=$($updates[$key])")
                        $written[$key] = $true
                    }
                    continue
                }
            }
            $lines.Add($line)
        }
    }
    foreach ($key in $updates.Keys) {
        if (-not $written.ContainsKey($key)) {
            $lines.Add("$key=$($updates[$key])")
        }
    }
    [System.IO.File]::WriteAllLines($path, $lines.ToArray(), (New-Object System.Text.UTF8Encoding($false)))
}

try {
    if (-not $env:LOCALAPPDATA) {
        throw 'The current Windows user profile does not have a LOCALAPPDATA folder.'
    }

    $pythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
    if (-not $pythonCommand) {
        throw 'Python 3.12 or newer is required. Install Python and run this installer again.'
    }
    $versionText = & $pythonCommand.Source --version 2>&1
    if ($LASTEXITCODE -ne 0 -or $versionText -notmatch 'Python\s+(\d+)\.(\d+)') {
        throw 'Could not determine the installed Python version.'
    }
    $pythonMajor = [int]$Matches[1]
    $pythonMinor = [int]$Matches[2]
    if ($pythonMajor -ne 3 -or $pythonMinor -lt 12) {
        throw "Python 3.12 or newer is required; found '$versionText'."
    }

    $temporaryRoot = Join-Path $env:TEMP ('CRAC-Install-' + [Guid]::NewGuid().ToString('N'))
    $installRoot = Join-Path $env:LOCALAPPDATA 'CRAC COMPUTER'
    New-Item -ItemType Directory -Path $temporaryRoot, $installRoot -Force | Out-Null
    $script:installLogPath = Join-Path $installRoot 'data\logs\installer.log'
    New-Item -ItemType Directory -Path (Split-Path -Parent $script:installLogPath) -Force | Out-Null
    try {
        $payloadPath = Join-Path $PSScriptRoot 'payload.zip'
        if (-not (Test-Path -LiteralPath $payloadPath)) {
            throw 'The installer payload is missing.'
        }
        Expand-Archive -LiteralPath $payloadPath -DestinationPath $temporaryRoot
        Write-InstallLog 'Installer files extracted.'

        $oldStopScript = Join-Path $installRoot 'Stop-CRAC.ps1'
        if (Test-Path -LiteralPath $oldStopScript) {
            & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $oldStopScript
        }

        foreach ($relativePath in @('backend\app', 'backend\migrations', 'frontend')) {
            $destination = Join-Path $installRoot $relativePath
            if (Test-Path -LiteralPath $destination) {
                Remove-Item -LiteralPath $destination -Recurse -Force
            }
        }

        Copy-Item (Join-Path $temporaryRoot 'backend') $installRoot -Recurse -Force
        Copy-Item (Join-Path $temporaryRoot 'frontend') $installRoot -Recurse -Force
        foreach ($file in @('local_server.py', 'Start-CRAC.ps1', 'Stop-CRAC.ps1', 'Bootstrap-Admin.ps1')) {
            Copy-Item (Join-Path $temporaryRoot $file) $installRoot -Force
        }

        $dataRoot = Join-Path $installRoot 'data'
        $logsRoot = Join-Path $dataRoot 'logs'
        $storageRoot = Join-Path $dataRoot 'static'
        New-Item -ItemType Directory -Path $logsRoot, $storageRoot -Force | Out-Null
        $script:installLogPath = Join-Path $logsRoot 'installer.log'

        $portsPath = Join-Path $dataRoot 'local-ports.json'
        $apiPort = 0
        $frontendPort = 0
        if (Test-Path -LiteralPath $portsPath) {
            $savedPorts = Get-Content -LiteralPath $portsPath -Raw | ConvertFrom-Json
            $savedApiPort = 0
            $savedFrontendPort = 0
            if ([int]::TryParse([string]$savedPorts.apiPort, [ref]$savedApiPort) -and
                [int]::TryParse([string]$savedPorts.frontendPort, [ref]$savedFrontendPort) -and
                $savedApiPort -ne $savedFrontendPort -and
                (Test-LoopbackPortAvailable $savedApiPort) -and
                (Test-LoopbackPortAvailable $savedFrontendPort)) {
                $apiPort = $savedApiPort
                $frontendPort = $savedFrontendPort
            }
        }
        if ($apiPort -eq 0) {
            $apiPort = Get-FreeLoopbackPort
            do {
                $frontendPort = Get-FreeLoopbackPort
            } while ($frontendPort -eq $apiPort)
        }
        $portSettings = [ordered]@{ apiPort = $apiPort; frontendPort = $frontendPort } | ConvertTo-Json -Compress
        [System.IO.File]::WriteAllText($portsPath, $portSettings, (New-Object System.Text.UTF8Encoding($false)))

        $envFile = Join-Path $installRoot '.env'
        if (-not (Test-Path -LiteralPath $envFile)) {
            $random = New-Object byte[] 48
            $generator = [System.Security.Cryptography.RandomNumberGenerator]::Create()
            try {
                $generator.GetBytes($random)
            }
            finally {
                $generator.Dispose()
            }
            $secret = [Convert]::ToBase64String($random)
            $databasePath = (Join-Path $dataRoot 'crac_computer.db').Replace('\', '/')
            $storagePath = $storageRoot.Replace('\', '/')
            $settings = @(
                'APP_ENV=development',
                'API_HOST=127.0.0.1',
                "API_PORT=$apiPort",
                "DATABASE_URL=sqlite:///$databasePath",
                "SECRET_KEY=$secret",
                'JWT_ACCESS_TOKEN_MINUTES=15',
                'JWT_REFRESH_TOKEN_DAYS=7',
                "CORS_ORIGINS=http://127.0.0.1:$frontendPort,http://localhost:$frontendPort",
                "FRONTEND_BASE_URL=http://127.0.0.1:$frontendPort",
                "STORAGE_ROOT=$storagePath",
                "PUBLIC_ASSET_BASE_URL=http://127.0.0.1:$apiPort/static",
                'INSTITUTE_NAME=CRAC COMPUTER',
                'INSTITUTE_ADDRESS=Agarapada, Bhadrak – 756115, Odisha, India',
                'DEFAULT_CURRENCY=INR',
                'LOG_LEVEL=INFO'
            )
            [System.IO.File]::WriteAllLines(
                $envFile,
                $settings,
                (New-Object System.Text.UTF8Encoding($false))
            )
        }
        $frontendUrl = "http://127.0.0.1:$frontendPort"
        Write-ApplicationSettings $envFile @{
            API_HOST = '127.0.0.1'
            API_PORT = "$apiPort"
            CORS_ORIGINS = "http://127.0.0.1:$frontendPort,http://localhost:$frontendPort"
            FRONTEND_BASE_URL = $frontendUrl
            PUBLIC_ASSET_BASE_URL = "http://127.0.0.1:$apiPort/static"
        }
        Write-InstallLog "Selected loopback ports: API $apiPort, website $frontendPort."

        $runtimeRoot = Join-Path $installRoot 'runtime'
        $venvPython = Join-Path $runtimeRoot 'venv\Scripts\python.exe'
        New-Item -ItemType Directory -Path $runtimeRoot -Force | Out-Null
        if (Test-Path -LiteralPath $venvPython) {
            & $venvPython --version *> $null
            if ($LASTEXITCODE -ne 0) {
                Remove-Item -LiteralPath (Join-Path $runtimeRoot 'venv') -Recurse -Force
            }
        }
        if (-not (Test-Path -LiteralPath $venvPython)) {
            & $pythonCommand.Source -m venv (Join-Path $runtimeRoot 'venv')
            if ($LASTEXITCODE -ne 0) {
                throw 'Could not create the local Python environment.'
            }
        }

        Clear-AppEnvironment
        & $venvPython -m pip install --disable-pip-version-check -r (Join-Path $installRoot 'backend\requirements-sqlalchemy.txt')
        if ($LASTEXITCODE -ne 0) {
            throw 'Backend package installation failed. Check your internet connection and rerun the installer.'
        }
        Write-InstallLog 'Backend packages are ready.'

        Push-Location (Join-Path $installRoot 'backend')
        try {
            & $venvPython -m alembic upgrade head
            if ($LASTEXITCODE -ne 0) {
                throw 'Database migrations failed; the existing user data was left in place.'
            }
        }
        finally {
            Pop-Location
        }
        Write-InstallLog 'Database migrations completed.'

        $shell = New-Object -ComObject WScript.Shell
        $programs = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\CRAC COMPUTER'
        New-Item -ItemType Directory -Path $programs -Force | Out-Null
        $desktop = [Environment]::GetFolderPath('Desktop')
        foreach ($shortcutPath in @(
            (Join-Path $programs 'CRAC COMPUTER.lnk'),
            (Join-Path $desktop 'CRAC COMPUTER.lnk')
        )) {
            $shortcut = $shell.CreateShortcut($shortcutPath)
            $shortcut.TargetPath = Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
            $shortcut.Arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + (Join-Path $installRoot 'Start-CRAC.ps1') + '"'
            $shortcut.WorkingDirectory = $installRoot
            $shortcut.Description = 'Start CRAC COMPUTER locally'
            $shortcut.Save()
        }
        $bootstrap = $shell.CreateShortcut((Join-Path $programs 'Create administrator account.lnk'))
        $bootstrap.TargetPath = Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
        $bootstrap.Arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + (Join-Path $installRoot 'Bootstrap-Admin.ps1') + '"'
        $bootstrap.WorkingDirectory = $installRoot
        $bootstrap.Description = 'Create the initial CRAC COMPUTER super-admin account'
        $bootstrap.Save()

        Write-InstallLog "CRAC COMPUTER was installed at $installRoot."
        Write-InstallLog 'Use "Create administrator account" from the Start Menu before the first login.'
        & (Join-Path $installRoot 'Start-CRAC.ps1')
        Write-InstallLog "Website opened at $frontendUrl."
    }
    finally {
        if (Test-Path -LiteralPath $temporaryRoot) {
            Remove-Item -LiteralPath $temporaryRoot -Recurse -Force
        }
    }
}
catch {
    $message = $_.Exception.Message
    [Console]::Error.WriteLine($message)
    if ($script:installLogPath) {
        Add-Content -LiteralPath $script:installLogPath -Value ("{0:o} ERROR {1}" -f [DateTime]::Now, $message)
    }
    Add-Type -AssemblyName System.Windows.Forms
    [void][System.Windows.Forms.MessageBox]::Show(
        "$message`n`nSee the setup log at: $script:installLogPath",
        'CRAC COMPUTER setup failed',
        [System.Windows.Forms.MessageBoxButtons]::OK,
        [System.Windows.Forms.MessageBoxIcon]::Error
    )
    throw
}
