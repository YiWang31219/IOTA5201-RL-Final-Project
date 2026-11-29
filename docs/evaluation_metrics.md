# Evaluation Metrics

Validation date: 2026-11-28 (Asia/Seoul)

## Scope and primary convention

The selected experiment has three serial echelons, a 200-period horizon, and no fixed or variable order cost. Metrics are calculated independently for every demand trace using all 200 transitions, then summarized by an unweighted arithmetic mean across traces. Learned-policy summaries remain grouped by training seed; traces are repeated conditions, not independent substitutes for training seeds.

All costs are simulation cost units. Inventory, backlog, demand, and order values are physical item units. Per-period metrics divide by the complete episode horizon. No result is inferred from reward scaling.

## Cost metrics

For period `t` and echelon `i`:

- holding cost: `h_i * ending_inventory[t,i]`;
- backorder cost: `b_i * ending_backlog[t,i]`;
- other cost: the residual of environment stage cost after holding and backorder cost. It is zero in the selected no-fixed-cost scenario and preserves future diagnostics for enabled ordering/fixed costs;
- stage cost: the sum of these components.

The stored metrics are:

| Field | Definition | Unit |
|---|---|---|
| `system_total_cost` | sum of every echelon's stage cost over every period | cost per episode |
| `average_total_cost` | `system_total_cost / T` | system cost per period |
| `average_cost_per_echelon_period` | `system_total_cost / (T*M)` | cost per echelon-period |
| `average_holding_cost` | total holding cost divided by `T` | system holding cost per period |
| `average_backorder_cost` | total backorder cost divided by `T` | system backorder cost per period |
| `average_other_cost` | total other cost divided by `T` | system other cost per period |

`average_total_cost` is the canonical `average_cost` field in the result schema. The paper's Figure 9 cost scale is ambiguous. Therefore `average_cost_per_echelon_period` is also retained as the explicitly labelled code-native/published-scale diagnostic; it is never silently substituted for system cost per period.

## Paper-primary bullwhip metrics

The paper's Table 2 metric is a coefficient-of-variation measure, not the conventional order-variance/demand-variance ratio. For the order sequence `q_i,1...q_i,T` placed by echelon `i`:

`F_i = population_std(q_i) / mean(q_i)`.

Population standard deviation uses divisor `T` (`ddof=0`). `q_0` is the retailer's order to echelon 1; `q_i` is both echelon `i`'s order and the demand faced by the immediately upstream echelon. All 200 order decisions are included.

The paper-primary outputs are:

- `per_echelon_order_fluctuation`: `[F_1,...,F_M]`, downstream to upstream;
- `bullwhip_effect`: `(1/M) * sum_i F_i`, corresponding to Table 2 average fluctuation;
- `fluctuation_amplification`: `F_M/F_1 - 1`;
- `fluctuation_amplification_percent`: `100 * (F_M/F_1 - 1)`.

If an order sequence has zero mean, its non-negative values must all be zero and its `F_i` is defined as zero, matching the official repository convention. If `F_1=0` and `F_M>0`, amplification is undefined and stored as JSON `null`/blank CSV, never infinity or zero. If both are zero, amplification is zero.

The official repository captures 199 actions because of an indexing defect. The project primary result uses all 200 actions. A future compatibility report may calculate the official 199-action diagnostic separately, but it must be labelled `legacy_199`.

## Conventional variance-ratio diagnostic

For comparison with the conventional bullwhip literature:

`VR_i = population_variance(q_i) / population_variance(d_i)`.

The denominator is the demand available to echelon `i`:

- `d_0`: external customer demand;
- `d_i = q_(i-1)` for `i>0`.

Outputs are `per_echelon_variance_ratio` and the mean of defined ratios, `bullwhip_variance_ratio_mean`. This diagnostic is not substituted for the paper-primary `bullwhip_effect`.

Zero-variance handling is explicit:

- numerator and denominator both zero: ratio `0`;
- positive numerator variance and zero denominator variance: undefined, stored as `null`;
- `undefined_variance_ratio_count` reports omitted ratios;
- the system mean averages defined ratios only and is `null` if none is defined.

## Additional diagnostics

| Field | Definition | Interpretation |
|---|---|---|
| `service_level` | fraction of echelon-period ending states with backlog zero | backlog-free state rate, not customer fill rate |
| `average_inventory_level` | mean ending inventory across periods and echelons | item units per echelon-period |
| `average_backorder_level` | mean ending backlog across periods and echelons | item units per echelon-period |
| `training_time` | accumulated wall-clock seconds for training, including resumed segments | seconds per training run |
| `evaluation_time` | wall-clock seconds for one evaluation job | seconds per evaluation run |

## Aggregation and raw records

Each evaluation directory retains:

- one JSON trajectory per demand trace, including external demand, actions, inventories, backorders, and cost components;
- `trace_metrics.jsonl`, one metric record per trace with trace name and SHA-256;
- `evaluation_summary.json`, the unweighted trace mean;
- `result_record.json`, the standard experiment row.

Later multi-seed analysis must report individual training seeds, mean, standard deviation, and confidence intervals. Paired method contrasts use matching trace hashes. Hierarchical bootstrap over training seed and trace remains the formal uncertainty plan.

## Validation coverage

`tests/test_metrics.py` checks exact hand-calculated costs, population CV, fluctuation amplification, conventional variance ratios, zero denominators, shape validation, and trace aggregation. It does not assert paper target values or create experimental outcomes.

## Phase 10 external global-Bullwhip metric

The final user-provided Merton/Walmart table uses a different supplied metric:

`BW_global = product_{i=1..3} [sigma(d_i(t,t+tau)) / mu(d_i(t,t+tau))]`.

It is a product of the three echelon CVs and is lower-is-better. It is retained only for the external Phase 10 summary and is not substituted for the paper-primary arithmetic-mean fluctuation, upstream amplification, or conventional variance-ratio diagnostics above. No raw trajectories were supplied to recompute it locally.
