# Phase 5 Supply-Chain Environment Validation

Validation date: 2026-11-26 (Asia/Seoul)

## Outcome

The selected three-echelon serial environment is validated for the reproduction and demand-shift extension. The project wrapper calls the authors' official `Env.state_update` directly; it does not reimplement the inventory, backlog, shipment, or pipeline transition equations.

Final test result:

```text
Ran 20 tests in 0.179s
OK
```

Command:

```powershell
$env:PYTHONNOUSERSITE='1'
$env:PYTHONDONTWRITEBYTECODE='1'
conda run -n iota5201-rl python `
  -m unittest discover -s tests -v
```

No PPO or HAPPO training was run. The upstream repository remained clean.

## Architecture and provenance

The implementation has three layers:

1. **Official transition logic:** `upstream/original_repository/envs/serial.py`, unchanged.
2. **Project-owned configuration/validation adapter:** `src/environments/serial_env.py`.
3. **Project-owned demand and configuration utilities:** `src/environments/config.py` and `src/environments/demand.py`.

The adapter centralizes parameters, injects seeded/fixed demand, validates actions, sorts test traces, and corrects the episode termination interface. Every inventory transition still executes the official `state_update` method.

Because the official module stores parameters in module-level globals, the adapter reapplies its immutable configuration before each transition. Formal vectorized runs must use one configuration per process; concurrently mixing different configurations in threads is unsupported.

## Validated mechanism

| Mechanism | Confirmed behavior | Validation |
|---|---|---|
| Topology | Serial chain indexed downstream to upstream: customer → echelon 0 → echelon 1 → ... → manufacturer. Manufacturer supply is unlimited. | Config and transfer tests |
| Demand generation | Merton training demand reproduces the official legacy NumPy call sequence for the same seed. Poisson demand is unbounded and may exceed order cap 20. | Exact-prefix and Poisson >20 tests |
| Inventory dynamics | End inventory is `max(I + arrival - new demand - previous backlog, 0)`. | Three-step hand calculation and balance test |
| Backorder dynamics | End backlog is `max(new demand + previous backlog - I - arrival, 0)`. | Three-step hand calculation and balance test |
| Pipeline inventory | Pipeline is FIFO. Index 0 arrives this period; actual upstream shipment/new manufacturer supply is appended; then the head is removed. | Lead-time test |
| Replenishment lead time | An order/shipment appended at period `t` becomes usable after exactly `L` transitions. | `L=2` constructed test |
| Initial inventory | 10 per stage in reproduction config, from official code rather than paper text. | Reset test/config inspection |
| Initial pipeline | Four entries of 10 per stage for reproduction. | Reset test/config inspection |
| Observation | `[inventory, backlog, previous downstream demand/order, L pipeline entries]`; dimension `L+3=7`; official normalization divides by 20. | Dimension/reset tests |
| Action | One integer order per stage in `[0,20]`, or a 21-entry one-hot/logit vector. | Dimension, mapping, and boundary tests |
| Ordering/shipments | Downstream orders become upstream demand immediately. Shipment is limited by upstream on-hand inventory plus its current arrival; manufacturer ships the most-upstream order in full. | Availability-limited transfer test |
| Holding cost | End-of-period on-hand inventory times stage holding coefficient. | Custom coefficient test |
| Backorder cost | End-of-period backlog times stage backlog coefficient. | Custom coefficient test |
| Raw reward | Negative holding, backlog, enabled ordering, and enabled fixed-order cost. Selected scenario uses holding/backlog only. | Cost tests |
| Training reward | Code-faithful default is `alpha*r_i + (1-alpha)*mean(r)`. Paper-total diagnostic is `alpha*r_i + (1-alpha)*sum(r)`. Evaluation returns raw stage reward. | Three reward-mode assertions |
| Episode termination | Project interface returns done after exactly 200 transitions and rejects an additional step until reset. | Termination test |

## Inventory and order balance

For stage `i`, the independently tested conservation identity is:

`I_after - B_after = I_before + pipeline_arrival - new_stage_demand - B_before`.

For echelon 0, `new_stage_demand` is external customer demand. For echelon `i>0`, it is the order placed by echelon `i-1`. Tests verify this identity at every stage for three consecutive periods.

For a non-manufacturer upstream stage, the shipment placed into its downstream neighbor's pipeline is:

`min(downstream order + existing upstream backlog, upstream inventory + upstream arrival)`.

A constructed case ordered 10 units from an upstream stage with only 1 on hand and 2 arriving. The program shipped 3 into the downstream pipeline and recorded upstream backlog 7, matching the manual result.

## Manual three-period calculation

Constructed parameters:

- two echelons;
- lead time 2;
- initial inventory `[5,5]`;
- initial pipeline `[[2,2],[2,2]]`;
- `h=b=1`, no fixed or variable ordering cost;
- external demand `[4,8,1]`;
- actions by period: `[3,4]`, `[6,1]`, `[0,0]`;
- `alpha=0.5`, official mean-reward convention.

| Period | External demand | Actions | Arrivals | End inventory | End backlog | End pipelines | Stage costs | Processed rewards |
|---:|---:|---|---|---|---|---|---|---|
| 0 | 4 | `[3,4]` | `[2,2]` | `[3,4]` | `[0,0]` | `[[2,3],[2,4]]` | `[3,4]` | `[-3.25,-3.75]` |
| 1 | 8 | `[6,1]` | `[2,2]` | `[0,0]` | `[3,0]` | `[[3,6],[4,1]]` | `[3,0]` | `[-2.25,-0.75]` |
| 2 | 1 | `[0,0]` | `[3,4]` | `[0,4]` | `[1,0]` | `[[6,0],[1,0]]` | `[1,4]` | `[-1.75,-3.25]` |

The program output matched every manually calculated inventory, backlog, pipeline, cost, reward, and termination value.

## Demand reproducibility and shared evaluation

- Training demand uses a local `numpy.random.RandomState`; it does not consume global NumPy state.
- Two environments with seed 123 generated identical Merton traces.
- Seeds 123 and 124 generated different traces.
- The project Merton generator exactly matched the first 20 values of the official generator at seed 777.
- A caller may inject the same immutable demand trace into HAPPO, IPPO, and heuristic environments regardless of their training seeds.
- Official files are loaded in sorted filename order, truncated to the declared 200-period horizon, and accompanied by SHA-256 hashes.
- The Merton directory contains 20 validated traces. The wrapper preserves only the first 200 values used by the selected experiment.
- The Poisson extension changes only the demand domain; inventory parameters and dynamics are identical to reproduction.

## Centralized configurations

### Reproduction

`configs/reproduction/serial_merton.json`

- `M=3`, `L=4`, horizon 200;
- initial inventory/pipeline 10;
- holding/backorder cost 1;
- order actions 0–20;
- Merton demand and official Merton test directory;
- `alpha=0.5`, official mean reward.

### Extension

`configs/extension/serial_poisson.json`

The extension config keeps topology, lead time, initial state, costs, observations, actions, reward, and horizon unchanged. It switches only the demand process and fixed test directory to stationary Poisson.

## Paper/code differences and handling

| Difference | Evidence | Handling |
|---|---|---|
| Paper reward uses total system cost; official code uses mean stage reward. | Paper equation versus `get_processed_rewards`. | Default remains `official_mean` for code-faithful reproduction; `paper_total` is explicit and tested, not silently substituted. |
| Official `done` condition is `step_num > episode_max_steps`. The runner executes exactly 200 steps, so done is never true. | `envs/serial.py`. | Project adapter returns done at `step_num >= episode_length` and blocks post-terminal steps. Core state dynamics unchanged. |
| Official environment accepts invalid integer actions. | No range validation before `state_update`. | Project adapter validates count, integer type, one-hot shape, and bounds before calling official logic. |
| Official training demand uses global NumPy RNG. | `envs/generator.py`. | Project generator uses a local legacy `RandomState`, preserving the same seeded sequence without cross-environment RNG interference. |
| Official test files use unsorted `os.listdir`. | `get_eval_data`. | Project loader sorts filenames and hashes raw files so all algorithms use identical order. |
| Official Merton generator returns 201 values when asked for length 200; runner consumes 200. | Generator loop plus initial state. | Project generator intentionally reproduces the official sequence and returns the consumed 200-value prefix. |
| Poisson demand can exceed 20, despite action/Merton cap 20. | Official generator and packaged stationary traces. | External demand is checked only for non-negativity; action bounds remain 0–20. |
| Initial inventory and pipeline values are not stated in the paper body. | Official code defaults only. | Config labels both values as official-code-derived. |
| Official bullwhip recording occurs after 199 actions. | `state_update` condition `step_num == eval_episode_len-1`. | Not altered inside inventory logic. The later project evaluator must compute both corrected 200-step and legacy 199-step metrics externally. |

## Test inventory

| Required test | Implemented test | Result |
|---|---|---|
| Environment reset | `test_environment_reset` | PASS |
| Observation dimension | `test_observation_dimension` | PASS |
| Action dimension | `test_action_dimension` | PASS |
| Action boundary | `test_action_boundaries` | PASS |
| Inventory balance | `test_inventory_balance_each_stage` | PASS |
| Lead time/pipeline | `test_lead_time_and_pipeline_inventory` | PASS |
| Holding/backorder cost | `test_holding_and_backorder_cost` | PASS |
| Reward calculation | `test_reward_calculation_modes` | PASS |
| Episode termination | `test_episode_termination` | PASS |
| Random-seed reproducibility | `test_same_seed_produces_same_training_trace` | PASS |

Additional passing tests cover one-hot action mapping, manual three-period dynamics, availability-limited order transfer, injected and default-cursor common fixed traces, different seeds, official generator parity, sorted/hashed official traces, Poisson demand above 20, and reproduction/extension parameter equality.

## Test summary

- Total: 20
- Passed: 20
- Failed: 0
- Errors: 0
- Skipped: 0
- Final regression runtime: 0.179 seconds

## Remaining limits and next gate

- The adapter is not yet wired into the official vector runner; doing so belongs to the later algorithm-integration phase.
- The official bullwhip accumulator remains unsuitable as the primary 200-period metric; a project evaluator is still required.
- Fixed ordering cost, price discount, and random shipping loss were not validated because they are outside the selected reproduction and extension.
- IPPO and non-stationary base-stock are not implemented in this phase.
- Training throughput and convergence remain unmeasured.

The validated environment is ready for project-owned runner integration and short non-formal algorithm smoke tests, but not yet for formal reproduction training.
