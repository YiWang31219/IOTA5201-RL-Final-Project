# Experiment Manifest

Status: Phase 10 completed at the user-approved external ten-seed mean-summary level. The local 1M queue was stopped; raw/per-seed Full artifacts remain unavailable. Final Part B is confirmed zero-shot Merton-to-Walmart without retraining or tuning.

## Research questions

### Part A - Reproduction

In the authors' serial three-echelon inventory environment, does official HAPPO reproduce the reported pattern of lower total cost and smaller bullwhip amplification than independent PPO under Merton demand, while remaining competitive with the non-stationary base-stock heuristic?

### Part B - Extension (finalized)

When policies trained only on the paper's Merton demand regime are frozen and evaluated without retraining under unseen demand regimes, does HAPPO retain its cost and bullwhip advantages over independent PPO and the heuristic?

## Evidence status legend

- `PAPER`: explicitly stated in the article body.
- `SUPPLEMENT`: official electronic companion now stored as `papers/Liu_et_al_E_Companion.pdf` and inspected in Phase 3.
- `REPO-README`: visible in the official repository README/example output.
- `REPO-TBD`: must be confirmed from official code/configs after acquisition.
- `PROJECT-PROPOSED`: a course-project design choice, not an author setting.

## Planned experiment matrix

| ID | Part | Purpose | Environment / intervention | Comparators | Primary metrics | Status |
|---|---|---|---|---|---|---|
| A0 | A | Configuration validation | Serial `M=3`; short, non-reportable runs | HAPPO, PPO, base stock | Environment invariants, deterministic seeding, output schema | Completed in Phase 8; diagnostic only |
| A1 | A | Core reproduction | Serial `M=3`, Merton demand, no fixed cost, `L=4`, `h=b=1` | HAPPO, independent PPO, non-stationary base stock | Total cost; per-echelon fluctuation; average fluctuation; upstream amplification | Selected |
| A2 | A | Reward-objective reproduction | Same as A1; sweep `alpha` | HAPPO variants | Total cost and confidence interval | Conditional on compute |
| A3 | A | Optional robustness reproduction | Same as A1; evaluate trained policy across paper's `h,b` grid | HAPPO, PPO, base stock | Cost ratios | Optional; explicitly not Part B |
| B1 | B | Final extension | Train on Merton only, freeze, test Walmart/M5 retail demand without retraining or tuning | Frozen HAPPO, frozen IPPO, frozen base stock | Mean cost degradation, supplied global-Bullwhip change, rank stability | Completed from user-provided ten-seed means; see `extension_plan.md` |
| B2 | B | Fallback extension | Inject observation delay/noise only at execution | Frozen HAPPO and PPO; heuristic where meaningful | Cost, bullwhip, service/backlog diagnostics | Use only if B1 duplicates prior work |

## A1 core reproduction specification

### Fixed paper-backed elements

- Serial periodic-review supply chain with `M=3` intermediate actors (`PAPER`).
- Discrete order actions and local observations defined by the paper's POMG (`PAPER`).
- Lead time `L=4` (`PAPER`).
- Holding cost `h^i=1` and backlog cost `b^i=1` for all actors (`PAPER`).
- No fixed ordering cost (`PAPER`).
- Merton jump-diffusion customer demand (`PAPER`, `SUPPLEMENT`); Appendix G parameters are recorded in `paper_parameter_comparison.csv`.
- Mixed HAPPO reward with `alpha=0.5` for `M=3` (`PAPER`).
- Evaluation on 20 demand traces (`PAPER`).
- Paper protocol repeats learned-policy training 10 times and reports means/confidence intervals (`PAPER`).

### Algorithms

- HAPPO: official implementation only unless a narrowly documented compatibility patch is necessary (`REPO-TBD`).
- Independent PPO: official baseline, matched to HAPPO on training demand, architecture, and hyperparameters as stated by the paper (`REPO-TBD`).
- Non-stationary base stock: the official repository has no implementation. Implement later as project-owned code from Supplement Appendix D (`H=40` and its stated rolling-statistic formula), with `z` selected on independent validation data rather than the paper's test-set enumeration.

### Published reference values (not exact-equality thresholds)

- Total cost: HAPPO 24.0, PPO 26.5, base stock 29.5 (Figure 9(a)).
- Average fluctuation: HAPPO 0.742, PPO 0.804, base stock 0.687 (Table 2).
- Upstream amplification: HAPPO 91.51%, PPO 114.9%, base stock 71.26% (Table 2).

### Reproduction criteria to preregister before full runs

After exact settings are recovered and a smoke benchmark measures variance/compute, freeze numerical tolerances. At minimum, a successful qualitative reproduction should require:

1. HAPPO mean total cost lower than PPO under matched evaluation traces.
2. HAPPO mean total cost lower than the reported heuristic implementation under the matched protocol.
3. HAPPO upstream amplification lower than PPO.
4. Raw per-seed results and uncertainty intervals are retained; any disagreement is reported, not tuned away.

No tolerance is fixed in this stage because exact settings and runtime variance remain unknown.

## A2 alpha study

- Candidate values must first be recovered from the official experiment configuration (`REPO-TBD`); do not invent the sweep grid from the figure.
- Test the paper claim that the best cost occurs at an interior `alpha` and that `alpha=0.5` is best for `M=3`.
- Use common demand traces and the same number of training seeds for all values.
- Do not select the winning `alpha` on the final evaluation traces.

## B1 extension: demand-regime shift without retraining

### Hypothesis

CTDE may learn policies that coordinate more effectively under the training distribution, but it is unknown whether that coordination is more or less robust than independent PPO when demand dynamics shift. The extension tests both economic robustness and bullwhip robustness.

### Proposed protocol

1. Train HAPPO and PPO on exactly the A1 Merton distribution.
2. Select checkpoints using only in-distribution validation data.
3. Freeze all learned weights and normalization statistics.
4. Evaluate every frozen policy on common held-out traces from:
   - in-distribution Merton (control);
   - Merton with changed jump intensity and/or volatility;
   - mean-matched i.i.d. Poisson demand;
   - a clearly documented M5-derived demand segment if licensing/data availability permits.
5. Use multiple severity levels chosen before the final run.
6. Report absolute performance and degradation relative to each policy's in-distribution baseline.

### Fairness decisions requiring later confirmation

- Match mean demand across synthetic regimes where possible so that volatility/tail changes, not scale alone, drive the result.
- Use identical trace sets for all policies.
- Report two heuristic treatments if relevant: frozen parameters (strict deployment shift) and recalibrated parameters (operationally adaptive benchmark). Do not merge them.
- Do not retrain or fine-tune learned policies in B1.
- Keep cost coefficients and lead time fixed at A1 values to isolate demand shift.

### Metrics

- Mean total cost and uncertainty interval.
- Relative cost degradation from in-distribution evaluation.
- Per-echelon fluctuation, average fluctuation, and upstream amplification.
- Mean inventory and backlog by echelon as diagnostics (project-added, not headline paper metrics).
- Optional service/fill-rate metric only after its definition is fixed and verified against environment dynamics.

### Novelty check gate

B1's executed amendment passes the novelty gate because the intervention is not merely use of Walmart data: it is confirmed deployment of frozen Merton-trained policies on Walmart without retraining or tuning. The earlier Poisson design is archived in `docs/archive/extension_plan_poisson_frozen.md`.

## B2 fallback: delayed/noisy local observation at execution

- Freeze A1 policies.
- Add a preregistered delay or measurement-noise process to selected local observation components during evaluation only.
- Preserve true environment dynamics and compute costs from true state.
- Compare degradation of HAPPO and PPO under identical corruptions.
- This differs from the paper's limited-information study, which changes information available to the critic during training rather than corrupting deployed local observations.

## Randomness and evaluation policy (future stages)

- Record training seeds, environment seeds, evaluation-trace IDs, and checkpoint-selection rule.
- Use paired evaluation traces across policies.
- Separate training/validation/evaluation generators and data.
- Default target is the paper's 10 training repetitions; if compute makes this infeasible, set a smaller budget before full runs, justify it, and report wider uncertainty.
- Never discard failed or unfavorable seeds without an objective, logged failure criterion.

## Required artifacts per reportable run

- Immutable configuration snapshot.
- Git commit hashes for official and project code.
- Environment/dependency lock information.
- Exact command and working directory.
- Start/end time and hardware summary.
- Stdout/stderr log.
- Checkpoint(s) and checkpoint-selection record where feasible.
- Raw episode/trace-level metrics.
- Scripted aggregation output and figure/table source data.
- Short deviation note relative to the paper.

## Known missing parameters (must not be guessed)

- Merton jump-diffusion parameters from Appendix G are verified: `mu=5e-5`, `sigma=1e-2`, `lambda=15`, `ell1=10`, `ell2=0`, `ell3=0.01`.
- Exact demand-trace generation seeds/splits.
- Full neural-network and optimizer configuration associated with each published figure.
- Exact stopping/checkpoint-selection procedure.
- Exact confidence-interval construction.
- Non-stationary base-stock implementation details from Appendix D.
- Mapping between official repository configs and published experiments.
- Whether repository README defaults (`episode_length=200`, 3M environment steps, seeds 0-9, etc.) are publication settings or examples.

## Current-stage stop condition

Do not relaunch the stopped local queue without explicit user authorization. Preserve the local 10k Poisson snapshot as historical partial evidence and keep it separate from the final external Merton/Walmart mean results.

## Phase 11 reporting package (2026-11-29)

The machine-readable authoritative experiment inventory is `results/experiment_manifest.csv`. It contains 34 grouped/individual records covering the final external Merton/Walmart summaries, local partial reproduction and Poisson diagnostics, Smoke/Pilot evidence, the interrupted 1M task, and tasks that were never run. Only the six external method/domain mean rows have `included_in_final_analysis=true`.

The final outcome tables are generated by `scripts/aggregate_phase11.py`. The final figures are generated by `scripts/plot_results.py` and mapped to input CSVs in `figures/figure_manifest.csv`. Data-quality checks are recorded in `results/phase11_data_audit.csv`.

No seed-level rows were fabricated from summary means. The two files named `per_seed_results.csv` are compatibility manifests with one mean-summary row per method and an explicit `per_seed_available=false` field. Standard deviations and confidence intervals are unavailable. The local three-seed 10k rollout-reward curves are retained in `results/reproduction/training_curves_summary.csv` only for diagnostic visualization and are excluded from reportable performance aggregation.
# Phase 8 resource amendment (2026-11-28)

Pilot benchmarking on the actual CPU host measured 67.503 transitions/s for HAPPO and 69.248 transitions/s for PaperPPO with the formal five-environment, 200-step, 15-epoch update. The original five-seed, 3M-cap matrix would require approximately 121.90 sequential CPU hours. Before any final test outcomes were viewed, the resource-contingent fallback was therefore frozen to seeds `[0,1,2]`.

Formal training is staged: all six learned runs first receive 1M transitions, with checkpoints every 100k. If either method's across-seed mean validation cost improves by at least 2% from its best checkpoint at or before 500k to its best checkpoint after 500k, all six runs continue symmetrically to the 3M cap. Checkpoints are selected only by independent Merton validation average system cost. Official Merton and Poisson test traces remain unavailable for tuning.

This amendment is based only on Smoke/Pilot validation artifacts. No Full run or final test evaluation occurred.

## Phase 9 execution snapshot (2026-11-28)

The protocol was frozen before Phase 9 learned training in `results/reproduction/frozen_protocol.json`. Validation seeds are 90000–90019; official Merton test file names and hashes are immutable. Learned seeds are 0,1,2.

Base-stock warm-up histories use independent Merton seeds 89000–89002. Validation-only selection over `z={0,1,2,4,6,8,10}` selected `z=4`; this choice was frozen before the official Merton baseline test.

A 10k-transition executable subset completed for both learned methods and all three seeds. It is classified partial/approximate and is only 1% of the mandatory 1M stage. Its outputs populate the current requested CSV snapshot but are not final reproduction evidence.

The six-task 1M local queue was launched sequentially. At the recorded snapshot, HAPPO seed 0 is running, five tasks are not run, and no task has failed. Live status is authoritative at `results/reproduction/full/queue_status.json`. Learned final test evaluation is forbidden until queue completion and validation-only checkpoint selection. No Extension run occurred.

## Phase 10 partial extension snapshot (2026-11-28)

The approved B1 scope remains only Merton-trained frozen-policy evaluation on the official stationary Poisson data. No cost-sensitivity or lead-time experiment was added. Because formal Part A checkpoints do not yet exist, Phase 10 ran the executable three-seed 10k subset and classified it `partial_approximate_10k_zero_shot`; it is not a Full extension result.

The 20 Merton and 20 Poisson trace names/hashes and pooled demand diagnostics were frozen in `results/extension/frozen_protocol.json`. The actual first-200-period means are 9.39125 for Merton and 9.996 for Poisson; the plan's preliminary Merton value of approximately 9.92 is superseded for this fixed test subset.

HAPPO and PaperPPO seeds 0,1,2 reused their Phase 9 10k checkpoints without retraining. BaseStock-z4 reused the configuration selected only on Merton validation. All methods used the same ordered 20 Poisson hashes; existing Merton evaluations were reused without recomputation. This superseded snapshot is preserved in `results/extension/partial_10k/aggregate_snapshot/` and `docs/archive/extension_findings_partial_poisson.md`.

At this partial budget, OOD mean system cost per period is 1000.7173 ± 950.9144 for HAPPO, 481.5054 ± 284.4555 for PaperPPO, and 71.3065 for the single frozen Base-stock configuration. OOD bullwhip is 0.3136 ± 0.1355, 0.4687 ± 0.1708, and 0.4993 respectively. These values must not be substituted for the pending formal 1M-or-3M checkpoint results.

This Poisson status was superseded on 2026-11-29 by the user-confirmed Merton-to-Walmart zero-shot summary protocol.

## Phase 10 final external extension (2026-11-29)

The user confirmed that the Walmart column uses the same frozen Merton-trained policies without Walmart retraining or test-time tuning. The table contains means across ten seeds. At the user's direction, mean-only reporting is accepted; unavailable SD/CI and per-seed values remain explicitly `not_available`.

Walmart mean costs are Base Stock 43.745, PPO 49.088, and HAPPO 35.231. Supplied global Bullwhip values are 1.154, 1.221, and 1.274 respectively. HAPPO has the lowest cost but the highest global Bullwhip, establishing a descriptive cost–Bullwhip trade-off. Final tables are in `results/extension/summary.csv`; detailed interpretation is in `docs/extension_findings.md`.

