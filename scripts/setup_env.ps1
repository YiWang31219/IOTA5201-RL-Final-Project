[CmdletBinding()]
param(
    [string]$CondaExe = "conda",
    [switch]$UseOfflinePythonCache,
    [switch]$BypassBrokenProxy
)

$ErrorActionPreference = "Stop"
$envName = "iota5201-rl"
$rootDir = Split-Path -Parent $PSScriptRoot

# Keep the environment independent of %APPDATA% Python packages.
$env:PYTHONNOUSERSITE = "1"
$env:PYTHONDONTWRITEBYTECODE = "1"

if ($BypassBrokenProxy) {
    # Process-local workaround for this host's stale proxy. It does not edit
    # the user's Conda or Windows proxy configuration.
    $env:NO_PROXY = "*"
}

if (-not (Get-Command $CondaExe -ErrorAction SilentlyContinue)) {
    throw "Conda executable was not found: $CondaExe"
}

$envList = & $CondaExe env list --json | ConvertFrom-Json
$exists = $envList.envs | Where-Object { $_ -match "[\\/]iota5201-rl$" }

if (-not $exists) {
    if ($UseOfflinePythonCache) {
        & $CondaExe create -n $envName --offline python=3.9.7 pip=21.2.4 -y
    }
    else {
        & $CondaExe create -n $envName python=3.9.7 pip=21.2.4 -y
    }
}
else {
    Write-Host "Reusing existing Conda environment: $envName"
}

$envList = & $CondaExe env list --json | ConvertFrom-Json
$envPath = $envList.envs | Where-Object { $_ -match "[\\/]iota5201-rl$" } | Select-Object -First 1
if (-not $envPath) {
    throw "Environment path was not found for: $envName"
}
$envPython = Join-Path $envPath "python.exe"
if (-not (Test-Path -LiteralPath $envPython)) {
    throw "Environment Python was not found: $envPython"
}

$pipArgs = @("-m", "pip", "install", "--isolated", "--no-cache-dir")
if ($BypassBrokenProxy) {
    $pipArgs += "--proxy="
}
$pipArgs += @("-r", (Join-Path $rootDir "requirements.txt"))
& $envPython @pipArgs

$outputPath = Join-Path $rootDir "work\environment_checks\environment_check.json"
& $envPython (Join-Path $rootDir "scripts\check_environment.py") --output $outputPath
