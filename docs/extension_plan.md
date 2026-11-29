# Part B Extension Plan — Executed Protocol

Last amended: 2026-11-29 (Asia/Shanghai)

## Selected extension

**Zero-shot robustness to real retail demand: train on Merton demand, freeze every method, and evaluate without retraining or tuning on Walmart/M5 retail demand.**

This amendment supersedes the earlier planned Merton-to-Poisson extension. The original frozen Poisson plan is preserved unchanged in `docs/archive/extension_plan_poisson_frozen.md`, and its completed local 10k diagnostic remains under `results/extension/partial_10k/`. The final reported extension uses the user-provided ten-seed Merton/Walmart mean table because the local 1M queue was stopped and no matched ten-seed Poisson result was supplied.

## Protocol confirmation and evidence status

The user confirmed on 2026-11-29 that the Walmart column uses the same Merton-trained frozen policies, with no Walmart retraining or test-time tuning. The non-stationary Base Stock comparator is treated as the same frozen configuration across the two domains.

Available evidence is summary-level only:

- arithmetic means over 10 training seeds;
- costs and global Bullwhip for Base Stock, PPO, and HAPPO under Merton and Walmart demand;
- a supplied definition of global Bullwhip;
- no per-seed values, standard deviations, raw trajectories, checkpoint files, seed identifiers, or training-budget record.

All unavailable fields remain `Unknown`. The source screenshots and hashes are retained under `results/external/user_provided_2026-11-28/`.

## Novelty relative to the paper

The paper includes real Walmart/M5 demand experiments, so merely training and testing separately on Walmart would not be a distinct extension. The project intervention is the confirmed cross-domain deployment protocol: learn only from Merton, freeze the methods, and deploy them on Walmart without adaptation. The extension studies generalization rather than the mere use of real demand.

## Research question and hypothesis

**Research question.** When Merton-trained policies are frozen and deployed on Walmart retail demand without retraining, how do the mean cost, relative method ranking, and global Bullwhip change for HAPPO, PPO, and Base Stock?

**Hypothesis.** Distribution shift may increase operating cost and may change cost and Bullwhip rankings differently. No method is assumed to dominate both metrics.

## Scenarios

| Scenario | Role | Demand | Training/retraining |
|---|---|---|---|
| ID-Merton | reference | Merton demand | reported methods trained/selected on Merton |
| OOD-Walmart | extension | Walmart/M5 retail demand | same frozen methods; no Walmart retraining or tuning |

## Compared methods

- HAPPO, frozen after Merton training.
- Paper-defined PPO baseline, frozen after Merton training.
- Base Stock, frozen across domains.

The supplied table reports means across 10 training seeds. Per-seed uncertainty is not reported at the user's direction and is unavailable from the supplied evidence.

## Controlled variables and unknowns

Confirmed controls:

- same method identities in both columns;
- frozen Merton-trained policies for Walmart evaluation;
- no Walmart retraining or test-time tuning;
- three-echelon global Bullwhip formula;
- the same lower-is-better interpretation for cost and Bullwhip.

Not independently verified from raw files:

- seed identifiers;
- training transition budget and checkpoint-selection rule;
- Walmart series, preprocessing, scaling, horizon, and trace identities;
- initial states and precise evaluation aggregation;
- per-seed results and uncertainty.

These limitations prevent a fully reproducible rerun from the external table alone, but they do not prevent transparent summary-level analysis.

## Metrics

### Mean cost

The table reports one cost mean per method/domain over 10 seeds. Lower is better. The precise cost aggregation unit was not supplied and remains `Unknown`; comparisons are therefore restricted to values within the same table and domain.

### Global Bullwhip

The user supplied:

`BW_global = product_{i=1..3} [sigma(d_i(t,t+tau)) / mu(d_i(t,t+tau))]`.

The metric is the product of the three echelon-level coefficients of variation; lower is better. It is distinct from the paper Table 2/local project arithmetic-mean fluctuation and upstream-amplification metrics and must not be compared numerically with those published values.

### Relative comparison

Within a domain:

`Delta metric (%) = 100 * (BaseStock - Method) / BaseStock`.

Positive means improvement relative to Base Stock. The source screenshot's Merton PPO `Delta BW` sign is corrected from `+24.58%` to `-24.58%` under this definition.

Across domains for one frozen method:

`OOD change (%) = 100 * (Walmart / Merton - 1)`.

Positive cost change means cost increased under Walmart. Negative Bullwhip change means the supplied global Bullwhip decreased under Walmart.

## Final experiment scale

- Methods: 3.
- Training seeds represented in each learned-method mean: 10.
- Domains: Merton and Walmart.
- Additional training for extension: none.
- User-approved reporting: means only.

## Interpretation limits

- The result is externally provided summary evidence, not locally rerun Full training.
- Mean-only results do not reveal seed variability or statistical significance.
- Global Bullwhip is a nonlinear product metric; conclusions apply to this definition only.
- Walmart preprocessing and cost units are unavailable, so cross-domain absolute scale changes must be interpreted cautiously.
- A single Merton-to-Walmart shift does not establish robustness to all unseen demand processes.
