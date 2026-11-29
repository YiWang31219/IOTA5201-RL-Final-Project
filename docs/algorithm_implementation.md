# Phase 6 Algorithm and Baseline Implementation

Validation date: 2026-11-27 (Asia/Seoul)

## Outcome

All three methods required by the selected reproduction are implemented behind a common interface:

1. HAPPO, using the official implementation and official sequential-update procedure;
2. the paper's PPO baseline, implemented as independent per-actor PPO with local information and own-stage cost;
3. the paper's non-stationary base-stock policy for the no-fixed-cost scenario.

No formal training was run. Short rollouts of four periods, one PPO epoch, and one environment were used only to validate execution and parameter updates.

Final full regression:

```text
Ran 38 tests in 1.054s
OK
```

The 38 tests comprise 20 previously validated environment tests and 18 Phase 6 algorithm/baseline tests.

## Provenance

| Component | Provenance | Phase 6 handling |
|---|---|---|
| Actor and critic networks | Official `algorithms/actor_critic.py` | Imported unchanged |
| Policy wrapper/optimizers | Official `algorithms/happo_policy.py` | Imported unchanged |
| PPO clipped loss and critic update | Official `algorithms/happo_trainer.py` | Imported unchanged |
| GAE/return buffer | Official `utils/separated_buffer.py` | Imported unchanged |
| HAPPO randomized sequential update and correction | Official `runners/separated/base_runner.py` | `Runner.compute` and `Runner.train` called directly |
| HAPPO configuration adapter | Project-owned | `src/algorithms/on_policy.py` |
| Paper PPO independent-update adapter | Project-owned, reusing official PPO primitives | `src/algorithms/on_policy.py` |
| Unified method/evaluation interface | Project-owned | `src/algorithms/interface.py`, `evaluation.py` |
| Non-stationary base-stock | Project-owned from Supplement Appendix D | `src/baselines/base_stock.py` |

No upstream file was modified.

## Definition of the paper's PPO baseline

The article describes PPO as separately training each actor to minimize its own costs, without information sharing, while using the same training demand, neural-network structure, and hyperparameters as HAPPO. Under the frozen reproduction plan, “PPO” therefore means:

- one distinct actor and critic per supply-chain echelon;
- no parameter sharing;
- actor input is only the echelon's local observation;
- critic input is also only the same local observation;
- each agent's reward is its own raw negative stage cost;
- independent PPO clipped updates;
- no centralized critic;
- no HAPPO sequential importance-ratio correction.

This is equivalent to independent PPO in multi-agent terminology, but it is named `PaperPPOAlgorithm` in project code to make clear that it is the paper's stated PPO baseline. It is not centralized PPO, MAPPO, shared-policy PPO, or “HAPPO with only a local critic.”

The official repository has no packaged PPO runner. Its `HAPPO` trainer contains an ordinary PPO objective multiplied by a HAPPO factor. The project uses the same trainer with the factor fixed to one for every actor and update. Tests confirm every PaperPPO factor is exactly one.

## HAPPO implementation audit

### Actor and critic

- Three distinct actors and three distinct critics for the selected `M=3` setting.
- Actor input: local observation, dimension 7.
- Critic input: concatenated observations, dimension 21.
- Official MLP base with hidden width 128 and configured `layer_N=2`.
- Official two-layer GRU with width 128.
- Discrete categorical action head with 21 actions, corresponding to order quantities 0–20.
- Orthogonal initialization and separate Adam actor/critic optimizers.

### Action sampling

Training rollouts call the official categorical action sampler. Evaluation calls the official policy with `deterministic=True`, returning the modal action. Recurrent state is maintained per actor and reset at episode boundaries.

### Advantage and value estimation

- Official separated replay buffer.
- GAE with `gamma=0.95` and `lambda=0.95`.
- Optional official ValueNorm enabled in formal configurations.
- Final masks are zero at the exact 200-period terminal transition supplied by the validated environment adapter.

### PPO objective

- Official probability ratio `exp(new_log_prob-old_log_prob)`.
- Clipped surrogate with epsilon 0.2.
- Entropy coefficient 0.01.
- Clipped value loss, Huber loss, and value-loss coefficient 0.5 according to repository defaults.
- Formal configuration uses 15 PPO epochs and one minibatch.

### Sequential update and correction

The adapter directly calls the official `Runner.train` method:

1. sample a random permutation of agents;
2. initialize the correction factor to one;
3. update the first agent;
4. recompute its action log probabilities;
5. multiply the correction factor by the new/old action-probability ratio;
6. pass the accumulated factor to the next agent.

Functional tests recorded one factor per agent. The first factor was all ones, while a later HAPPO factor was measurably non-unit after the preceding actor update. This confirms the sequential correction path actually executed.

### Reward

HAPPO consumes the environment's code-faithful mixed reward:

`alpha * individual_reward + (1-alpha) * mean(stage_rewards)`.

For the selected reproduction, `alpha=0.5`. The paper equation instead uses total reward; that discrepancy remains explicit and is not changed in Phase 6.

## PaperPPO implementation audit

PaperPPO reuses the official actor, critic, categorical action distribution, replay buffer, GAE computation, clipped PPO loss, entropy term, value loss, recurrent architecture, initialization, and optimizer settings.

Its required differences from HAPPO are enforced by the adapter:

| Property | HAPPO | PaperPPO |
|---|---|---|
| Actor observation | local, dimension 7 | local, dimension 7 |
| Critic observation | joint, dimension 21 | local, dimension 7 |
| Reward | mixed own/system-mean | own raw stage cost |
| Update ordering | randomized sequential | independent per agent |
| Correction factor | accumulated new/old ratios | fixed to 1 |
| Parameter sharing | none | none |

Tests inspect critic-space dimensions, reward buffers, and factor inputs. HAPPO buffers contain the mixed environment reward; PaperPPO buffers contain each agent's raw reward.

## Non-stationary base-stock baseline

The no-fixed-cost paper experiment uses the non-stationary base-stock policy from Supplement Appendix D, not `(s,S)`.

For agent `i`, causal historical demand statistics over the last `H` observations are:

- rolling mean `mean_i`;
- population variance `variance_i` with divisor `H`.

The target is:

`target_i = L*mean_i + z*sqrt(L*variance_i)`.

The project defines inventory position at decision time as:

`inventory_position_i = on_hand_i + sum(all_pipeline_i) - backlog_i`.

The order is:

`ceil(max(target_i-inventory_position_i, 0))`, clipped to `[0,20]`.

The supplement does not specify integer rounding. `ceil` is a documented project choice that avoids intentionally undershooting the target. It can be changed explicitly to `nearest` or `floor` in configuration; it is never selected after viewing test outcomes.

Formal reference configuration:

- lead time 4;
- rolling window `H=40`;
- paper-reference `z=8`;
- action cap 20.

The paper selected `z=8` on test data. The configuration labels it as a reference only. Formal fair comparison must select `z` on independent validation traces.

### No future-demand leakage

The policy has no demand-trace input. It chooses an action from:

- current local inventory/backlog/pipeline observation;
- demand history available before the decision.

After the environment transition, the common evaluator calls `observe_transition` with the realized external demand for echelon 0 and realized downstream orders for upstream echelons. Tests show that different unknown future demands cannot change the current action.

## Unified interface and evaluation path

All methods implement:

- `reset_states()`;
- `act(observations, deterministic=True)`;
- `observe_transition(realized_demands)`;
- `update()`;
- `save(directory)`;
- `load(directory)`.

`run_evaluation_episode` uses this interface for learned and heuristic methods on the same validated environment and fixed trace. It never trains, never passes future demand, and records action, stage cost, reward, total cost, and horizon.

Learned methods additionally expose `collect_rollout`, which collects simultaneous multi-agent actions, writes agent-specific official buffers, computes GAE returns, and enables one subsequent update.

## Checkpoint format

HAPPO and PaperPPO checkpoints contain, per agent:

- actor parameters;
- critic parameters;
- actor optimizer state;
- critic optimizer state;
- ValueNorm state when enabled;
- exact algorithm configuration and model dimensions in metadata.

Loading rejects configuration or dimension mismatches. Tests save and restore both algorithms and verify identical deterministic actions after recurrent-state reset.

Base-stock checkpoints store configuration, independent warm-up histories, and current causal rolling histories. A restored policy produces the same next action.

## Configuration files

- `configs/algorithms/happo.json`
- `configs/algorithms/paper_ppo.json`
- `configs/baselines/nonstationary_base_stock.json`

The HAPPO and PaperPPO formal configs are identical except for method identity. This enforces the paper's same-architecture/same-hyperparameter comparison.

## Functional verification

Phase 6 tests cover:

| Requirement | Result |
|---|---|
| Model initialization | PASS |
| Local versus joint critic dimensions | PASS |
| Stochastic rollout action sampling | PASS |
| Deterministic action generation | PASS |
| Discrete action validity | PASS |
| Environment interaction | PASS |
| GAE/finite returns | PASS |
| Policy update | PASS; actor parameters changed |
| Finite losses/entropy/ratios/gradients | PASS |
| HAPPO sequential factor | PASS; later factor non-unit |
| PaperPPO independent factor | PASS; all factors one |
| HAPPO mixed versus PPO own reward source | PASS |
| Learned checkpoint save/load | PASS for both methods |
| Base-stock target/inventory position | PASS |
| Base-stock action clipping/normalization | PASS |
| No future-demand leakage | PASS |
| Base-stock checkpoint save/load | PASS |
| Unified evaluator | PASS for learned and heuristic methods |

Phase 6 added 18 tests; the complete suite contains 38 tests, all passing.

## Scope limits and next gate

- Only four-step/one-epoch smoke updates were run; no result is an experimental outcome.
- Formal five-environment, 200-step rollouts were not started.
- CPU throughput and full-update memory use remain to be benchmarked.
- Base-stock `z` validation selection and independent warm-up trace generation remain to be integrated into the formal experiment runner.
- The unified evaluator does not yet calculate the final 200-action bullwhip and confidence-interval outputs.
- Formal checkpoint selection, validation partitions, result manifests, and failure recovery are not yet implemented.

The methods are functionally ready. Before formal reproduction training, the next stage must add the complete experiment runner/metric pipeline, run a bounded CPU throughput smoke benchmark, and freeze the feasible seed/budget decision.
