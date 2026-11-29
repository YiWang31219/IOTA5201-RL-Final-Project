# Full Experiment Resource Plan

Decision date: 2026-11-28 (Asia/Seoul)

## Evidence base

The plan uses the retained 10,000-transition Pilot measurements:

- HAPPO: 67.503 transitions/s, 453.3 MiB peak working set;
- PaperPPO: 69.248 transitions/s, 416.5 MiB peak working set;
- CPU-only Windows host, 8 logical threads, no CUDA;
- final model/checkpoint: approximately 17.1 MB.

Linear timing is an estimate, not a measured Full runtime. Environment and update dimensions remain constant with training duration, so linear extrapolation is reasonable for planning but not guaranteed.

## Frozen resource-aware design

The Phase 3 plan permits a three-seed fallback if benchmarking shows five seeds infeasible before final outcomes are viewed. That condition is met: five seeds for two methods at the repository's 3M cap would require approximately 121.90 sequential CPU hours. The formal learned-policy seed set is therefore frozen to `[0,1,2]` before any final test evaluation.

Training uses a staged, method-symmetric budget:

1. Train HAPPO and PaperPPO for every seed to 1,000,000 transitions.
2. Save checkpoints every 100,000 transitions.
3. Evaluate all checkpoints only on the frozen independent Merton validation set.
4. If either method's across-seed mean validation cost improves by at least 2% from its best checkpoint at or before 500k to its best checkpoint after 500k, extend all six learned runs—not only that method—to the 3,000,000-transition cap.
5. Select each run's checkpoint by minimum validation average system cost. Never inspect official Merton or Poisson test outcomes for selection.

This rule prevents asymmetric continuation based on which method appears favorable. The 1M stage is mandatory; 3M is the fixed maximum. The rule and seed fallback are frozen before Full results.

## Time estimates

| Scope | Estimated sequential CPU training time |
|---|---:|
| One HAPPO run, 1M | 4.12 h |
| One PaperPPO run, 1M | 4.01 h |
| Six runs (3 seeds × 2 methods), 1M stage | 24.38 h |
| One HAPPO run, 3M cap | 12.35 h |
| One PaperPPO run, 3M cap | 12.03 h |
| Six runs, 3M cap | 73.14 h |
| Original five-seed design, 3M cap | 121.90 h |

Run one training process at a time on this laptop. Parallel CPU jobs are not recommended because each process already consumes about 47% of total logical CPU capacity and would invalidate the throughput estimate. Evaluation is inexpensive relative to training: five validation traces took roughly 3.6–3.9 seconds per learned checkpoint.

## Memory and storage

- Reserve at least 1 GiB RAM per process; measured peak was below 0.5 GiB, but the margin covers Python, checkpoint serialization, and host variability.
- Keep all outputs on D:. C: has only about 1.13 GB free.
- At 100k checkpoint spacing, a 3M run retains 30 checkpoints. Six runs require approximately 2.87 GiB for learned checkpoints.
- Allow 5 GiB total for checkpoints, raw validation trajectories, logs, aggregated results, and safety margin.
- No VRAM is required or available. `device=cpu` is mandatory on the current host.

## Formal commands

Before execution, create frozen Full configs for each method/seed with:

- `mode=full`;
- `training_steps=1000000` for stage 1;
- `checkpoint_interval_updates=100` (100k transitions);
- `device=cpu`;
- distinct experiment IDs and D:-backed result/checkpoint roots.

Matrix dry run:

```powershell
$env:PYTHONNOUSERSITE='1'
$env:PYTHONDONTWRITEBYTECODE='1'
conda run -n iota5201-rl python scripts\run_reproduction.py `
  --template configs\pipeline\reproduction_stage1_full_template.json `
  --seeds 0,1,2 `
  --methods happo,paper_ppo
```

Actual execution requires the later authorized Full phase and explicit `--execute`. Extension evaluation must reuse selected frozen Merton checkpoints and use `scripts/run_extension.py`; it must not retrain on Poisson demand.

## Remaining pre-Full tasks

- Generate and freeze independent base-stock warm-up histories.
- Select the formal base-stock `z` using validation only and retain the labelled paper-reference `z=8` separately.
- Implement/verify the across-seed validation continuation rule around the existing pipeline before Full execution.
- Freeze validation trace count and hashes in `docs/experiment_manifest.md`.
- Do not open official final test metrics until all selection decisions are complete.

No Full Experiment was started in Phase 8.
