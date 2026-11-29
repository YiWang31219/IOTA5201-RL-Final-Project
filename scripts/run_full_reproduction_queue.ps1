[CmdletBinding()]
param(
    [string]$Python = 'python'
)

$ErrorActionPreference = 'Stop'
$project = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$queueRoot = Join-Path $project 'results\reproduction\full'
$logRoot = Join-Path $project 'logs\reproduction\full'
New-Item -ItemType Directory -Path $queueRoot,$logRoot -Force | Out-Null
$tasks = @()
foreach ($method in @('happo','paper_ppo')) {
    foreach ($seed in @(0,1,2)) {
        $config = if ($method -eq 'happo') { 'configs\reproduction\full_happo_1m.json' } else { 'configs\reproduction\full_paper_ppo_1m.json' }
        $tasks += [ordered]@{
            method=$method; seed=$seed; config=$config
            experiment_id="full_${method}_seed${seed}_train"
            status='not_run'; started_at=$null; ended_at=$null; exit_code=$null
        }
    }
}

function Save-Queue {
    param([array]$TaskList)
    $payload = [ordered]@{updated_at=(Get-Date).ToString('o'); tasks=$TaskList}
    $payload | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $queueRoot 'queue_status.json') -Encoding UTF8
}

Save-Queue $tasks
Set-Location $project
$env:PYTHONNOUSERSITE='1'
$env:PYTHONDONTWRITEBYTECODE='1'
for ($index=0; $index -lt $tasks.Count; $index++) {
    $task = $tasks[$index]
    $task.status='running'; $task.started_at=(Get-Date).ToString('o'); Save-Queue $tasks
    $arguments = @(
        'scripts/train.py', '--config', $task.config,
        '--experiment-id', $task.experiment_id,
        '--training-seed', $task.seed.ToString()
    )
    $stdout = Join-Path $logRoot ($task.experiment_id + '.stdout.log')
    $stderr = Join-Path $logRoot ($task.experiment_id + '.stderr.log')
    $process = Start-Process -FilePath $Python -ArgumentList $arguments -PassThru -Wait `
        -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr
    $task.exit_code=$process.ExitCode; $task.ended_at=(Get-Date).ToString('o')
    $task.status = if ($process.ExitCode -eq 0) { 'completed' } else { 'failed' }
    Save-Queue $tasks
    if ($process.ExitCode -ne 0) { break }
}
