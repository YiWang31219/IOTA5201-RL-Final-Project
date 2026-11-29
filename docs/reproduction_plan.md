# Part A Reproduction Plan

## Decision

The reproduction target is the `M = 3` typical serial supply chain with Merton demand and no fixed ordering cost. It reproduces the `M = 3` bars in Figure 9(a) and the corresponding first row of Table 2 in Liu et al.

This is the smallest headline experiment that still tests all three method classes used by the paper:

1. HAPPO with centralized training and decentralized execution;
2. independent PPO (IPPO), called “PPO” in the paper;
3. the non-stationary base-stock policy.

The target deliberately excludes the network environment, M5 data, fixed-order-cost variant, `M = 4/5`, and the paper's secondary ablations.

## Published targets

The published values below are references, not pass/fail thresholds. Figure values are labels rounded to one decimal place; the paper does not give raw observations.

| Source | Method | Published cost | Average demand fluctuation | Fluctuation amplification |
|---|---:|---:|---:|---:|
| Figure 9(a), `M = 3`; Table 2, row 1 | HAPPO | 24.0 | 0.742 | 91.51% |
| Figure 9(a), `M = 3`; Table 2, row 1 | PPO | 26.5 | 0.804 | 114.9% |
| Figure 9(a), `M = 3`; Table 2, row 1 | Non-stationary base stock | 29.5 | 0.687 | 71.26% |

“Cost” is plotted as system overall cost, but the article does not state its aggregation unit next to Figure 9. Static inspection shows that the official evaluator averages raw stage costs over actors, time, and traces. The primary reproduction will therefore report both:

- `published_scale_cost`: mean cost per echelon per period, which is the code-native convention most likely to match the plotted scale; and
- `system_cost_per_period`: the sum of all echelon costs per period, averaged over traces.

This interpretation is an inference from the official code and will remain explicitly labelled as such.

Table 2 defines, for echelon `i`, the demand-fluctuation measure `F_i` as the population standard deviation of demand faced by that echelon divided by its mean over the evaluation horizon. It reports:

- average fluctuation: `(1/M) * sum_i F_i`;
- amplification: `F_M / F_1 - 1`, reported as a percentage.

The project evaluator will use all 200 actions. It will also calculate the upstream repository's 199-action version as a diagnostic because the official code captures the statistic one step early.

## Research question and hypothesis

**Research question.** Under the paper's three-echelon, no-fixed-cost Merton-demand setting, can the official HAPPO implementation reproduce the reported cost and bullwhip pattern relative to independent PPO and a non-stationary base-stock policy?

**Hypothesis.** The three methods will yield distinguishable cost and fluctuation profiles under common demand traces. The experiment does not preregister HAPPO as the winner. A result is considered qualitatively consistent only if the observed ranking and uncertainty support it; quantitative discrepancies will be reported rather than forced to match the paper.

## Methods

### HAPPO

- Separate actor and critic per echelon; no parameter sharing.
- Actor input: local observation only.
- Critic input: concatenated observations of all three echelons during training.
- Sequential randomized actor update with the HAPPO multiplicative correction factor.
- `alpha = 0.5` for `M = 3`.
- Primary run is **official-code-faithful**: the upstream implementation mixes each stage reward with the *mean* stage reward. This differs from the paper equation, which uses total system cost. The mismatch will be retained and disclosed for numeric reproducibility; it will not be silently called the literal paper equation.

### PPO

“PPO” means **independent PPO (IPPO)**, not centralized PPO:

- one actor and one critic per echelon;
- both actor and critic use only that echelon's local observation/history;
- each learner optimizes only its own stage cost (`alpha = 1`);
- actor updates are ordinary independent PPO updates with correction factor fixed to one;
- no randomized HAPPO sequential factor and no information sharing;
- network architecture, optimizer settings, rollout data budget, and evaluation checkpoints match HAPPO.

The official repository does not package this exact baseline. A project-owned wrapper will be required in a later implementation phase; the upstream source will remain unchanged.

### Non-stationary base-stock policy

Appendix D defines a rolling mean and variance over `H = 40` historical demands and the stage base-stock target

`S_t^i = L * mean_t^i + z * sqrt(L * variance_t^i)`.

The paper reports `z = 8` for this exact scenario, selected by enumerating `z` on the test demand data. That selection leaks evaluation information. The project will instead:

1. select `z` on independently generated validation traces only;
2. freeze `z` before opening the official test results;
3. report `z = 8` as a paper-reference sensitivity value, not as the primary fair baseline;
4. use an independently generated 40-demand warm-up prefix to initialize rolling statistics, exclude the prefix from metrics, and record its seed.

The Appendix does not specify the early-period initialization rule, so the warm-up convention is a documented project choice.

## Environment and controlled variables

| Item | Reproduction setting |
|---|---|
| Echelons | 3 |
| Demand | Merton jump-diffusion; Appendix G parameters `mu=5e-5`, `sigma=1e-2`, `lambda=15`, `ell1=10`, `ell2=0`, `ell3=0.01` |
| Lead time | 4 periods for every echelon |
| Initial inventory | 10 per echelon (official-code value; not stated in the article body) |
| Initial pipeline | four orders of 10 per echelon (official-code value; not stated in the paper) |
| Holding cost | 1 per unit per period at every echelon |
| Backorder cost | 1 per unit per period at every echelon |
| Fixed ordering cost | 0 / disabled |
| Action | integer order quantity in `{0,...,20}` |
| Local observation | inventory, backlog, previous downstream order, and four incoming pipeline entries; normalized by 20 in code |
| Horizon | 200 evaluated periods |
| Test traces | the same 20 official Merton files, sorted deterministically; first 200 values only |

All methods receive the same initial conditions and the same ordered test traces. Training randomness and test-trace identity are recorded separately.

## Training protocol

- Formal target: five independent training seeds, fixed as `0,1,2,3,4`, for each learned method.
- Resource contingency: a minimum of three seeds is allowed only after a measured Phase 4 runtime benchmark and must be recorded before examining final outcomes.
- Training and evaluation RNG streams are separated.
- Training demands are generated independently from the fixed test traces.
- Maximum budget follows the repository default: 3,000,000 environment transitions per seed, five rollout environments, and 200 steps per rollout.
- The official early-stopping/best-validation-checkpoint behavior will be reproduced only after its runtime semantics are validated. The held-out validation set, not the final test set, selects checkpoints.
- Hyperparameters follow Appendix G and the official defaults listed in `paper_parameter_comparison.csv`.
- The same budget and checkpoint rule apply to HAPPO and IPPO.

The paper reports ten repeated learned-policy trainings and 95% confidence intervals, but does not publish the numeric seed identifiers or a maximum transition budget. Using five seeds is a course-project compute compromise, not a claim that the paper used five.

## Evaluation protocol

1. Freeze all learned checkpoints and the base-stock `z` before final evaluation.
2. Run each method deterministically on all 20 official traces for exactly 200 periods.
3. Use identical trace order and initial state across methods.
4. Store trace-level stage costs, orders, inventory, backlog, and demand.
5. Aggregate learned methods first within each seed and then across seeds; do not treat 100 seed-trace combinations as 100 independent training runs.
6. Report mean, standard deviation, and 95% confidence interval across training seeds for learned policies. For the deterministic heuristic, report the mean and trace-bootstrap interval across the 20 traces.
7. Use paired trace differences and a hierarchical bootstrap (seed, then trace) for method contrasts.

## Metrics

Primary:

- published-scale mean cost per echelon per period;
- total system cost per period;
- average demand fluctuation;
- fluctuation amplification percentage.

Secondary diagnostics:

- cost per trace and per echelon;
- holding and backlog cost components;
- service/backlog measures;
- 199-step versus corrected 200-step bullwhip values;
- gap and relative gap to the rounded published targets.

## Acceptance and interpretation

The reproduction will be classified separately on three axes:

- **implementation fidelity:** verified settings and definitions match the preregistered plan;
- **qualitative replication:** ranking/pattern is consistent within uncertainty;
- **quantitative replication:** confidence intervals and/or relative error are close to the rounded published values.

No arbitrary tolerance will be chosen after viewing results. A numerical tolerance, if required for automated checks, will be preregistered after smoke tests but before formal runs.

## Expected computation

- 2 learned methods × 5 seeds = 10 training runs.
- Each run has a 3,000,000-transition cap but may stop earlier; Table 3 reports the best HAPPO model around `299 +/- 59` training episodes for the full-observation `M=3` case.
- At the README's example throughput of roughly 28 FPS, the pessimistic serial upper bound is about 30 hours per capped run and 300 hours for ten runs. This is only a rough upstream example, not a measured host estimate.
- A Phase 4 benchmark must measure host throughput and early-stopping behavior before formal authorization. No paid service or remote HPC job is authorized.

## Known design risks

- Paper reward equation versus official mean-reward implementation.
- “Overall cost” label versus evaluator's per-agent/time mean.
- Missing official IPPO and base-stock source.
- Paper baseline selected `z` on test data.
- Official evaluator's 199/200-step bullwhip indexing defect.
- Paper raw results, checkpoints, exact seeds, hardware, and maximum training budget are unavailable.
