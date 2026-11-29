# User-Provided External Results Validation

Recorded: 2026-11-29 (Asia/Seoul)

## Evidence received

The user supplied a result-table screenshot and a metric-definition screenshot. The table is stated to contain arithmetic means across ten training seeds. No per-seed values, raw logs, checkpoints, configuration files, seed identifiers, or standard deviations were supplied, and the user explicitly requested mean-only reporting.

The source images are retained unchanged under `results/external/user_provided_2026-11-28/`, with SHA-256 hashes in `provenance.json`. Transcribed values are in `mean_results.csv`. These records are external evidence and do not overwrite locally generated Phase 9/10 artifacts.

## Metric definition

The supplied global Bullwhip metric is:

`BW_global = product_{i=1..3} [sigma(d_i(t,t+tau)) / mu(d_i(t,t+tau))]`.

Lower is better. This is a product of the three echelon-level coefficients of variation. It differs from the selected paper Table 2 metrics already implemented locally:

- arithmetic mean fluctuation `(1/3) * sum_i F_i`;
- upstream amplification `F_3/F_1 - 1`.

Therefore the supplied global Bullwhip values must be labelled with their formula and must not be numerically compared with the paper's Table 2 values.

The derived percentage columns use `100 * (BaseStock - Method) / BaseStock`, so positive means improvement. Under that definition, Merton PPO's global-Bullwhip change is `-24.58%`; the screenshot's displayed `+24.58%` is a transcription/sign error corrected only in the derived CSV. The unchanged screenshot preserves the source evidence.

## Accepted Merton summary

| Method | Cost mean, 10 seeds | Cost change vs Base Stock | Global Bullwhip mean, 10 seeds | Bullwhip change vs Base Stock |
|---|---:|---:|---:|---:|
| Base Stock | 26.449 | 0.00% | 1.440 | 0.00% |
| PPO | 26.645 | -0.74% | 1.794 | -24.58% |
| HAPPO | 20.968 | +20.72% | 1.764 | -22.50% |

The cost result supports the qualitative claim that HAPPO has the lowest mean cost. HAPPO's global Bullwhip is slightly lower than PPO's but higher than Base Stock's. PPO and Base Stock reverse the cost ranking reported in the paper, so this remains an approximate rather than exact reproduction.

## Walmart decision and Phase 10 completion

On 2026-11-29, the user confirmed that the Walmart column evaluates the same frozen Merton-trained policies without Walmart retraining or test-time tuning. Walmart/M5 is therefore accepted as the executed zero-shot demand-shift extension. The original Poisson plan and local diagnostic are archived rather than mixed with the final results.

Phase 10 is complete at the user-approved ten-seed mean-summary level. It is not a locally rerunnable Full experiment because raw configurations, per-seed records, checkpoints, and Walmart preprocessing remain unavailable. Those fields remain `Unknown` in the final documentation.
