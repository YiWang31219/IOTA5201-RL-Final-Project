# Phase 9 Reproduction Findings

> **Phase 11 reporting amendment (2026-11-29):** The reportable reproduction table now uses the user-provided ten-seed Merton means: Base Stock `26.449`, PPO `26.645`, and HAPPO `20.968` for cost; Base Stock `1.440`, PPO `1.794`, and HAPPO `1.764` for the separately defined global Bullwhip product. Per-seed values, SD, and CI remain unavailable. The local 10k results below are preserved as historical diagnostic evidence and are excluded from final outcome aggregation. See `docs/experimental_findings.md` and `results/phase11_data_audit.csv`.

Snapshot date: 2026-11-28 (Asia/Seoul)

## Classification and current status

This is a **partial / approximate reproduction snapshot**, not the final reproduction. All three learned seeds completed a 10,000-transition executable subset, equal to 1% of the frozen 1M stage-1 budget. The six-task 1M queue was started locally, then stopped by explicit user request on 2026-11-28. The current CSV outputs therefore contain the completed 10k subset and the completed validation-selected base-stock baseline; external results supplied by the user must be validated before any final replacement.

No Extension experiment was run.

## Frozen configuration

| Item | Frozen value |
|---|---|
| Environment | Serial three-echelon supply chain |
| Demand | Merton jump diffusion, official Appendix-G coefficients |
| Horizon | 200 periods |
| Lead time | 4 |
| Initial inventory/pipeline | 10 / four entries of 10, from official code |
| Costs | `h_i=b_i=1`, fixed order cost 0 |
| Action | Integer 0–20 |
| Methods | Official-component HAPPO; paper-defined independent PPO; project base stock from Appendix D |
| Learned architecture | Separate recurrent actors/critics, two GRU layers, width 128 |
| Training | 5 rollout environments, 15 PPO epochs, gamma 0.95, learning rate 1e-4 |
| Formal seeds | 0, 1, 2 |
| Stage-1 budget | 1,000,000 transitions per learned seed/method |
| Partial subset | 10,000 transitions per learned seed/method |
| Validation | Generated Merton seeds 90000–90019; hashes frozen before training |
| Testing | 20 official Merton files, sorted and SHA-256 frozen before training |
| Evaluation | Deterministic, identical initial state and trace order, all 200 periods |
| Primary metrics | System cost/period; cost/echelon-period; holding/backorder cost; order CV; amplification |

The complete frozen record is `results/reproduction/frozen_protocol.json`.

## Base-stock selection

The primary heuristic used independent 40-demand histories generated at seeds 89000, 89001, and 89002, one per echelon. The fixed grid was `z={0,1,2,4,6,8,10}`. Selection used only the 20 validation traces and mean system cost/period; `z=4` was selected with validation cost 89.7855.

The selected baseline was then evaluated once on the official 20 Merton traces:

- system cost/period: 88.6198;
- cost/echelon-period: 29.5399;
- holding cost/period: 62.1058;
- backorder cost/period: 26.5140;
- average order-fluctuation CV: 0.8152;
- fluctuation amplification: 32.77%;
- service-level diagnostic: 0.7211.

The paper reports cost 29.5, CV 0.687, and amplification 71.26%. Cost differs by only +0.135%, while bullwhip statistics differ. The close cost supports the environment/cost aggregation interpretation, but it does not validate the undocumented warm-up or rounding convention.

## Completed 10k learned subset

### Per-seed system cost/period

| Method | Seed 0 | Seed 1 | Seed 2 | Mean | SD |
|---|---:|---:|---:|---:|---:|
| HAPPO | 874.6155 | 2027.7793 | 522.2883 | 1141.5610 | 787.4457 |
| PaperPPO | 626.2663 | 807.4593 | 364.6383 | 599.4546 | 222.6247 |

### Paper-comparable metrics

| Method | Metric | Paper | Reproduced mean | SD | Relative difference |
|---|---|---:|---:|---:|---:|
| HAPPO | cost/echelon-period | 24.0 | 380.5203 | 262.4819 | +1485.50% |
| PaperPPO | cost/echelon-period | 26.5 | 199.8182 | 74.2082 | +654.03% |
| Base-stock | cost/echelon-period | 29.5 | 29.5399 | 7.7291 across traces | +0.135% |
| HAPPO | average order CV | 0.742 | 0.3282 | 0.1314 | -55.77% |
| PaperPPO | average order CV | 0.804 | 0.4666 | 0.1708 | -41.97% |
| Base-stock | average order CV | 0.687 | 0.8152 | 0.4496 across traces | +18.65% |
| HAPPO | amplification | 91.51% | 452.52% | 390.26 pp | +394.50% |
| PaperPPO | amplification | 114.9% | 93.97% | 133.44 pp | -18.22% |
| Base-stock | amplification | 71.26% | 32.77% | 38.83 pp across traces | -54.02% |

For learned methods, SD and the 95% t intervals use the three independent training seeds. The intervals are extremely wide and can cross impossible physical ranges because `n=3` and the policies are severely undertrained; raw intervals are retained rather than clipped. For base stock, variability is across 20 official demand traces and is not directly equivalent to training-seed variability.

## Interpretation

The learned subset does **not** reproduce the paper's learned-policy result quantitatively or qualitatively. PaperPPO has lower cost than HAPPO at this early budget, while both are far above the published scale. This is not evidence against HAPPO: training consumed only 10k transitions, the Pilot showed continuing improvement, and HAPPO seed costs span nearly a fourfold range.

Likely discrepancy sources, ordered by current evidence:

1. Training budget: 10k is 1% of the frozen 1M stage and 0.33% of the repository's 3M cap.
2. Checkpoint selection: the subset uses its final 10k checkpoint rather than a validation-selected checkpoint series.
3. Seed variance: three early policies have very different inventory/backorder regimes.
4. Implementation evidence gap: the official repository does not package the paper PPO experiment or published checkpoints/raw results.
5. Reward mismatch: official code uses mean system reward in the mixture, while the paper equation uses a total.
6. Runtime compatibility: Python 3.9.7 and PyTorch 1.13.0 CPU differ from the README's Python 3.8 environment.
7. Paper ambiguity: Figure 9 publishes rounded “Cost” without raw aggregation files.

No data or hyperparameter was changed to force agreement.

## Stopped formal queue

Queue PID at launch: 3836. Snapshot status:

- `full_happo_seed0_train`: interrupted at 174,000 transitions; retained checkpoint at 100,000;
- remaining HAPPO seeds 1/2: not run yet;
- PaperPPO seeds 0/1/2: not run yet;
- failures: none at snapshot time.

Final local state is in `results/reproduction/full/queue_status.json`. The queue controller and training process were terminated at the user's request; the other five tasks remain `not_run`.

No local validation selection or official 1M testing was performed. The current partial CSV files are not final. User-provided results must retain their provenance and pass protocol/metric compatibility checks before integration.

## Output files

- `results/reproduction/per_seed_results.csv`;
- `results/reproduction/summary.csv`;
- `results/reproduction/paper_comparison.csv`;
- `results/reproduction/run_status.csv`;
- `results/reproduction/partial_reproduction_manifest.json`;
- `results/reproduction/base_stock/`;
- `results/reproduction/partial_10k/`;
- `results/reproduction/full/queue_status.json`.
