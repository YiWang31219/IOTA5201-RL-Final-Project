# Phase 8 Pilot Experiment Report

Run date: 2026-11-28 (Asia/Seoul)

## Configuration

The Pilot used one learned-policy seed (`0`), 10,000 transitions per method, 10 complete updates, five rollout environments, horizon 200, the formal 128-unit two-layer recurrent networks, and 15 PPO epochs. Evaluation used five independent validation traces, seeds 82000–82004. Final test traces were not opened.

Both learned runs were deliberately interrupted after update 1 at step 1,000. Their checkpoints were loaded for evaluation and then resumed to step 10,000. This validates the real interruption path rather than only a unit-test simulation.

## Training behavior

| Method | First rollout reward | Last rollout reward | Linear reward slope/update | Step-1k validation cost | Step-10k validation cost | Cost change |
|---|---:|---:|---:|---:|---:|---:|
| HAPPO | -137.532 | -90.276 | +4.342 | 1087.028 | 772.473 | -314.555 (-28.94%) |
| PaperPPO | -124.434 | -93.861 | +4.413 | 989.330 | 727.524 | -261.806 (-26.46%) |

Every update had a finite, nonzero actor parameter delta. Both reward curves were noisy: rewards worsened substantially on several intermediate rollouts before improving at update 10. The validation cost improvement and positive fitted reward slopes show that training is active, but 10,000 transitions are not evidence of convergence.

The single Pilot seed has PaperPPO below HAPPO at step 10,000. This is not evidence that PaperPPO is better: HAPPO's benefit may require longer training, and no cross-seed uncertainty exists at Pilot scale.

## Final Pilot validation metrics

| Domain | Method | Average system cost/period | Bullwhip CV |
|---|---|---:|---:|
| Merton | HAPPO | 772.473 | 0.283829 |
| Merton | PaperPPO | 727.524 | 0.272458 |
| Merton | Base stock | 123.121 | 0.854275 |
| Poisson | HAPPO | 609.317 | 0.267235 |
| Poisson | PaperPPO | 518.923 | 0.252979 |
| Poisson | Base stock | 169.005 | 0.557308 |

The Poisson runs prove that frozen Merton-trained policies and extension configurations execute correctly. They are not formal OOD results. Base-stock retains the same `z=8`/warm-up limitations described in the Smoke report.

All three methods used the same five trace hashes in each domain. `results/pilot/pilot_summary.json` records the hashes and passed finite/action/output checks.

## Runtime and resource measurements

| Method | Pipeline training time | Monitored wall time | Throughput | Process CPU time | Average total CPU capacity | Peak working set |
|---|---:|---:|---:|---:|---:|---:|
| HAPPO | 148.142 s | 156.248 s | 67.503 transitions/s | 585.344 s | 46.83% | 453.3 MiB |
| PaperPPO | 144.409 s | 152.582 s | 69.248 transitions/s | 573.984 s | 47.02% | 416.5 MiB |

The machine has 8 logical CPU threads. No CUDA device exists, so GPU utilization and VRAM are unavailable. Training is CPU-bound but does not use all logical capacity continuously. Running multiple formal jobs concurrently would create contention and reduce the value of these estimates; sequential runs are recommended.

Final checkpoint sizes are 17,136,522 bytes (HAPPO) and 17,072,021 bytes (PaperPPO). Saving all 10 Pilot checkpoints consumed 171,365,218 and 170,720,214 bytes respectively. Total retained Pilot results occupy 344,688,109 bytes; logs occupy 7,731 bytes. D: retained approximately 158.55 GB free after the Pilot, while C: remained critically low at approximately 1.13 GB free.

## Commands actually used

Controlled interruption:

```powershell
& .\scripts\run_monitored.ps1 `
  -Python 'python' `
  -Config 'configs\pilot\happo.json' `
  -LogDirectory 'logs\pilot\happo_interrupt' `
  -StopAfterUpdates 1
```

Resume:

```powershell
& .\scripts\run_monitored.ps1 `
  -Python 'python' `
  -Config 'configs\pilot\happo.json' `
  -LogDirectory 'logs\pilot\happo_resume' `
  -Resume
```

Equivalent commands were run with `configs/pilot/paper_ppo.json`. Evaluations used `scripts/evaluate.py --split validation` and explicit step-1,000 or step-10,000 model directories.

## Interpretation boundary

Pilot curves and validation metrics are diagnostic only. They must not be included in the formal result table, compared numerically to the paper targets as reproduction outcomes, or used to choose favorable training seeds.
