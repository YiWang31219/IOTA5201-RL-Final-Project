# Phase 11 Experimental Findings

Date finalized: 2026-11-29 (Asia/Shanghai)

## Evidence boundary

The reportable Reproduction and Extension results are user-provided arithmetic means over ten seeds. The underlying per-seed observations, standard deviations, confidence intervals, holding/backorder cost components, raw trajectories, checkpoints, training budget, exact cost units, and Walmart preprocessing are unavailable. They are recorded as `not_available` or `Unknown`; no values were imputed. The local three-seed 10k runs, Smoke results, Pilot results, stopped 1M queue, and archived Poisson diagnostic are excluded from the final outcome tables.

The supplied global Bullwhip metric is

`BW_global = product_{i=1..3} sigma(d_i(t,t+tau)) / mu(d_i(t,t+tau))`.

It is dimensionless and lower is better. It is not the arithmetic-mean fluctuation or upstream-amplification metric reported in the paper's Table 2, so no numerical paper comparison is made for Bullwhip.

## Research questions

1. Reproduction: under the three-echelon Merton-demand setting, do the ten-seed mean costs preserve the paper's qualitative ordering among HAPPO, independent PPO, and Base Stock?
2. Extension: when the Merton-trained/selected policies are frozen and evaluated without retraining or tuning on Walmart retail demand, which method retains the best mean cost and how does the supplied global Bullwhip change?
3. Across both domains, is lower mean cost accompanied by lower global Bullwhip?

## Reproduction objective

The selected paper target is the three-echelon serial Merton-demand experiment corresponding to Figure 9(a), comparing HAPPO, independent PPO, and non-stationary Base Stock. Cost is the only supplied metric that is directly compared with the paper. The project also reports the supplied global Bullwhip as a separate project metric.

## Original paper results

The paper reports mean costs of `29.5` for Base Stock, `26.5` for PPO, and `24.0` for HAPPO. Thus the published ordering is HAPPO < PPO < Base Stock. The paper's Table 2 Bullwhip-related quantities use different definitions from the supplied global product metric and are excluded from direct comparison.

## Reproduced results

| Method | Ten-seed mean cost | Difference from paper | Improvement vs Base Stock | Global Bullwhip |
|---|---:|---:|---:|---:|
| Base Stock | 26.449 | -10.34% | 0.00% | 1.440 |
| PPO | 26.645 | +0.55% | -0.74% | 1.794 |
| HAPPO | 20.968 | -12.63% | +20.72% | 1.764 |

Verified descriptive findings:

- HAPPO has the lowest supplied Merton mean cost and is 20.72% lower than Base Stock.
- PPO is 0.74% more costly than Base Stock, so the full published ordering is not reproduced; the observed ordering is HAPPO < Base Stock < PPO.
- PPO's mean cost is close to the paper value (+0.55%), while HAPPO and Base Stock are respectively 12.63% and 10.34% below the published values.
- Base Stock has the lowest supplied global Bullwhip. HAPPO is slightly lower than PPO but remains 22.50% higher than Base Stock.

These are mean comparisons only. Statistical significance, confidence-interval overlap, and seed-to-seed stability cannot be assessed.

## Reproduction discrepancies

The reproduction is classified as **approximate, summary-level reproduction**, not a locally reproducible Full run. The HAPPO lowest-cost conclusion agrees with the paper, but the PPO/Base-Stock ordering does not. The exact reasons cannot be isolated with the current evidence.

Plausible but unverified explanations include differences in training budget, checkpoint selection, seed identities, implementation details, test traces, cost aggregation, and the Base-Stock calibration protocol. These remain hypotheses because the external raw configuration and per-seed artifacts are unavailable. No data were adjusted to force agreement.

## Extension objective

The extension tests zero-shot demand-shift robustness. The Merton-trained HAPPO and PPO policies are frozen and evaluated on Walmart retail demand without retraining or test-time tuning; Base Stock is likewise held fixed. The user confirmed this protocol. The comparison asks whether the cost ranking and global-Bullwhip behavior persist under the unseen demand setting.

## Extension results

| Method | Merton cost | Walmart cost | Cost change | Merton BW | Walmart BW | BW change |
|---|---:|---:|---:|---:|---:|---:|
| Base Stock | 26.449 | 43.745 | +65.39% | 1.440 | 1.154 | -19.86% |
| PPO | 26.645 | 49.088 | +84.23% | 1.794 | 1.221 | -31.94% |
| HAPPO | 20.968 | 35.231 | +68.02% | 1.764 | 1.274 | -27.78% |

Verified descriptive findings:

- HAPPO retains the lowest Walmart mean cost (`35.231`), 19.46% below Base Stock and 28.23% below PPO.
- PPO shows the greatest relative cost increase from Merton to Walmart (+84.23%).
- Base Stock has the lowest Walmart global Bullwhip (`1.154`); HAPPO has the highest (`1.274`).
- All three methods have higher cost but lower supplied global Bullwhip on Walmart than on Merton.
- Under Walmart, HAPPO's cost advantage does not coincide with a Bullwhip advantage: its global Bullwhip is 10.40% worse than Base Stock and 4.34% higher than PPO.

## Interpretation

The supplied means support a limited economic-robustness claim: HAPPO remains the lowest-cost method after the confirmed zero-shot Merton-to-Walmart shift. They do not support a universal fluctuation-control claim, because Base Stock has the lowest global Bullwhip in both domains and HAPPO becomes the highest-Bullwhip method under Walmart.

The simultaneous rise in cost and fall in global Bullwhip demonstrates that this Bullwhip measure is not a sufficient proxy for inventory cost. This is a descriptive association, not evidence that reduced Bullwhip causes higher cost. Demand scale, temporal dependence, preprocessing, and policy-induced inventory/backorder patterns may all contribute, but the missing raw Walmart traces prevent causal attribution.

The retained local 10k training curves show finite, changing rewards for PPO and HAPPO across three seeds, with large dispersion and no stable convergence at 10k transitions. They are useful pipeline diagnostics only and are not used to explain or validate the external ten-seed final means.

## Key findings

1. HAPPO is the lowest-cost method in both supplied demand domains.
2. The paper's complete Merton cost ordering is only partially reproduced because PPO is slightly more costly than Base Stock in the supplied means.
3. HAPPO's Walmart cost advantage is accompanied by the highest Walmart global Bullwhip, revealing a cost–Bullwhip trade-off.
4. PPO is the weakest Walmart method on cost and experiences the largest proportional cost degradation.
5. The global Bullwhip product metric decreases for every method under Walmart even though cost increases substantially.

## Project contributions

- A provenance-aware integration of external ten-seed mean results that preserves all unknown fields rather than fabricating per-seed data.
- A direct, definition-safe separation between the supplied global Bullwhip metric and the paper's Table 2 metrics.
- A zero-shot Merton-to-Walmart comparison with consistent within-domain relative-improvement calculations.
- Scripted, traceable aggregation and publication-ready PNG/PDF/SVG figures with explicit evidence notes.
- Preservation and exclusion labels for Smoke, Pilot, partial 10k, failed, and stopped experiments.

## Limitations

- Per-seed data, SD, CI, and raw trajectories are missing; no statistical-significance claim is possible.
- Training seeds, training budget, checkpoints, selection rule, and exact external implementation version are unknown.
- Exact cost units and Walmart preprocessing/trace identities are unknown; cross-domain percentage changes are descriptive.
- Fairness is user-confirmed at the policy-freezing level, but identical raw test trajectories and initial conditions cannot be independently audited.
- The supplied global Bullwhip metric is not comparable to the paper's Bullwhip metrics.
- The local formal 1M queue was stopped; local results are not substituted for the external summary.
- The training-curve plot uses a separate three-seed 10k diagnostic and must not be read as the training history behind the ten-seed final table.

## Traceability

- Final aggregation: `scripts/aggregate_phase11.py`.
- Figure generation: `scripts/plot_results.py`.
- Data audit: `results/phase11_data_audit.csv`.
- Figure-to-source map: `figures/figure_manifest.csv`.
- External provenance: `results/external/user_provided_2026-11-28/`.

