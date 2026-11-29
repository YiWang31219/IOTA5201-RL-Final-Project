# Phase 8 Smoke Test Report

Run date: 2026-11-28 (Asia/Seoul)

## Scope

This Smoke Test exercised every selected method—HAPPO, paper-defined independent PPO, and non-stationary base stock—on both the Merton reproduction configuration and Poisson extension configuration. Learned methods used the paper/repository architecture (`M=3`, horizon 200, five rollout environments, 15 PPO epochs) for one 1,000-transition update at training seed 0. Evaluation used two independently generated validation traces, seeds 81000 and 81001. No official final test trace was used.

These are diagnostic results, not reproduction or extension conclusions.

## End-to-end coverage

The following chain completed for every method:

`environment initialization -> training/policy preparation -> checkpoint save -> checkpoint load -> validation evaluation -> metric calculation -> trajectory/result export`.

HAPPO was also rerun from a clean independent experiment directory with the same seed. Actor and critic tensors matched exactly for every agent, and the training CSV matched byte-for-byte.

## Training and resources

| Method | Transitions | Pipeline training seconds | Monitored wall seconds | Mean rollout reward | Actor update L2 | Peak working set | Average total CPU capacity |
|---|---:|---:|---:|---:|---:|---:|---:|
| HAPPO | 1,000 | 15.474 | 19.599 | -137.532 | 0.468501 | 450.7 MiB | 39.12% of 8 logical CPUs |
| PaperPPO | 1,000 | 14.602 | 18.194 | -124.434 | 0.441003 | 407.4 MiB | 40.94% of 8 logical CPUs |
| Base stock | 0 | 0.187 | not separately monitored | n/a | n/a | n/a | n/a |

CUDA was unavailable (`torch.cuda.is_available() == false`); GPU utilization and VRAM are therefore not applicable.

## Validation metrics

All values below are means over the same two validation traces within a demand domain.

| Demand domain | Method | Average system cost/period | Paper-primary bullwhip CV |
|---|---|---:|---:|
| Merton | HAPPO | 1196.3075 | 0.187044 |
| Merton | PaperPPO | 1203.9850 | 0.475301 |
| Merton | Base stock | 106.8600 | 0.853518 |
| Poisson | HAPPO | 1108.7400 | 0.167461 |
| Poisson | PaperPPO | 1352.1450 | 0.322209 |
| Poisson | Base stock | 174.5725 | 0.579321 |

One update is not enough for the learned policies to converge. The base-stock configuration uses paper-reference `z=8` without a frozen independent warm-up history. Neither ranking nor magnitude is a formal result.

## Automated integrity checks

`scripts/validate_smoke_results.py` produced `results/smoke_test/verification.json` with status `passed`.

- All stored numeric values were finite; no NaN or infinity was found.
- Every action was an integer in `[0,20]`.
- Twelve saved 200-period trajectories were replayed through the official transition logic.
- Replayed inventory, backlog, holding cost, backorder cost, other cost, and stage cost matched the saved values at every period.
- `raw_reward == -stage_cost` held for every agent-period.
- Merton trace hashes were identical across the three methods; Poisson hashes were also identical across methods.
- Actor update norms were finite and nonzero.
- The repeated HAPPO run produced exactly identical model tensors and curve data.
- Configuration, provenance, status, logs, curves, checkpoints, raw trajectories, trace metrics, summaries, and result records were present.

Smoke results occupy 52,149,734 bytes; captured Smoke logs occupy 3,757 bytes. Each learned final checkpoint is approximately 17.1 MB.

## Pipeline gaps found and fixed

No inventory-dynamics or algorithm-loss defect was found. Three auditability gaps in the Phase 7 pipeline were fixed before the retained runs:

1. The runner did not directly record whether actor parameters changed. Each update now records `actor_parameter_delta_l2` and rejects a non-finite norm.
2. There was no controlled interruption state. `--stop-after-updates N` now saves a complete checkpoint, records `interrupted`, and supports exact `--resume`.
3. Provenance omitted the actual command line and NumPy/PyTorch versions. Both are now saved in `provenance.json`.

The persistent Gym maintenance warning is expected and did not cause a failure.

## Retained artifacts

- `results/smoke_test/`: configurations, statuses, checkpoints, trajectories, metrics, `verification.json`, and `all_results.csv`;
- `logs/smoke_test/`: stdout, stderr, and resource samples;
- `configs/smoke/`: exact retained Smoke configurations.
