param(
    [Parameter(Mandatory=$true)][string]$Python,
    [Parameter(Mandatory=$true)][string]$Config,
    [Parameter(Mandatory=$true)][string]$LogDirectory,
    [switch]$Resume,
    [int]$StopAfterUpdates = 0
)

$ErrorActionPreference = 'Stop'
$resolvedLog = [System.IO.Path]::GetFullPath($LogDirectory)
New-Item -ItemType Directory -Path $resolvedLog -Force | Out-Null
$stdout = Join-Path $resolvedLog 'stdout.log'
$stderr = Join-Path $resolvedLog 'stderr.log'
$arguments = @('scripts/train.py', '--config', $Config)
if ($Resume) { $arguments += '--resume'; $arguments += '--no-skip-completed' }
if ($StopAfterUpdates -gt 0) {
    $arguments += '--stop-after-updates'
    $arguments += $StopAfterUpdates.ToString()
}

$timer = [System.Diagnostics.Stopwatch]::StartNew()
$process = Start-Process -FilePath $Python -ArgumentList $arguments -PassThru `
    -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr
$peakWorkingSet = 0L
$peakPrivate = 0L
$samples = 0
while (-not $process.HasExited) {
    $process.Refresh()
    $peakWorkingSet = [Math]::Max($peakWorkingSet, $process.WorkingSet64)
    $peakPrivate = [Math]::Max($peakPrivate, $process.PrivateMemorySize64)
    $samples += 1
    Start-Sleep -Milliseconds 500
}
$process.WaitForExit()
$process.Refresh()
$timer.Stop()
$peakWorkingSet = [Math]::Max($peakWorkingSet, $process.PeakWorkingSet64)
$peakPrivate = [Math]::Max($peakPrivate, $process.PeakPagedMemorySize64)
$logicalProcessors = [Environment]::ProcessorCount
$cpuCapacityPercent = if ($timer.Elapsed.TotalSeconds -gt 0) {
    100.0 * $process.TotalProcessorTime.TotalSeconds / ($timer.Elapsed.TotalSeconds * $logicalProcessors)
} else { 0.0 }
$record = [ordered]@{
    command = @($Python) + $arguments
    started_at_local = (Get-Date).Add(-$timer.Elapsed).ToString('o')
    ended_at_local = (Get-Date).ToString('o')
    wall_seconds = $timer.Elapsed.TotalSeconds
    process_cpu_seconds = $process.TotalProcessorTime.TotalSeconds
    average_total_cpu_capacity_percent = $cpuCapacityPercent
    logical_processors = $logicalProcessors
    peak_working_set_bytes = $peakWorkingSet
    peak_private_or_paged_bytes = $peakPrivate
    sample_count = $samples
    exit_code = $process.ExitCode
    cuda_monitored = $false
    cuda_note = 'No NVIDIA/CUDA device is available on this host.'
}
$record | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $resolvedLog 'resource_usage.json') -Encoding UTF8
if ($process.ExitCode -ne 0) {
    throw "Training process exited with code $($process.ExitCode). See $stderr"
}
