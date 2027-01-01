param(
    [switch]$RestoreFrontendDependencies
)

$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$frontendRoot = Join-Path $repoRoot 'frontend'
$outputRoot = Join-Path $PSScriptRoot 'dist'
$buildRoot = Join-Path $PSScriptRoot 'build'
$stageRoot = Join-Path $buildRoot ([Guid]::NewGuid().ToString('N'))
$iexpress = Join-Path $env:WINDIR 'System32\iexpress.exe'

if (-not (Test-Path -LiteralPath $iexpress)) {
    throw "Windows IExpress was not found at '$iexpress'."
}

$npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
if (-not $npm) {
    $npm = Get-Command npm -ErrorAction SilentlyContinue
}
if (-not $npm) {
    throw 'Node.js and npm are required to build the installer.'
}

New-Item -ItemType Directory -Path $buildRoot, $outputRoot -Force | Out-Null
New-Item -ItemType Directory -Path $stageRoot -Force | Out-Null

try {
    if ($RestoreFrontendDependencies -or -not (Test-Path -LiteralPath (Join-Path $frontendRoot 'node_modules'))) {
        Push-Location $frontendRoot
        try {
            & $npm.Source ci
            if ($LASTEXITCODE -ne 0) {
                throw "npm ci failed with exit code $LASTEXITCODE."
            }
        }
        finally {
            Pop-Location
        }
    }

    Push-Location $frontendRoot
    try {
        & $npm.Source run build -- --configuration production
        if ($LASTEXITCODE -ne 0) {
            throw "The Angular production build failed with exit code $LASTEXITCODE."
        }
    }
    finally {
        Pop-Location
    }

    $builtFrontend = Join-Path $frontendRoot 'dist\frontend\browser'
    if (-not (Test-Path -LiteralPath (Join-Path $builtFrontend 'index.html'))) {
        throw "The expected Angular output was not found at '$builtFrontend'."
    }

    $stageBackend = Join-Path $stageRoot 'backend'
    New-Item -ItemType Directory -Path $stageBackend -Force | Out-Null
    Copy-Item (Join-Path $repoRoot 'backend\app') $stageBackend -Recurse
    Copy-Item (Join-Path $repoRoot 'backend\migrations') $stageBackend -Recurse
    Copy-Item (Join-Path $repoRoot 'backend\alembic.ini') $stageBackend
    Copy-Item (Join-Path $repoRoot 'backend\requirements-sqlalchemy.txt') $stageBackend
    $stageFrontend = Join-Path $stageRoot 'frontend\browser'
    New-Item -ItemType Directory -Path $stageFrontend -Force | Out-Null
    Copy-Item (Join-Path $builtFrontend '*') $stageFrontend -Recurse -Force

    foreach ($file in @(
        'local_server.py',
        'Install-Local.ps1',
        'Start-CRAC.ps1',
        'Stop-CRAC.ps1',
        'Bootstrap-Admin.ps1'
    )) {
        Copy-Item (Join-Path $PSScriptRoot $file) $stageRoot
    }

    $payload = Join-Path $buildRoot 'payload.zip'
    if (Test-Path -LiteralPath $payload) {
        Remove-Item -LiteralPath $payload -Force
    }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::CreateFromDirectory(
        $stageRoot,
        $payload,
        [System.IO.Compression.CompressionLevel]::Optimal,
        $false
    )

    $setupScript = Join-Path $PSScriptRoot 'Install-Local.ps1'
    Copy-Item $setupScript $buildRoot -Force
    $sedPath = Join-Path $buildRoot 'CRACComputerSetup.sed'
    $targetExe = Join-Path $outputRoot 'CRACComputerSetup.exe'
    $sed = @"
[Version]
Class=IEXPRESS
SEDVersion=3
[Options]
PackagePurpose=InstallApp
ShowInstallProgramWindow=1
HideExtractAnimation=1
UseLongFileName=1
InsideCompressed=1
CAB_FixedSize=0
CAB_ResvCodeSigning=0
RebootMode=N
InstallPrompt=
DisplayLicense=
FinishMessage=
TargetName="$targetExe"
FriendlyName=CRAC COMPUTER Local Installer
AppLaunched=powershell.exe -NoProfile -ExecutionPolicy Bypass -File Install-Local.ps1
PostInstallCmd=<None>
AdminQuietInstCmd=
UserQuietInstCmd=
SourceFiles=SourceFiles
[SourceFiles]
SourceFiles0="$buildRoot"
[SourceFiles0]
%FILE0%=
%FILE1%=
[Strings]
FILE0="payload.zip"
FILE1="Install-Local.ps1"
"@
    Set-Content -LiteralPath $sedPath -Value $sed -Encoding ASCII

    $process = Start-Process -FilePath $iexpress -ArgumentList @('/N', '/Q', $sedPath) -Wait -PassThru
    if ($process.ExitCode -ne 0) {
        throw "IExpress failed with exit code $($process.ExitCode)."
    }
    if (-not (Test-Path -LiteralPath $targetExe)) {
        throw 'IExpress completed without creating the setup executable.'
    }

    Write-Host "Created installer: $targetExe"
}
finally {
    if (Test-Path -LiteralPath $stageRoot) {
        Remove-Item -LiteralPath $stageRoot -Recurse -Force
    }
}
