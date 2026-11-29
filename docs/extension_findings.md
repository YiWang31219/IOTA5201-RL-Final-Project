# Phase 10 Full Extension Findings — Summary-Level External Results

Date finalized: 2026-11-29 (Asia/Shanghai)

## Completion status

Phase 10 is complete at the user-approved **ten-seed mean-summary level**. The final extension is a zero-shot Merton-to-Walmart demand shift: HAPPO and PPO are trained on Merton, frozen, and evaluated on Walmart retail demand without retraining or test-time tuning. Base Stock is held fixed across the two domains. The user explicitly confirmed this protocol.

The evidence was provided as screenshots rather than raw runs. Per-seed results, standard deviations, confidence intervals, checkpoint files, training budget, and exact Walmart preprocessing are unavailable. They are not inferred or fabricated. The findings therefore establish descriptive mean comparisons, not statistical significance or full computational reproducibility.

The earlier Merton-to-Poisson plan and local three-seed 10k diagnostic are preserved separately in `docs/archive/extension_plan_poisson_frozen.md`, `docs/archive/extension_findings_partial_poisson.md`, and `results/extension/partial_10k/`. They are not mixed with the final external results.

## Research question

How do mean cost and global Bullwhip change when methods learned or selected under Merton demand are frozen and deployed without adaptation on Walmart retail demand, and does HAPPO retain its relative advantage over PPO and Base Stock?

## Metric definition

The supplied global Bullwhip metric is:

`BW_global = product_{i=1..3} [sigma(d_i(t,t+tau)) / mu(d_i(t,t+tau))]`.

It is the product of the three echelon-level demand/order coefficients of variation. Lower is better. This is not the paper Table 2 arithmetic-mean fluctuation or upstream-amplification metric, so the values below are not compared numerically with Table 2.

Within each demand domain, relative improvement versus Base Stock is:

`Delta metric (%) = 100 * (BaseStock - Method) / BaseStock`.

Positive means lower/better than Base Stock. Merton PPO's Bullwhip delta is therefore `-24.58%`; the `+24.58%` in the source screenshot was a sign error. The source image remains unchanged for provenance.

## Reported ten-seed means

| Method | Merton cost | Walmart cost | Walmart cost vs Merton | Merton global BW | Walmart global BW | Walmart BW vs Merton |
|---|---:|---:|---:|---:|---:|---:|
| Base Stock | 26.449 | 43.745 | +65.39% | 1.440 | 1.154 | -19.86% |
| PPO | 26.645 | 49.088 | +84.23% | 1.794 | 1.221 | -31.94% |
| HAPPO | 20.968 | 35.231 | +68.02% | 1.764 | 1.274 | -27.78% |

Within Walmart demand:

| Method | Cost | Cost improvement vs Base Stock | Global BW | BW improvement vs Base Stock |
|---|---:|---:|---:|---:|
| Base Stock | 43.745 | 0.00% | 1.154 | 0.00% |
| PPO | 49.088 | -12.21% | 1.221 | -5.81% |
| HAPPO | 35.231 | +19.46% | 1.274 | -10.40% |

## Answers to the extension questions

### 1. Which method has the lowest Walmart cost?

HAPPO has the lowest mean cost at `35.231`, followed by Base Stock at `43.745` and PPO at `49.088`. HAPPO reduces Walmart cost by 19.46% relative to Base Stock and by 28.23% relative to PPO.

### 2. Does HAPPO retain its advantage after the shift?

For cost, yes. HAPPO is the lowest-cost method in both Merton and Walmart domains. Its cost advantage over Base Stock changes only modestly, from 20.72% under Merton to 19.46% under Walmart.

For global Bullwhip, no universal advantage exists. Under Merton, HAPPO (`1.764`) is slightly lower than PPO (`1.794`) but higher than Base Stock (`1.440`). Under Walmart, HAPPO (`1.274`) is higher than both PPO (`1.221`) and Base Stock (`1.154`). HAPPO's Walmart Bullwhip is 4.34% higher than PPO's.

### 3. How strongly does distribution shift affect cost?

All methods experience large mean-cost increases on Walmart demand:

- Base Stock: +65.39%;
- PPO: +84.23%;
- HAPPO: +68.02%.

PPO has the largest relative cost degradation. HAPPO does not have the smallest proportional degradation—Base Stock does—but HAPPO retains the lowest absolute Walmart cost.

Because cost units, Walmart scaling, and preprocessing were not supplied, these cross-domain percentage changes should be interpreted as descriptive values from the provided table rather than isolated causal effects of distributional shape.

### 4. How does the supplied global Bullwhip respond?

Global Bullwhip decreases for all methods under Walmart according to the supplied product metric, despite costs increasing. The reductions are 19.86% for Base Stock, 31.94% for PPO, and 27.78% for HAPPO. Thus lower global Bullwhip does not imply lower operating cost under this shift.

### 5. Is there a cost–Bullwhip trade-off?

Yes, in the Walmart domain. HAPPO achieves the lowest cost but the highest global Bullwhip. Base Stock achieves the lowest global Bullwhip but has higher cost than HAPPO. PPO is dominated on cost by both alternatives and has intermediate Bullwhip.

## Main conclusion

The ten-seed means support a qualified generalization result: frozen HAPPO retains a substantial cost advantage on unseen Walmart demand, but it does not retain the best global Bullwhip performance. The extension therefore supports HAPPO's economic robustness more strongly than its fluctuation-control robustness. It also shows why cost and Bullwhip must be reported together rather than treating either as a complete measure of policy quality.

## Provenance and limitations

- Source: user-provided screenshots; unchanged copies and SHA-256 hashes are stored under `results/external/user_provided_2026-11-28/`.
- Aggregation: user-confirmed arithmetic means over 10 seeds.
- Protocol: user-confirmed frozen Merton policies, no Walmart retraining or tuning.
- Mean-only reporting: explicitly requested by the user.
- Unavailable: per-seed values, SD/CI, seed identifiers, training budget, checkpoints, raw trajectories, Walmart preprocessing, and exact cost units.
- Status in CSV: `completed_summary_only`, distinguishing this evidence from locally executed raw experiments.

These limitations must remain visible in any later report. The results should not be described as locally reproduced Full runs or as statistically significant without additional evidence.

## Final artifacts

- `results/extension/per_seed_results.csv`: compatibility manifest with one clearly labelled mean-only row per method; no fabricated seed rows.
- `results/extension/summary.csv`: final Merton/Walmart comparison and domain changes.
- `results/extension/external_10seed/summary.csv`: compact external-results table.
- `results/external/user_provided_2026-11-28/mean_results.csv`: direct transcription with the corrected derived sign.
- `results/external/user_provided_2026-11-28/provenance.json`: hashes, assertions, unknown fields, and integration decision.
- `docs/external_results_validation.md`: evidence and metric audit.
