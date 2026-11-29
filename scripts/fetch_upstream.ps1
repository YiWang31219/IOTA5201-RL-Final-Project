[CmdletBinding()]
param(
    [string]$Destination = "upstream/original_repository"
)

$ErrorActionPreference = "Stop"
$repositoryUrl = "https://github.com/xiaotianliu01/Multi-Agent-Deep-Reinforcement-Learning-on-Multi-Echelon-Inventory-Management.git"
$commit = "a7e5a3e83e21565a5799483bc534e39635ec65dd"
$projectRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot ".."))
$target = [System.IO.Path]::GetFullPath((Join-Path $projectRoot $Destination))

if (-not $target.StartsWith($projectRoot + [System.IO.Path]::DirectorySeparatorChar)) {
    throw "Destination must remain inside the project: $target"
}

if (Test-Path -LiteralPath (Join-Path $target ".git")) {
    $safeTarget = $target.Replace("\", "/")
    $actual = git -c "safe.directory=$safeTarget" -C $target rev-parse HEAD
    if ($actual -ne $commit) {
        throw "Existing upstream checkout is at $actual; expected $commit. It was not modified."
    }
    if (git -c "safe.directory=$safeTarget" -C $target status --porcelain) {
        throw "Existing upstream checkout has local changes. It was not modified."
    }
    Write-Host "Pinned upstream checkout already present: $target"
    exit 0
}

if ((Test-Path -LiteralPath $target) -and (Get-ChildItem -LiteralPath $target -Force)) {
    throw "Destination exists and is not an upstream Git checkout: $target"
}

New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force | Out-Null
git clone $repositoryUrl $target
git -c "safe.directory=$($target.Replace('\', '/'))" -C $target checkout --detach $commit

$actual = git -c "safe.directory=$($target.Replace('\', '/'))" -C $target rev-parse HEAD
if ($actual -ne $commit) {
    throw "Pinned checkout verification failed: $actual"
}
Write-Host "Fetched official upstream commit $commit to $target"

