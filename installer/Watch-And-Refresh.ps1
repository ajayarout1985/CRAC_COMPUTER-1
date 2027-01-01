param(
    [switch]$RestoreFrontendDependencies,
    [int]$DebounceSeconds = 2
)

$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$state = [hashtable]::Synchronized(@{
    LastChange = [DateTime]::MinValue
    LastPath = ''
})
$watchers = New-Object System.Collections.Generic.List[System.IO.FileSystemWatcher]
$subscriptions = New-Object System.Collections.Generic.List[string]

function Add-RefreshWatcher([string]$path, [bool]$recursive, [string]$filter, [scriptblock]$accept) {
    $watcher = New-Object System.IO.FileSystemWatcher
    $watcher.Path = $path
    $watcher.Filter = $filter
    $watcher.IncludeSubdirectories = $recursive
    $watcher.NotifyFilter = [IO.NotifyFilters]::FileName -bor [IO.NotifyFilters]::LastWrite -bor [IO.NotifyFilters]::DirectoryName
    $watcher.EnableRaisingEvents = $true
    $watchers.Add($watcher)

    foreach ($eventName in @('Changed', 'Created', 'Deleted', 'Renamed')) {
        $sourceIdentifier = 'CRACInstaller-' + [Guid]::NewGuid().ToString('N')
        Register-ObjectEvent -InputObject $watcher -EventName $eventName `
            -SourceIdentifier $sourceIdentifier -MessageData @{ SharedState = $state; Accept = $accept } -Action {
                $message = $Event.MessageData
                $eventPath = $Event.SourceEventArgs.FullPath
                if (& $message.Accept $eventPath) {
                    $message.SharedState.LastPath = $eventPath
                    $message.SharedState.LastChange = [DateTime]::UtcNow
                }
            } | Out-Null
        $subscriptions.Add($sourceIdentifier)
    }
}

$alwaysAccept = { param($path) $true }
$jsonAtRoot = {
    param($path)
    [IO.Path]::GetExtension($path) -eq '.json'
}
$backendConfig = {
    param($path)
    [IO.Path]::GetFileName($path) -in @('alembic.ini', 'requirements-sqlalchemy.txt', 'pyproject.toml')
}
$installerScripts = {
    param($path)
    [IO.Path]::GetExtension($path) -in @('.ps1', '.py', '.md')
}

Add-RefreshWatcher (Join-Path $repoRoot 'frontend\src') $true '*' $alwaysAccept
Add-RefreshWatcher (Join-Path $repoRoot 'frontend\public') $true '*' $alwaysAccept
Add-RefreshWatcher (Join-Path $repoRoot 'frontend') $false '*.json' $jsonAtRoot
Add-RefreshWatcher (Join-Path $repoRoot 'backend\app') $true '*.py' $alwaysAccept
Add-RefreshWatcher (Join-Path $repoRoot 'backend\migrations') $true '*' $alwaysAccept
Add-RefreshWatcher (Join-Path $repoRoot 'backend') $false '*' $backendConfig
Add-RefreshWatcher $PSScriptRoot $false '*' $installerScripts

$buildArguments = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $PSScriptRoot 'Build-Installer.ps1'))
if ($RestoreFrontendDependencies) {
    $buildArguments += '-RestoreFrontendDependencies'
}

Write-Host 'Watching app and installer source files. Press Ctrl+C to stop.'
try {
    while ($true) {
        Start-Sleep -Milliseconds 300
        if ($state.LastChange -eq [DateTime]::MinValue) {
            continue
        }
        if (([DateTime]::UtcNow - $state.LastChange).TotalSeconds -lt $DebounceSeconds) {
            continue
        }

        $changedPath = $state.LastPath
        $state.LastChange = [DateTime]::MinValue
        Write-Host "Refreshing installer after change: $changedPath"
        $process = Start-Process -FilePath powershell.exe -ArgumentList $buildArguments -Wait -PassThru
        if ($process.ExitCode -ne 0) {
            Write-Warning "Installer refresh failed with exit code $($process.ExitCode). Further source changes will trigger another attempt."
        }
        else {
            Write-Host "Installer refreshed: $(Join-Path $PSScriptRoot 'dist\CRACComputerSetup.exe')"
        }
    }
}
finally {
    foreach ($subscription in $subscriptions) {
        Unregister-Event -SourceIdentifier $subscription -ErrorAction SilentlyContinue
    }
    foreach ($watcher in $watchers) {
        $watcher.Dispose()
    }
}
