# Part B Extension Plan

## Selected extension

**Zero-shot robustness to an unseen demand-distribution shift: train on Merton demand and evaluate the frozen policies on stationary Poisson demand.**

The extension uses the same three-echelon serial environment as Part A. It changes only the exogenous demand process at deployment and performs no retraining or test-time parameter selection.

## Why cost sensitivity was rejected

The article already varies holding and backlog coefficients independently over `{0.5, 0.55, ..., 1.5}` and reports the results in Figure 12. Therefore the candidate settings `H0.1B1`, `H0.3B1`, `H0.5B1`, and `H1B1` would not constitute a clearly distinct extension. The article also studies fixed lead times `{1,2,4,6}` in Figure 11.

The paper uses both Merton and Poisson demand in separate experiments, but it does not report the deployment experiment proposed here: train a policy only under Merton demand, freeze it, and test it on unseen Poisson traces. The novelty is cross-distribution generalization, not the existence of Poisson demand itself.

## Research question and hypothesis

**Research question.** How much do cost and bullwhip performance change when Merton-trained HAPPO and IPPO policies are deployed without retraining on an unseen stationary Poisson demand process with approximately the same mean?

**Hypothesis.** A shift in temporal dependence and distributional shape can change both cost and fluctuation behavior even when mean demand is approximately matched. The direction and relative ranking of HAPPO, IPPO, and base-stock are not preregistered. HAPPO may benefit from coordination, but it may also be more specialized to joint dynamics observed during training.

## Scenarios

| Scenario | Role | Demand source | Training/retraining |
|---|---|---|---|
| ID-Merton | reference | 20 official Merton traces; empirical mean approximately 9.92 | HAPPO/IPPO trained on Merton |
| OOD-Poisson | primary shift | 20 official stationary Poisson traces; empirical mean approximately 10.00 | frozen Merton checkpoints; no retraining |

Both trace sets are already present in the official repository. They have the same 200-period evaluation horizon and close empirical means, which limits mean-demand confounding. Distributional statistics (mean, variance, coefficient of variation, lag autocorrelation, zero frequency, and maximum) will be reported before outcomes are analyzed.

This is one extension direction—demand-distribution shift—with two evaluation domains. It is not a second lead-time, cost, or stochastic-lead-time experiment.

## Compared methods

- HAPPO checkpoints from Part A, frozen.
- IPPO checkpoints from Part A, frozen.
- Non-stationary base-stock with `H=40` and `z` selected only on independent Merton validation data, then frozen for both domains.

No method may tune on the 20 Poisson test traces. A Poisson-retrained oracle is excluded from the primary plan to keep the extension course-feasible and to preserve the zero-shot research question.

## Controlled variables

The following remain identical to Part A:

- three echelons;
- lead time 4;
- initial inventory and pipeline state;
- holding and backlog coefficients of 1;
- no fixed ordering cost;
- observation and action spaces;
- 200-period measured horizon;
- reward definition and learned checkpoints;
- deterministic evaluation;
- trace ordering and metric implementation.

Only the external demand sequence changes. Each method sees the same trace and initial condition within each domain.

## Training protocol

There is no additional RL training for the primary extension. It reuses the five HAPPO and five IPPO checkpoints selected in Part A. This prevents adaptation to the OOD domain from being confused with generalization.

The base-stock service parameter and any preprocessing constants are fixed using Merton training/validation data before Poisson test evaluation. The rolling statistics remain causal: at period `t`, they use only demand observed before `t` plus the separately seeded warm-up prefix.

## Evaluation protocol

1. Confirm and record distribution diagnostics for both test domains without using outcomes to alter the methods.
2. Evaluate every frozen learned checkpoint on all 20 Merton and all 20 Poisson traces.
3. Evaluate the frozen base-stock configuration on the same traces.
4. Use 200 periods and identical initial states for every method-domain pair.
5. Save trace-level raw outputs.
6. Compute paired OOD degradation for each seed and method:

   - absolute gap: `metric_OOD - metric_ID`;
   - relative cost gap: `(cost_OOD / cost_ID) - 1`;
   - analogous change in average fluctuation and amplification.

7. Estimate uncertainty across training seeds for learned policies and with a hierarchical bootstrap over seeds and traces. For the deterministic heuristic, bootstrap paired traces within each domain.

The Merton and Poisson files are not paired realizations of the same latent random numbers, so “paired” domain degradation refers to the same trained checkpoint evaluated on both fixed test sets, not trace-to-trace pairing across distributions.

## Evaluation metrics

Primary:

- published-scale mean cost per echelon per period;
- total system cost per period;
- relative OOD cost degradation;
- average demand fluctuation;
- fluctuation amplification and their OOD changes.

Secondary:

- holding versus backlog cost;
- average inventory and backlog;
- service/fill-rate proxy if it can be defined consistently from stored transitions;
- demand diagnostics and per-echelon/order variability.

## Expected computation

- No additional policy optimization.
- Learned-policy evaluation: 2 methods × 5 seeds × 2 domains × 20 traces × 200 periods = 80,000 environment steps.
- Heuristic evaluation: 2 domains × 20 traces × 200 periods = 8,000 measured steps, plus validation and warm-up generation.
- Evaluation cost is negligible relative to Part A training; exact wall time will be measured later.

## Interpretation limits

- One Merton-to-Poisson shift does not establish robustness to every demand process.
- The empirical means are close but not identical; results will include demand statistics and will not attribute all differences solely to volatility.
- The adaptive rolling statistics of base-stock differ structurally from frozen neural policies. It remains a useful operational comparator, but conclusions will distinguish online causal adaptation from learned-policy generalization.
- Failure to generalize does not imply failure under in-distribution retraining; retraining is outside this extension's primary scope.

## Phase 8 resource amendment

Before any final test outcomes were viewed, the learned-policy seed set was reduced symmetrically from five to `[0,1,2]` based on measured CPU runtime; see `docs/full_experiment_resource_plan.md`. The extension therefore reuses three selected HAPPO and three selected PaperPPO checkpoints, not five. The direction, intervention, methods, 20-trace protocol, and zero-shot rule are unchanged.

## Phase 10 execution gate

The realized first-200-period official test diagnostics are Merton mean 9.39125 and Poisson mean 9.996, as frozen in `results/extension/frozen_protocol.json`. This supersedes the preliminary approximate Merton mean above for interpretation, without changing the preregistered intervention. The current 10k-checkpoint snapshot is partial/approximate; formal extension results remain gated on the running Part A queue and validation-only checkpoint selection.
