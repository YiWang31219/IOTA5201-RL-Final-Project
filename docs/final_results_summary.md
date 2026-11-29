# Final Results Summary

## Classification

Final reportable evidence consists of user-provided ten-seed arithmetic means. It supports descriptive comparisons but not SD/CI, statistical significance, or full local computational reproduction.

## Reproduction: Merton demand

| Method | Mean cost | Cost improvement vs Base Stock | Global Bullwhip | Bullwhip improvement vs Base Stock |
|---|---:|---:|---:|---:|
| Base Stock | 26.449 | 0.00% | 1.440 | 0.00% |
| PPO | 26.645 | -0.74% | 1.794 | -24.58% |
| HAPPO | 20.968 | +20.72% | 1.764 | -22.50% |

The paper reports cost `29.5`, `26.5`, and `24.0` for Base Stock, PPO, and HAPPO. HAPPO remains the lowest-cost method, but the paper's full ordering is only partially reproduced because PPO is slightly more costly than Base Stock in the supplied means. The supplied global Bullwhip is a product of echelon CVs and is not numerically comparable to Table 2.

## Extension: zero-shot Walmart demand

| Method | Mean cost | Cost change from Merton | Global Bullwhip | BW change from Merton |
|---|---:|---:|---:|---:|
| Base Stock | 43.745 | +65.39% | 1.154 | -19.86% |
| PPO | 49.088 | +84.23% | 1.221 | -31.94% |
| HAPPO | 35.231 | +68.02% | 1.274 | -27.78% |

HAPPO retains the lowest Walmart cost, 19.46% below Base Stock and 28.23% below PPO. Base Stock has the lowest Walmart global Bullwhip. HAPPO's lowest-cost outcome and highest Walmart Bullwhip show a descriptive cost-Bullwhip trade-off. The simultaneous cost increase and Bullwhip decrease across all methods is an association, not a causal result.

## Evidence limits

- No per-seed values, SD, CI, raw trajectories, or external checkpoints.
- Unknown external training budget, checkpoint rule, cost unit, and Walmart preprocessing.
- Local 10k results are undertrained diagnostics; the 1M queue was stopped.
- Holding and backorder components are unavailable for the external means.
- No statistical-significance claim is supported.

Primary source tables are `results/reproduction/summary.csv`, `results/reproduction/paper_comparison.csv`, and `results/extension/summary.csv`. Interpretation and qualification are in `docs/experimental_findings.md`.

