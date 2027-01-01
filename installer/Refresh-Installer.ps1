param(
    [switch]$RestoreFrontendDependencies
)

$arguments = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $PSScriptRoot 'Build-Installer.ps1'))
if ($RestoreFrontendDependencies) {
    $arguments += '-RestoreFrontendDependencies'
}

$process = Start-Process -FilePath powershell.exe -ArgumentList $arguments -Wait -PassThru
if ($process.ExitCode -ne 0) {
    throw "Installer refresh failed with exit code $($process.ExitCode)."
}
