# Official Repository Analysis

Inspection date: 2026-11-25 (Asia/Shanghai)

Scope: static inspection only. Dependencies were not installed, source files were not modified, and training/evaluation was not executed. All 28 Python files parsed successfully with Python's AST parser.

## Executive summary

The repository is a compact, runnable-looking HAPPO training implementation with two custom inventory environments and evaluation embedded in the training loop. It is useful as the upstream foundation, but it is **not a complete reproduction package for the paper**.

Present:

- HAPPO actor/critic, trainer, sequential agent update, replay buffers, and recurrent layers.
- Three-echelon serial supply-chain environment.
- Six-agent, two-source-by-three-echelon network environment.
- Synthetic Merton and stationary Poisson demand generators.
- Fixed Merton/stationary/network evaluation traces.
- Integrated deterministic evaluation, bullwhip statistic, checkpoint saving, and TensorBoard logging.

Absent:

- A distinct PPO/IPPO implementation and ready-to-run baseline configuration.
- Non-stationary base-stock and `(s,S)` policies.
- DI, CDI, and TBS network heuristics.
- Real-life/M5 demand data.
- Dedicated scripts/configs for the paper's optimality, alpha sweep, sensitivity, information-sharing, price-discount, shipping-loss, and figure-generation experiments.
- Evaluation-only command, tests, published checkpoints, raw results, and plotting/aggregation scripts.
- An explicit software license.

## Repository layout

```text
upstream/original_repository/
|-- README.md                    setup/run overview and sample console output
|-- requirements.txt            five exact dependency pins
|-- config.py                    algorithm/training CLI defaults
|-- train_env.py                 only top-level training entry point
|-- algorithms/
|   |-- actor_critic.py          local actor and centralized/local critic
|   |-- happo_policy.py          policy wrapper and optimizers
|   |-- happo_trainer.py         PPO loss and HAPPO per-agent update
|   `-- utils/                   MLP/CNN/GRU/action-distribution utilities
|-- runners/separated/
|   |-- base_runner.py           policies, trainers, buffers, sequential update, save/restore
|   `-- runner.py                rollout, logging, embedded evaluation, early stopping
|-- envs/
|   |-- env_wrappers.py          in-process vector wrappers; selects active environment by import
|   |-- serial.py                serial supply-chain environment
|   |-- net_2x3.py               2 actors x 3 echelons network environment
|   |-- generator.py             Merton and stationary Poisson generators
|   `-- template.py              skeleton for a custom environment
|-- utils/                       buffers, value normalization, PopArt, utilities
`-- test_data/
    |-- test_demand_merton/      20 traces, 402 integers each
    |-- test_demand_stationary/  20 traces, 200 integers each
    `-- test_demand_net/         2 channels x 20 traces, 201 integers each
```

The tracked tree also contains 58 Python 3.6/3.8 `.pyc` files. These are not required source and should not be trusted as authoritative over the `.py` files.

## Main call graph

```text
train_env.py
  -> config.get_config()
  -> envs.env_wrappers.SubprocVecEnv / DummyVecEnv
       -> envs.serial.Env (default)
       -> envs.net_2x3.Env (manual import switch)
       -> envs.generator for training demand
       -> test_data/* for evaluation demand
  -> runners.separated.runner.CRunner
       -> base_runner.Runner
            -> one HAPPO_Policy per agent
                 -> Actor(local observation)
                 -> Critic(joint or local observation)
            -> one HAPPO trainer and replay buffer per agent
       -> run(): evaluate -> collect rollout -> compute returns -> sequentially update agents
       -> eval(): deterministic actors on all fixed evaluation traces
       -> save(): actor/critic state dictionaries for the current best evaluation reward
```

Despite its name, `SubprocVecEnv` does not create subprocesses. It creates a Python list of environments and steps them sequentially in the current process.

## Important modules and actual behavior

### `train_env.py`

- Parses `config.py`, chooses CUDA only if both requested and available, and loops over the default seeds `0..9`.
- Seeds NumPy and PyTorch but not Python's `random`; this matters when random shipping loss is enabled.
- Creates five training environments and one evaluation environment by default.
- Writes outputs under `upstream/results/...`, one directory per seed.
- Appends summary reward/bullwhip numbers to `seed_results.txt`.
- Has no evaluation-only mode. Supplying `model_dir` restores weights, but `runner.run()` still enters training.

### HAPPO implementation

- Each agent has its own actor, critic, optimizers, trainer, and buffer; policies are heterogeneous/non-shared.
- Actors consume local observations; critics consume concatenated observations when `use_centralized_V=True`.
- Actor and critic use an MLP base and a GRU by default (`use_naive_recurrent_policy=True`, two recurrent layers).
- `base_runner.train()` randomizes agent update order and propagates the product of action-probability ratios as HAPPO's sequential correction factor.
- `happo_trainer.py` implements clipped PPO policy/value losses, entropy regularization, GAE-compatible returns, and value normalization.
- Only `algorithm_name='happo'` is accepted. There is no separate PPO trainer class.

### Serial environment

Default constants:

| Parameter | Code default |
|---|---:|
| Agents/echelons | 3 |
| Holding/backlog coefficients | 1 / 1 |
| Initial inventory / pipeline order | 10 / 10 |
| Lead time | 4 |
| Discrete action count | 21 (`0..20`) |
| Observation dimension | 7 (`L+3`) |
| Episode length | 200 |
| Alpha | 0.5 |
| Training/evaluation demand | generated/fixed Merton |
| Fixed cost | disabled; coefficient 5 when enabled |
| Price discount | disabled |
| Random shipping loss | disabled; nominal maximum loss 0.1 |

The environment implements inventory/backlog updates, upstream inventory constraints, pipeline orders, normalized local observations, and optional fixed-cost/discount/shipping-loss branches. These settings are module constants, not CLI configuration.

### Network environment

- Six agents: two per echelon across three echelons.
- Each discrete action `0..24` maps to a pair of source orders, each in `0..4`.
- Pipeline logic implements the second source with a shorter effective delay by adding it to pipeline index 1, while the normal source traverses the full four-position pipeline.
- Defaults: holding/backlog 1, initial inventory/order 2, `LEAD_TIME=4`, episode length 200, `alpha=0.75`, ordering costs 0.1/0.2.
- Activation requires manually changing the import in `envs/env_wrappers.py` and changing `num_agents` from 3 to 6.

### Evaluation

- Evaluation is embedded in training and runs every five training episodes by default.
- Actions are deterministic during evaluation.
- All 20 fixed traces are evaluated, but only the first 200 steps are consumed.
- The returned “average reward” is the mean of raw per-agent, per-period rewards across traces and time, not an explicit sum of total system cost.
- Bullwhip output is the mean coefficient of variation of each actor's own order actions over evaluation traces.
- The statistic is captured when `step_num == 199`, so it omits the 200th action even though the evaluator executes 200 steps.
- The best model is saved when average evaluation reward improves after episode 0; early stopping occurs after repeated non-improvements.

### Demand data

- Merton evaluation: 20 files, 402 values per file, range 0-20, overall mean approximately 9.92. The current evaluator consumes only the first 200 values.
- Stationary evaluation: 20 files, 200 values per file, range 1-24, overall mean approximately 10.00.
- Network evaluation: two directories of 20 files; each file has 201 values in range 0-4. Only 200 values are consumed.
- File order is obtained with unsorted `os.listdir`. For the network, the two channel directories are listed independently and paired by positional index, which is not guaranteed to pair equal filenames on every filesystem.
- No M5/real-life demand is present.

## Default algorithm configuration

Important `config.py` defaults:

| Group | Defaults |
|---|---|
| Training budget | 3,000,000 environment steps; 5 rollout environments; 200 steps/rollout |
| Seeds | `[0,1,2,3,4,5,6,7,8,9]` |
| Network | hidden size 128; 2 MLP layers; ReLU; orthogonal initialization |
| Recurrence | naive recurrent policy enabled; 2 recurrent layers |
| Optimizer | actor LR `1e-4`; critic LR `1e-4`; epsilon `1e-5`; weight decay 0 |
| PPO | 15 epochs; clip 0.2; one minibatch; entropy 0.01; value loss 0.5 |
| Returns | gamma 0.95; GAE lambda 0.95; Huber loss; ValueNorm enabled |
| Evaluation | enabled; every 5 episodes; 10 warmup evaluations/no-improvement threshold 10 |
| Device | CUDA requested by default; deterministic cuDNN requested |

Several boolean flags use counterintuitive `argparse` definitions (`store_false` with a `True` default, or `store_true` with a `True` default). Configuration must therefore be verified from the printed namespace for every run.

## Paper-to-repository coverage

| Paper component | Repository status | Finding |
|---|---|---|
| HAPPO / CTDE | Present | Core actor/critic/trainer and sequential update are implemented. |
| Recurrent GRU actor/critic | Present | Default naive recurrent policy uses two GRU layers. |
| Serial environment | Present | Default environment and core dynamics are available. |
| 2x3 network environment | Present | Requires manual import/agent-count switch. |
| Independent PPO baseline | Partial / not packaged | Local-critic mode can approximate an IPPO-style critic, but the runner still uses HAPPO's randomized sequential update/factor; no PPO baseline script/config is supplied. |
| Non-stationary base-stock | Missing | No implementation found. |
| Non-stationary `(s,S)` | Missing | No implementation found. |
| DI / CDI / TBS | Missing | No network heuristic implementation found. |
| Merton demand | Present | Generator and 20 fixed evaluation traces are included. |
| Stationary Poisson demand | Present | Generator and 20 fixed traces are included; class name is misspelled `stationary_possion`. |
| M5/real-life demand | Missing | No data loader or trace files found. |
| Fixed cost | Partial | Boolean branch and coefficient exist; no experiment driver. |
| Price discounts | Partial | Step-discount branch exists; no Appendix-G driver/config. |
| Random shipping loss | Partial | Branch exists but has reproducibility/type issues noted below. |
| Alpha sweep | Missing as experiment | Alpha is a source constant; no sweep script/config. |
| Lead/cost sensitivity | Missing as experiment | Constants can be edited manually; no grid runner or result aggregator. |
| Information-sharing variants | Mostly missing | Central versus local critic toggle exists; centralized actor and neighbor-limited critic variants do not. |
| Optimality tests | Missing | No dedicated simplified environments or comparison scripts. |
| Evaluation traces | Present in part | Synthetic traces only. |
| Published results/checkpoints | Missing | None tracked. |
| Plot/table generation | Missing | No analysis/visualization scripts. |

## Paper settings versus code defaults

### Matches or close matches

- Serial `M=3`, `L=4`, `h=b=1`, action space `0..20`, 200-step horizon, Merton demand, 20 evaluation traces, and `alpha=0.5` match the selected main-paper setting.
- The default 10 seeds correspond to the paper's 10 repeated learned-policy trainings.
- The default actor has local input and the critic has concatenated observations, consistent with CTDE.
- Fixed cost coefficient 5 and the presence of price-discount/shipping-loss variants match paper concepts.

### Material differences or ambiguities

1. **Mixed reward scaling.** The paper defines a mixture with total system cost. Code uses `alpha * individual_reward + (1-alpha) * mean(all_rewards)`, not the sum. For `M>1`, this changes the relative weighting associated with a stated `alpha`.
2. **Reported cost metric.** The evaluator returns mean reward over agents and time, whereas the paper describes overall system cost. A factor-of-`M` convention or other aggregation difference must be resolved before comparison.
3. **Network alpha.** Paper reports `alpha=0.625`; code defaults to `0.75`.
4. **Network ordering costs.** Paper reports normal/expedited costs 0.5/1; code uses 0.1/0.2. The ratio matches but the absolute scale is five times smaller.
5. **Network lead times.** Paper explicitly states normal/expedited lead times 4/2. Code exposes only `LEAD_TIME=4`; the expedited delay is implicit in pipeline-index manipulation rather than separately configured.
6. **PPO baseline.** The paper reports separately trained PPO actors. No exact ready-to-run reproduction of that baseline is provided.
7. **Heuristics and real data.** All traditional policies and M5 data used in paper comparisons are absent.
8. **Information-sharing studies.** The paper's centralized execution and neighbor-limited training variants are not implemented as packaged options.
9. **Bullwhip statistic.** Code measures each policy agent's own order-action coefficient of variation and records it after 199 steps; paper terminology/formula refers to demand faced by an echelon over the finite horizon. Indexing and horizon must be reconciled.
10. **Demand file lengths.** Merton files contain 402 values but the default evaluator consumes 200, with no documented reason or train/test split.
11. **Initial state.** Code initializes every serial actor with inventory 10 and four pipeline orders of 10; the main paper body does not specify this typical-experiment initialization.

## Modules suitable for direct reuse

Reuse should mean “import or wrap while preserving upstream unchanged,” not copy-editing the clone.

- HAPPO network components in `algorithms/`, after a smoke compatibility test.
- Sequential HAPPO update logic in `runners/separated/base_runner.py`.
- Replay buffer, GAE/return calculation, ValueNorm, and neural-network utilities.
- Serial environment dynamics as the starting reference for the selected reproduction, after explicit validation tests for state transitions, reward aggregation, horizon, and metrics.
- Merton generator and fixed synthetic evaluation traces, with the exact source parameters documented.
- Model save/restore format for upstream-compatible checkpoints.
- Environment template as an interface reference.

## Modules likely requiring project-owned wrappers or corrections

Do not edit the upstream clone. Implement changes in a separate project-owned layer and document every deviation.

- Configuration: expose environment constants as immutable run configs; fix ambiguous booleans and seed parsing.
- Environment selection: replace manual import editing with an explicit environment choice and agent-count validation.
- Evaluation: add evaluation-only entry point, correct/clarify cost aggregation and the 199/200-step bullwhip horizon, sort trace filenames, and save trace-level metrics.
- Baselines: implement exact independent PPO behavior and traditional policies from verified sources/supplement.
- Experiment drivers: alpha sweep, sensitivity grids, fixed-cost/discount/loss variants, and reproducible result aggregation.
- Output handling: prevent accidental model/log overwrite and record configs/commits/seeds with every run.
- Reproducibility: seed Python `random` and separate training/evaluation RNGs.
- Compatibility: make checkpoint loading explicit about device mapping and newer PyTorch behavior.

## Potential defects and execution risks

These are static findings; they have not yet been confirmed by executing the code.

- `--seed` is declared `type=int` but defaults to a list. Supplying one seed on the CLI produces an integer that `for seed in seeds` cannot iterate.
- Several flags cannot express both states naturally: for example, evaluation and naive recurrence default `True` while using `store_true`; CUDA and centralized value use `store_false` with default `True`.
- If all planned episodes finish without early stopping, `runner.run()` reaches the end without returning `(reward, bw)`, causing unpacking failure in `train_env.py`.
- Evaluation metrics are recorded at step 199 although 200 steps are executed.
- Environment done flags use `step_num > 200`, so they never become true during the normal 200-step runner loop.
- The random-loss branch calls `random.randint(0, LOST_RATE*100)` with a floating upper bound (`10.0`), which is unsafe on modern Python, and Python `random` is not seeded.
- Network observation code uses negative action indexes for the first echelon and appears to feed the most-upstream actions where external customer demand would be expected; this needs semantic validation.
- The non-normalized network observation branch contains the misspelled attribute `self.backlrecord_staog`, which will raise an error if that branch is used.
- Network evaluation independently lists two demand directories without sorting, risking mismatched paired traces.
- Relative paths such as `./test_data/...` require running from the repository root.
- Reusing the same seed directory appends summaries and overwrites best model files without a fresh run identifier.
- `num_agents` is not checked against the active environment, so a manual environment switch can fail later with shape/index errors.
- `DummyVecEnv` always creates one environment but stores `n_rollout_threads` as `num_envs`; non-default evaluation thread counts are not supported consistently.
- No unit tests validate environment conservation laws, backlog transitions, reward definitions, action mapping, or evaluation metrics.

## Python/PyTorch/CUDA/OS compatibility

### Declared upstream environment

- README: Windows and Linux, Python 3.8.
- Exact pins: NumPy 1.23.4, PyTorch 1.13.0, absl-py 1.3.0, Gym 0.26.2, tensorboardX 2.5.1.
- No CUDA toolkit/driver version, wheel index, Conda specification, lockfile, or container is supplied.

### Current host snapshot (inspection only)

- Windows 10 x86-64.
- Python 3.9.7 from the inspected host base environment.
- Installed metadata: NumPy 1.23.5, PyTorch 2.1.2+cu118, Gym 0.26.2, absl-py 2.1.0; tensorboardX absent.
- `nvidia-smi` was not available, so GPU execution is not currently evidenced even though the installed PyTorch build is CUDA-tagged.

### Risks

- The current host does not match the declared Python/dependency versions and is missing `tensorboardX`; the upstream entry point cannot be assumed runnable as-is.
- PyTorch 1.13.0 is old enough that wheel/CUDA availability must be checked for the chosen Python and platform before environment creation.
- Newer PyTorch versions can change checkpoint-loading and deterministic behavior; use an isolated environment and test before deciding whether to retain 1.13 or port.
- The code's custom wrapper avoids much of Gym 0.26's changed `reset/step` API, but the project still depends on legacy `gym` spaces and should not be silently swapped to Gymnasium.
- Committed `.pyc` files span Python 3.6 and 3.8 and should be ignored, not executed or used as compatibility evidence.
- Path construction and manual source import switches are fragile but nominally usable on both Windows and Linux when launched from the repository root.

## Main training and evaluation entry points

- Official training command: `python train_env.py` from the upstream repository root.
- Environment selection: edit the import in `envs/env_wrappers.py` and ensure `config.py --num_agents` matches. This is an upstream design, not a recommended project workflow.
- Evaluation: `CRunner.eval()` is called automatically during training. There is no standalone official evaluation command.
- Checkpoint loading: `--model_dir PATH` loads `actor_agentN.pt` and `critic_agentN.pt`, but the same command then continues into training.

## Recommended next-phase gate

Before any full training:

1. Obtain/inspect the supplemental appendices if possible.
2. Create a project-owned compatibility environment; do not install into or mutate the user's current Anaconda environment.
3. Add non-training validation tests for serial dynamics, reward scaling, metric horizon/indexing, demand loading, and deterministic seeding.
4. Decide and document the exact cost aggregation convention required to compare with Figure 9/Table 2.
5. Implement/wrap the missing PPO and heuristic baselines from verified definitions.
6. Run only a minimal smoke test after the above decisions, preserving the upstream clone unchanged.
