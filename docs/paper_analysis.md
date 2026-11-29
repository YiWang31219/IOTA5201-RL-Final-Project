# Paper Analysis

## Bibliographic record and sources

- Xiaotian Liu, Ming Hu, Yijie Peng, and Yaodong Yang, “Multi-Agent Deep Reinforcement Learning for Multi-Echelon Inventory Management,” *Production and Operations Management*, 34(7), 1836-1856. DOI: [10.1177/10591478241305863](https://doi.org/10.1177/10591478241305863).
- The article states “Date received 29 June 2023; accepted 2 October 2024 after three revisions”; it was first published online in late 2024 and appears in the 2025 volume/issue.
- Local open-access PDF: `papers/Liu_et_al_Multi_Agent_DRL_Multi_Echelon_Inventory.pdf`.
- Official code: [authors' GitHub repository](https://github.com/xiaotianliu01/Multi-Agent-Deep-Reinforcement-Learning-on-Multi-Echelon-Inventory-Management).
- Evidence boundary: the 21-page article body and the official 10-page electronic companion (Appendices A-I) were obtained, read, and visually checked. Local supplement: `papers/Liu_et_al_E_Companion.pdf`.

## Research problem

The paper studies decentralized inventory ordering in multi-echelon supply chains where real-time information cannot be fully shared across firms or stages. Existing centralized DRL approaches assume a “central control tower” that observes and controls the entire system. Fully independent agents, however, face a non-stationary learning problem and cannot coordinate effectively.

The central questions are:

1. Can multi-agent DRL with centralized training and decentralized execution (CTDE) reduce total supply-chain cost in serial and networked multi-echelon systems?
2. Does upfront information sharing during centralized training reduce the bullwhip effect when execution later uses only local observations?
3. What reward objective should each actor optimize: its own cost, total system cost, or a mixture?

## Main contributions

1. Formulates serial and general supply-chain-network inventory problems as partially observable Markov games (POMGs).
2. Applies heterogeneous-agent proximal policy optimization (HAPPO), a CTDE algorithm suited to heterogeneous actors.
3. Introduces and analyzes a mixed reward objective controlled by `alpha`, showing a finite-simulation bias-variance trade-off between system alignment and lower-variance agent-specific returns.
4. Numerically shows that HAPPO reduces overall cost relative to independent PPO and heuristic policies and produces a smaller bullwhip effect than independent PPO.
5. Studies robustness and mechanisms through optimality checks, information-sharing variants, lead-time and cost sensitivity, fixed costs, price discounts, random shipping loss, non-stationary/real demand, and a more complex supply-chain network.

## RL algorithm

### HAPPO and CTDE

- HAPPO is an actor-critic, PPO-family multi-agent algorithm with a sequential policy-update scheme and a monotonic-improvement result for heterogeneous agents.
- During training, each agent's critic uses joint observations; each actor uses its own local observation.
- During execution, each actor selects an action only from its local observation.
- The paper's network diagram uses recurrent neural networks with GRU units for actor and critic. The recurrent structure is intended to retain information from observation histories in the partially observed setting.
- The paper establishes monotonic decrease of expected total costs under HAPPO for the fully cooperative (`alpha = 0`) formulation, subject to the stated theoretical setting.

### Reward

For actor `i`:

`r_t^i = -alpha * C_t^i - (1 - alpha) * C_t^total`, with `alpha in [0, 1]`.

- `alpha = 0`: every actor is trained against total system cost.
- `alpha = 1`: every actor is trained only against its own cost.
- Intermediate values mix the objectives. The paper argues and observes that an interior value can outperform both extremes due to a bias-variance trade-off in finite-sample return estimation.
- Reported best values used in later serial experiments: `alpha = 0.5` for `M=3`, `0.375` for `M=4`, and `0.75` for `M=5`. The network experiment reports `alpha = 0.625`.

## Serial supply-chain environment

### System

- Periodic-review serial chain with `M` intermediate actors between an infinite-stock manufacturer and customers.
- Actors are indexed downstream to upstream (`1` to `M`).
- Each stage has the same fixed replenishment lead time `L` in the serial formulation.
- Unmet demand is backlogged; inventory and backlog are represented separately.
- An upstream actor's available inventory constrains what it can ship. The manufacturer is unconstrained.

### State dynamics and cost

- Shipment: `P_t^i = min(B_t^i + O_t^(i-1), I_t^i + P_(t-L)^(i+1))`.
- Backlog update: `B_(t+1)^i = B_t^i + O_t^(i-1) - P_t^i`.
- Inventory update: `I_(t+1)^i = I_t^i + P_(t-L)^(i+1) - P_t^i`.
- Per-stage base cost: `C_t^i = h^i I_t^i + b^i B_t^i`.
- Objective: minimize expected discounted total system cost.

### POMG interface

- Action for actor `i`: discrete order quantity `O_t^i` in `{0, ..., O_max}`.
- Local observation includes on-hand inventory, backlog, previous downstream order, and the pipeline of incoming shipments: `(I_t^i, B_t^i, O_(t-1)^(i-1), P_(t-L)^(i+1), ..., P_(t-1)^(i+1))`.
- Global training information is the collection of actor observations.

### Demand

- The main non-stationary synthetic demand is generated with a Merton jump-diffusion process to model bursts and stagnation.
- Other experiments use i.i.d. Poisson demand and real retail demand from the M5 forecasting competition (Walmart sales).
- Appendix G specifies the serial-system Merton coefficients as `mu=5e-5`, `sigma=1e-2`, `lambda=15`, `ell1=10`, `ell2=0`, and `ell3=0.01`. These match the constants encoded under different variable names in the official generator.

## Supply-chain network extension in the paper

The paper also studies `M` intermediate echelons with two actors per echelon, analogous to normal and expedited sourcing. Normal and expedited channels have different lead times and ordering costs. The reported typical network experiment uses `M=3`, holding and backlog coefficients of 1, expedited/normal ordering coefficients of 1/0.5, and lead times 2/4. This is important context but is not the recommended first course reproduction because it substantially increases environment and baseline complexity.

## Baselines

### Serial system

- Independent PPO: a separate PPO learner for each actor, trained with local information and its own cost. The paper says it uses the same training demand data, network structure, and hyperparameters as HAPPO.
- Non-stationary base-stock policy (Neale and Willems, 2009), used in no-fixed-cost settings.
- Non-stationary `(s, S)` policy (Bollapragada and Morton, 1999), used when fixed ordering costs apply.
- Centralized HAPPO and limited-observation HAPPO are mechanism/ablation comparisons for information sharing.

Important confound noted by the paper itself: HAPPO differs from independent PPO in both information sharing (CTDE versus local-only training) and objective (mixed system/own cost versus own cost). Information-sharing ablations help but the headline HAPPO-vs-PPO comparison does not isolate one factor alone.

### Network system

- Independent PPO.
- Dual Index (DI), Capped Dual Index (CDI), and Tailored Base Surge (TBS) heuristics.

## Experiment design reported in the paper

The serial section contains six experiment groups:

1. Optimality checks under tractable deterministic and stochastic settings.
2. `alpha` sweep.
3. Typical serial systems with `M=3,4,5`, Merton or real-life demand, with/without fixed costs.
4. Sensitivity to lead times and holding/backlog cost coefficients.
5. Information-sharing variants: independent PPO, limited-observation HAPPO, standard HAPPO, centralized HAPPO.
6. Price discounts and random shipping loss.

Main-body settings relevant to a scoped reproduction:

- Typical serial lead time: `L=4`.
- Typical holding/backlog coefficients: `h^i=b^i=1` for all actors.
- Fixed-cost experiments: `f^i=5`.
- Lead-time sensitivity: `L in {1,2,4,6}`.
- Cost sensitivity: `h` and `b` independently range from `0.5` to `1.5` in increments of `0.05`; models are trained at one setting and evaluated at other settings.
- Random shipping loss factor: `delta^i ~ Uniform(0.9,1)`.
- Each learned policy is evaluated on 20 demand traces.
- HAPPO and PPO training are repeated 10 times; figures report means and confidence intervals. Heuristics are evaluated once across the 20 traces.
- The official repository README example shows Python 3.8, `episode_length=200`, `num_env_steps=3,000,000`, and seeds 0-9 among many defaults. These are repository-example values, not yet verified as the exact configuration for every published figure.

## Evaluation metrics

- Overall supply-chain cost, usually averaged over evaluation traces.
- Per-echelon demand/order fluctuation measured by a coefficient-of-variation-style statistic.
- Average fluctuation across echelons: `(1/M) * sum_i F_i`.
- Upstream amplification: `F_M/F_1 - 1`, reported as a percentage.
- Optimality-test diagnostics: order-to-demand ratio, inventory, per-stage cost, base-stock level, and optimality gap.
- Information-sharing study also reports episodes required to reach best performance.

The exact implementation of the fluctuation formula should be taken from official code in Stage 2, because the paper's typesetting is easy to misread and the metric is central to the project.

## Main numerical findings

- In tractable tests, HAPPO approaches known optimal policies. In the stochastic serial case, the total-cost optimality gap falls from over 1500% to around 15% after training.
- The best `alpha` is interior, not 0 or 1. For the three-echelon serial system it is reported as 0.5.
- Across the typical serial comparisons, HAPPO has the lowest reported total cost among HAPPO, independent PPO, and the applicable non-stationary heuristic.
- Published Figure 9 reference values for `M=3`:

| Setting | PPO | HAPPO | Heuristic |
|---|---:|---:|---:|
| Merton, no fixed cost | 26.5 | 24.0 | 29.5 (base stock) |
| Merton, fixed cost | 27.7 | 26.1 | 39.2 `(s,S)` |
| Real-life, no fixed cost | 26.0 | 25.3 | 33.3 (base stock) |
| Real-life, fixed cost | 27.2 | 25.8 | 36.2 `(s,S)` |

- For `M=3`, Merton demand, no fixed cost, Table 2 reports average fluctuation `(0.742, 0.804, 0.687)` and upstream amplification `(91.51%, 114.9%, 71.26%)` for `(HAPPO, PPO, base stock)`. HAPPO reduces bullwhip relative to PPO, but the heuristic has lower bullwhip in this setting; HAPPO's central advantage is the combined cost-and-bullwhip outcome, not universal dominance on every metric.
- More information sharing improves cost, bullwhip, and convergence speed in the reported ordering: independent PPO, limited-observation HAPPO, standard HAPPO, centralized HAPPO. Centralized execution performs best but relies on the impractical central-control assumption.
- HAPPO remains lower-cost than the baselines across the paper's lead-time and cost-coefficient ranges.
- Price discounts worsen demand amplification; random shipping loss surprisingly reduces amplification because agents learn steadier over-ordering under delivery uncertainty.
- In the network experiment, the plotted costs are approximately 2.7 HAPPO, 2.9 PPO, 4.0 CDI, 4.3 DI, and 4.8 TBS; HAPPO also has lower fluctuation than PPO.

## Core experiment suitable for course reproduction

Recommended main reproduction:

- Serial chain, `M=3`, Merton demand, no fixed cost, `L=4`, `h=b=1`.
- Compare official HAPPO against official independent PPO and non-stationary base stock.
- Reproduce the Figure 9(a) overall-cost comparison and the corresponding Table 2/Figure 10 bullwhip statistics.
- Use multiple independent training seeds and the same held-out demand traces for every policy.
- Add the `alpha` sweep only if compute permits; it directly tests one of the paper's distinctive claims.

Why this is suitable: it uses the official default serial environment, has one DRL baseline and one meaningful heuristic, measures both cost and bullwhip, and targets the paper's central CTDE claim without requiring the more complex dual-sourcing network.

## Extension decision

The initial idea of generic cost sensitivity is already present in the paper (Table 1 and Figure 12). Repeating the same `h,b in [0.5,1.5]` sweep is reproduction/robustness verification, not a novel extension.

Provisional primary extension: **demand-regime shift without retraining**.

- Train HAPPO and PPO only on the paper's Merton demand distribution.
- Freeze policies.
- Evaluate on held-out regimes such as altered jump intensity/volatility, Poisson demand, and an M5-derived trace, with matched mean demand where possible.
- Study whether CTDE's advantage survives distribution shift and whether cost and bullwhip degrade differently.

This differs from simply reporting separately trained results on Merton, Poisson, and real-life data: the key intervention is “no retraining after the distribution changes.” Review of the article, electronic companion, and official repository found no identical train-on-Merton/freeze/test-on-Poisson protocol. Phase 3 therefore adopts this as the final extension; see `docs/extension_plan.md`.

Fallback extension if that protocol already exists: observation delay/noise at execution while keeping the trained policy fixed, representing imperfect operational data. This is distinct from the paper's training-time information-scope comparison.

## Limitations and cautions

- Supplemental appendices are missing, so exact synthetic-demand parameters, heuristic implementations, and some training details are unresolved.
- The official repository README has limited experiment-specific instructions and must be mapped carefully to figures.
- HAPPO-vs-PPO changes both training information and reward objective; causal interpretation requires matched ablations.
- Published improvements over PPO are modest in some settings (for example `M=5` with fixed cost), so independent runs and uncertainty reporting matter.
- HAPPO does not dominate heuristic policies on every bullwhip statistic.
- The paper's confidence intervals arise from 10 training repetitions; a course-feasible budget may be smaller and must be disclosed rather than presented as identical replication.
- Exact numerical equality is not expected for stochastic deep RL. Reproduction criteria should be directional, uncertainty-aware, and preregistered before viewing project results.
