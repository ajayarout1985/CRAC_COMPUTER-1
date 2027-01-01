$installRoot = Join-Path $env:LOCALAPPDATA 'CRAC COMPUTER'
$dataDirectory = Join-Path $installRoot 'data'

foreach ($name in @('backend', 'frontend')) {
    $pidPath = Join-Path $dataDirectory "$name.pid"
    if (-not (Test-Path -LiteralPath $pidPath)) {
        continue
    }

    $processId = 0
    if ([int]::TryParse((Get-Content -LiteralPath $pidPath -Raw), [ref]$processId)) {
        $process = Get-CimInstance Win32_Process -Filter "ProcessId = $processId" -ErrorAction SilentlyContinue
        $isManagedService = $false
        if ($process -and $process.CommandLine) {
            if ($name -eq 'backend') {
                $isManagedService = $process.CommandLine -match '-m\s+uvicorn\s+app\.main:app'
            }
            else {
                $isManagedService = $process.CommandLine -match 'local_server\.py'
            }
        }
        if ($process -and $process.ExecutablePath -and
            $process.ExecutablePath.StartsWith($installRoot, [StringComparison]::OrdinalIgnoreCase) -and
            $isManagedService) {
            Stop-Process -Id $processId -ErrorAction SilentlyContinue
        }
    }
    Remove-Item -LiteralPath $pidPath -Force -ErrorAction SilentlyContinue
}
