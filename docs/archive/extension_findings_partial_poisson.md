# Phase 10 Extension Findings

Date: 2026-11-28 (Asia/Seoul)

## Status and scope

The approved extension is the single zero-shot demand-distribution shift in `docs/extension_plan.md`: policies trained on Merton demand are frozen and evaluated without retraining on the official stationary Poisson traces. No cost-sensitivity, lead-time, or additional demand experiment was added.

The requested Full extension is **not complete**. The six-run 1M Part A queue was stopped by explicit user request on 2026-11-28, with only HAPPO seed 0 reaching 174k and a 100k checkpoint retained. This phase evaluated the already completed three-seed 10k checkpoints and labels every learned result `partial_approximate_10k_zero_shot`. These values are diagnostic extension results, not final course-project conclusions. The user intends to provide external results, which must be validated before integration.

## Frozen protocol

- Learned methods: official HAPPO adapter and paper-defined independent PPO (`PaperPPO`), training seeds 0, 1, 2.
- Training source: the Phase 9 Merton-only 10k checkpoints; no Poisson update, fine-tuning, or normalization change.
- Traditional comparator: non-stationary Base-stock, `H=40`, validation-selected `z=4`, with the same frozen checkpoint and independent warm-up histories used in Part A.
- Test data: all 20 official Merton files for ID reuse and all 20 official Poisson files for OOD evaluation, 200 periods each.
- Controls: three echelons, lead time 4, `h=b=1`, no fixed order cost, identical initial state, deterministic actions, and identical metric code.
- Trace integrity: the aggregator verified identical ordered trace hashes across all seven method/checkpoint evaluations within each domain. The complete hashes and provenance are in `results/extension/frozen_protocol.json` and `results/extension/aggregation_audit.json`.
- No official test outcome was used to tune any method. Existing Merton results were reused rather than recomputed.

## Actual demand shift

Diagnostics pool the first 200 values from each of the 20 official files:

| Domain | Mean | Variance | CV | Lag-1 autocorrelation | Zero frequency | Maximum |
|---|---:|---:|---:|---:|---:|---:|
| ID Merton | 9.3913 | 34.6662 | 0.6269 | 0.9881 | 0.0055 | 20 |
| OOD Poisson | 9.9960 | 9.8505 | 0.3140 | 0.0194 | 0.0000 | 24 |

This corrects the plan's preliminary statement that the Merton test mean was approximately 9.92. The realized 200-period test mean is 9.3913, so Poisson demand is 6.44% higher on average while being much less variable and almost uncorrelated. The extension therefore changes temporal dependence, dispersion, shape, and mean; outcome differences cannot be attributed to only one of these features.

## Partial 10k results

Costs below are mean system cost per period; parentheses are sample standard deviations across three training seeds. Base-stock is one deterministic frozen configuration evaluated across the fixed 20-trace test set, so a training-seed SD is not applicable.

| Method | ID Merton cost | OOD Poisson cost | Mean paired relative cost change | ID bullwhip | OOD bullwhip | Mean paired relative bullwhip change |
|---|---:|---:|---:|---:|---:|---:|
| HAPPO | 1141.5610 (787.4457) | 1000.7173 (950.9144) | -22.02% (21.80 pp) | 0.3282 (0.1314) | 0.3136 (0.1355) | -5.28% (3.52 pp) |
| PaperPPO | 599.4546 (222.6247) | 481.5054 (284.4555) | -24.97% (21.49 pp) | 0.4666 (0.1708) | 0.4687 (0.1708) | +0.42% (4.52 pp) |
| BaseStock-z4 | 88.6198 | 71.3065 | -19.54% | 0.8152 | 0.4993 | -38.74% |

For the paper-scale cost (mean per echelon per period), OOD values are 333.5724 ± 316.9715 for HAPPO, 160.5018 ± 94.8185 for PaperPPO, and 23.7688 for BaseStock-z4. Full component and diagnostic metrics are retained in the requested CSV files.

The learned results are highly seed-sensitive. With only three seeds, the two-sided t intervals are extremely wide and include both improvement and degradation for relative cost change: HAPPO `[-76.18%, +32.14%]`; PaperPPO `[-78.36%, +28.41%]`. These intervals are descriptive at this partial budget and do not support a robust generalization claim.

## Answers to the extension research question

1. **Cost robustness.** At 10k transitions, average cost decreased after the shift for both learned methods, but this is not evidence that distribution shift is intrinsically beneficial. Poisson has much lower variance and temporal dependence, and HAPPO seed 1 actually worsened by 3.14%. The broad seed uncertainty prevents a reliable directional conclusion.
2. **Relative ranking.** PaperPPO has lower mean OOD cost than HAPPO (481.51 versus 1000.72), whereas HAPPO has lower mean OOD bullwhip (0.3136 versus 0.4687). Thus HAPPO does not dominate PaperPPO in this partial experiment.
3. **Traditional policy.** Frozen BaseStock-z4 has the lowest OOD cost (71.31) and highest service proxy (0.9174). It also has higher OOD bullwhip than HAPPO (0.4993 versus 0.3136), showing a cost-versus-bullwhip trade-off in the observed partial results. Relative to PaperPPO, Base-stock is both lower cost and slightly higher bullwhip (0.4993 versus 0.4687).
4. **Cost composition.** HAPPO's OOD mean cost is dominated by backlog cost (942.62 of 1000.72), while PaperPPO carries much more inventory (holding cost 421.99 of 481.51). This explains why similar aggregate comparisons can mask very different operating regimes.
5. **Hypothesis status.** The diagnostic supports the preregistered expectation that cost and fluctuation can respond differently and that rankings need not be stable across metrics. It does not establish which learned algorithm generalizes better at the formal budget.

## Failures and fixes

- The first Base-stock Poisson load failed because checkpoint validation compares descriptive `name` and `note` fields as well as numerical parameters. The checkpoint itself already contained the validation-selected `z=4`; no inventory logic or policy parameter was wrong.
- `configs/extension/base_stock_z4.json` was aligned with the frozen checkpoint metadata, and the evaluation succeeded under the new audit-preserving ID `partial_base_stock_poisson_test_v2`.
- The failed directory `partial_base_stock_poisson_test` was retained rather than deleted or rewritten. Its `status.json` records the actual error.
- A subsequent attempt to pass `--resume` exposed that evaluation CLI has no resume flag. No completed result was overwritten; the successful run uses a distinct experiment ID.
- The six learned OOD runs reused the 10k reproduction configuration files, so their immutable raw `config_resolved.json`/`result_record.json` retain `experiment_type="reproduction"`. Their scenario is `extension_serial_poisson_ood_m3`, their paths and IDs are extension-specific, and their trace hashes match the frozen Poisson protocol. The aggregator labels them `partial_approximate_10k_zero_shot`; raw records were not rewritten and successful evaluations were not duplicated. Formal runs will use `scripts/run_extension.py`, which sets `experiment_type="extension"` explicitly.

## Required formal continuation

After all six 1M Part A runs finish, evaluate every checkpoint on the frozen Merton validation set and apply the symmetric 2% continuation rule. Freeze one selected checkpoint per seed before any formal Poisson run. Then create `results/extension/formal_checkpoint_map.json` mapping each `method:seed` to its selected model directory.

Dry-run and then execute only after checking the printed matrix:

```powershell
$env:PYTHONNOUSERSITE='1'
$env:PYTHONDONTWRITEBYTECODE='1'
conda run -n iota5201-rl python scripts\run_extension.py `
  --template configs\pipeline\extension_full_template.json `
  --checkpoint-map results\extension\formal_checkpoint_map.json

conda run -n iota5201-rl python scripts\run_extension.py `
  --template configs\pipeline\extension_full_template.json `
  --checkpoint-map results\extension\formal_checkpoint_map.json `
  --execute
```

No remote job was submitted. The local 1M queue is stopped and must not be resumed unless the user explicitly requests it. External results must be kept distinct from locally generated artifacts and checked against the frozen protocol.

## Artifacts

- `results/extension/per_seed_results.csv`: ID/OOD results, paired changes, checkpoint paths, experiment IDs, and classifications.
- `results/extension/summary.csv`: means, sample SDs, and t-based 95% intervals where three learned seeds exist.
- `results/extension/frozen_protocol.json`: trace hashes, demand diagnostics, environment/provenance data, and checkpoint-source status.
- `results/extension/aggregation_audit.json`: common-trace verification and formal-status gate.
- `results/extension/partial_10k/runs/`: immutable configurations, provenance, trace-level metrics, status, and result records for each OOD evaluation.
- `scripts/aggregate_extension.py`: deterministic regeneration and trace-hash checks.

## Interpretation limits

- Learned policies have only 10k transitions, 1% of the mandatory 1M stage, and have not undergone the formal validation-only checkpoint selection.
- Three seeds provide weak uncertainty estimates; negative lower confidence limits for nonnegative raw metrics are an artifact of symmetric t intervals, not possible physical values.
- Merton and Poisson files are fixed independent sets, not trace-wise paired random-number realizations. “Paired” means the same checkpoint is evaluated on both domains.
- The single shift cannot establish robustness to all unseen demand distributions.
- Base-stock causally adapts rolling demand statistics online, whereas learned neural weights and normalization state are frozen; this structural difference must remain explicit.
