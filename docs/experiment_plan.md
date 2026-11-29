# Consolidated Experiment Plan

## Scope and preregistration status

This document freezes the Phase 3 design. It authorizes no installation, source modification, or experiment execution.

- **Part A:** reproduce Figure 9(a), `M=3`, and the matching first row of Table 2 for the three-echelon serial system with Merton demand and no fixed ordering cost.
- **Part B:** evaluate zero-shot Merton-to-Walmart retail-demand shift using the same frozen Part A methods; this executed-protocol amendment is documented in `docs/extension_plan.md`.

Detailed rationale is in `reproduction_plan.md` and `extension_plan.md`. Machine-readable parameter and target-result records are in `paper_parameter_comparison.csv` and `original_paper_results.csv`.

## Experiment matrix

| ID | Part | Train demand | Test demand | Methods | RL seeds | Test traces | Purpose |
|---|---|---|---|---|---:|---:|---|
| R1 | Reproduction | Merton | Merton | HAPPO, IPPO, non-stationary base stock | 5 per RL method | 20 | Figure 9(a), `M=3`, and Table 2 row 1 |
| E1 | Extension | reuse R1 | Walmart/M5 retail demand | frozen HAPPO, frozen IPPO, frozen base stock | 10-seed means | external summary | zero-shot demand-shift robustness |

The formal seed set is `[0,1,2,3,4]`. A three-seed fallback is permitted only if runtime benchmarking shows that five seeds are infeasible, and the decision must be made before final results are inspected.

## Evidence hierarchy

When sources disagree, record both values rather than silently choosing one:

1. paper body and official electronic companion for published definitions/results;
2. pinned official repository (`a7e5a3e83e21565a5799483bc534e39635ec65dd`) for executable behavior;
3. project-owned choices for missing details.

The official repository remains immutable. Later wrappers, baselines, configuration, tests, and analysis must live outside `upstream/original_repository/`.

## Data partitions and leakage controls

| Partition | Purpose | May select parameters/checkpoints? | May appear in final metrics? |
|---|---|---:|---:|
| generated Merton training streams | RL optimization | yes, through training | no |
| independently generated Merton validation streams | checkpoint selection and base-stock `z` selection | yes | no |
| 20 official Merton traces | final Part A and ID Part B evaluation | no | yes |
| user-provided Walmart/M5 summary | final OOD Part B evaluation | no; frozen policies confirmed | yes; mean-only external evidence |

Requirements:

- use separate RNG objects/namespaces for training, validation, warm-up, and final test;
- record generator parameters and every seed;
- never select a checkpoint, `z`, stopping rule, scenario, or plotting range based on final test outcomes;
- sort demand filenames deterministically and hash the trace files;
- use common test trajectories and initial conditions across methods;
- do not combine validation and test traces after looking at results.

The paper's Appendix D selected base-stock `z=8` on test data. The project will not repeat that leakage. The published `z=8` configuration may be shown only as a labelled sensitivity/reference result.

## Configuration freeze

The exact parameters and discrepancies are tabulated in `paper_parameter_comparison.csv`. Core fixed settings are:

- `M=3`, `L=4`, horizon 200;
- `h_i=b_i=1`, no fixed order cost;
- initial inventory 10 and four pipeline entries of 10, from official code;
- actions `{0,...,20}`;
- recurrent actor/critic: two GRU layers, width 128;
- gamma 0.95, learning rate `1e-4`, PPO clip 0.2, entropy coefficient 0.01;
- HAPPO `alpha=0.5`; IPPO own-cost objective;
- five seeds and common 20-trace test sets.

Repository-only optimizer settings (15 PPO epochs, GAE lambda 0.95, one minibatch, value-loss coefficient 0.5, Huber loss, and ValueNorm) are adopted provisionally because the supplement does not specify them. They must be emitted into every run manifest.

## Required pre-run gates for Phase 4

No formal training may start until all gates pass:

1. isolated environment created without changing the user's existing environment;
2. upstream commit and clean status verified;
3. unit tests for inventory/backlog conservation, lead-time pipeline, action mapping, costs, observations, and deterministic reset;
4. reward-convention test covering paper-total versus official-mean behavior;
5. independent-PPO update test proving that HAPPO's sequential factor is absent;
6. base-stock implementation test against Appendix D formula;
7. corrected 200-period and legacy 199-period fluctuation tests;
8. sorted trace loading and trace hashes verified;
9. separate train/validation/test RNGs verified;
10. one short smoke run per learned method, followed by a runtime/throughput estimate;
11. formal seed count and maximum budget frozen before final outcomes are inspected.

Smoke outputs are diagnostic and must never be merged with formal results.

## Run records

Every formal run must retain:

- experiment ID, method, seed, timestamps, hostname/device;
- project commit and upstream commit;
- full resolved configuration, command, Python/package versions;
- demand generator parameters and trace hashes;
- stdout/stderr, checkpoint-selection history, wall time, environment steps;
- immutable best checkpoint and checksum;
- raw trace-level transition metrics and processed result files.

## Statistical analysis

- Learned-policy unit of replication: independent training seed.
- Demand traces are repeated test conditions, not substitutes for training seeds.
- Report mean, standard deviation, individual seed values, and 95% intervals.
- Use paired common-trace contrasts within a domain.
- Use hierarchical bootstrap over seed and trace for learned-method comparisons.
- Report the deterministic base-stock distribution over traces separately.
- Show absolute and relative differences from rounded paper targets; do not infer false precision from Figure 9's one-decimal labels.
- Report all completed preregistered runs, including failures; do not select favorable seeds.

## Primary result tables to produce later

1. Reproduction table: method, cost metrics, average fluctuation, amplification, seed interval, published target, absolute/relative gap.
2. OOD robustness table: method, ID metric, OOD metric, absolute gap, relative gap, interval.
3. Reproducibility table: configuration, seed, checkpoint step, runtime, status, artifact paths.

## Compute plan

- Part A: 10 RL training runs at a maximum of 3,000,000 transitions each; one inexpensive heuristic configuration after validation tuning.
- Part B: 88,000 measured evaluation transitions under the five-seed design, plus validation/warm-up work.
- Nominal total RL cap: 30,000,000 transitions; actual use may be much lower if the validated early-stopping rule triggers.
- Wall time remains unverified until the host benchmark. No paid compute or remote HPC is authorized.

## Stop conditions

Stop and update `PROJECT_STATUS.md` rather than improvising if:

- the supplement/code cannot support the planned baseline definition;
- runtime makes the preregistered design infeasible;
- a test reveals that a key environment or metric is semantically wrong;
- final test data have inadvertently been used for tuning;
- the upstream clone is not clean;
- a material parameter remains ambiguous enough to change the research question.

Any redesign after a stop condition requires a dated amendment explaining what changed and whether outcomes had already been observed.
