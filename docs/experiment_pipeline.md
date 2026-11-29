# Unified Training and Evaluation Pipeline

Validation date: 2026-11-28 (Asia/Seoul)

## Outcome

The project now has a project-owned, configuration-driven pipeline around the validated official HAPPO components, paper-defined PPO baseline, base-stock policy, and official serial inventory transitions. Upstream source remains unchanged.

The pipeline supports protected experiment directories, training logs and curves, immutable step checkpoints, exact optimizer/RNG resume state, CPU/CUDA selection, deterministic evaluation, trace-level raw records, status tracking, result aggregation, and separate reproduction/extension matrix entry points.

Only an eight-transition, two-update diagnostic was executed to validate train/checkpoint/resume/evaluate behavior. It used a two-echelon, four-period test environment and one PPO epoch. It is not a complete Smoke Experiment and is not an experimental result.

## Configuration and CLI

`ExperimentConfig` records:

- experiment ID/type and mode;
- algorithm and scenario configuration paths;
- training and evaluation seeds;
- transition budget and episode length;
- requested device;
- holding/backorder overrides;
- checkpoint/output roots;
- checkpoint frequency, trace count, deterministic evaluation flag, and optional base-stock warm-up histories.

All requested core values may be overridden at the command line:

```powershell
$env:PYTHONNOUSERSITE='1'
$env:PYTHONDONTWRITEBYTECODE='1'
conda run -n iota5201-rl python scripts\train.py `
  --config configs\pipeline\example_smoke.json `
  --algorithm happo `
  --environment-scenario configs\reproduction\serial_merton.json `
  --training-seed 0 --evaluation-seed 10000 `
  --training-steps 1000 --episode-length 200 `
  --device cpu `
  --holding-costs 1,1,1 --backorder-costs 1,1,1 `
  --checkpoint-directory work\checkpoints `
  --output-directory work\experiments
```

This command is documented only; the example Smoke run was not executed in Phase 7.

## Run modes

| Mode | Enforced ceiling | Evaluation ceiling | Intended use |
|---|---:|---:|---|
| `smoke` | 1,000 transitions | 2 traces | minimal functional validation |
| `pilot` | 100,000 transitions | 5 traces | resource/convergence pilot |
| `full` | configured formal budget | configured formal trace count | preregistered experiment |

Templates are in `configs/pipeline/`. A template does not authorize execution. Formal IDs, seed count, budget, validation rule, and base-stock warm-up data must be frozen before a Full run.

## Training lifecycle

`scripts/train.py` performs the following:

1. validates the resolved configuration and mode ceiling;
2. creates `output_root/experiment_id` exclusively;
3. writes resolved configuration and a `running` status;
4. resolves `auto`, `cpu`, or `cuda`; unavailable requested CUDA fails explicitly;
5. records hostname, platform, Python executable, device, project Git state, and pinned upstream commit;
6. constructs official-network HAPPO/PaperPPO or base-stock through the project adapter;
7. collects complete rollout batches, updates the policy, and appends JSONL logs;
8. writes `training_curve.csv` and a dependency-free `training_curve.svg`;
9. saves actor, critic, optimizer, ValueNorm, Python RNG, NumPy RNG, Torch RNG, optional CUDA RNG, steps, updates, and elapsed time;
10. writes a completed or failed result/status record.

Training steps must be an exact multiple of `episode_length * n_rollout_threads`; the pipeline rejects silent budget rounding. Each rollout environment seed is derived deterministically from the training seed, update index, and rollout-thread index. Training never reads validation or official test traces.

`--resume` loads the latest complete `step_*` checkpoint, including optimizers and RNG state. The run continues from its recorded transition/update count. No result directory is deleted or silently overwritten.

## Directory protection and statuses

Statuses are one of `not_started`, `running`, `interrupted`, `completed`, or `failed`.

- An existing completed run is skipped by default.
- `--no-skip-completed` makes the same collision a hard error.
- An incomplete run requires explicit `--resume`.
- `--stop-after-updates N` creates a complete checkpoint and records `interrupted`; a later `--resume` restores model, optimizer, normalizer, and RNG state.
- A failed run retains `failure.json`, traceback, and a result row with metric fields set to `null`.
- There is intentionally no general `--overwrite` switch. A materially different run must use a new experiment ID.

Checkpoint directories are `checkpoint_root/experiment_id/step_<12-digit transitions>`. Step checkpoints are created exclusively and are not overwritten.

## Partition isolation

| Partition | Source | Permitted use |
|---|---|---|
| training | seeded generator, rollout-specific derived seeds | policy optimization only |
| validation | independently generated traces from `evaluation_seed + trace_index` | checkpoint/base-stock parameter selection |
| testing | sorted, hashed official files | final metrics only; never selection |

`scripts/evaluate.py --split validation` cannot load official test files through the validation path. `--split testing` uses sorted official files and retains their raw SHA-256 hashes. A learned method requires an explicit model checkpoint. All methods receive the same trace values and initial conditions; policies never receive future demand.

Example evaluation:

```powershell
conda run -n iota5201-rl python scripts\evaluate.py `
  --config <evaluation-config.json> `
  --split validation `
  --checkpoint <checkpoint-model-directory>
```

Final testing must occur only after validation-based selection is frozen.

## Result schema

Every `result_record.json` and aggregated CSV provides at least:

```text
experiment_id, experiment_type, method, scenario,
training_seed, evaluation_seed, training_steps, cost_parameters,
average_cost, bullwhip_effect, training_time, checkpoint_path, status
```

Evaluation rows also record `evaluation_time` and `split`. Failed/unrun values remain null/absent; no placeholder result is generated. `scripts/aggregate_results.py` preserves completed and failed rows and serializes cost parameters as JSON inside CSV.

## Entrypoints

| Entry | Purpose |
|---|---|
| `scripts/train.py` | one training/baseline preparation run |
| `scripts/evaluate.py` | one validation or testing job |
| `scripts/run_reproduction.py` | build the preregistered learned-method/seed matrix; execute only with `--execute` |
| `scripts/run_extension.py` | reuse a supplied checkpoint map for zero-shot Poisson testing; execute only with `--execute` |
| `scripts/aggregate_results.py` | aggregate standard result records without dropping failures |

The matrix scripts default to dry-run JSON output. They do not submit work or start training without `--execute`.

## Linux HPC and Slurm

`scripts/hpc/run_train.sh` uses a named Conda environment and requires `PROJECT_DIR` and `EXPERIMENT_CONFIG`. `scripts/hpc/slurm_job.sh` contains no site-specific partition, account, GPU, or time value and never calls `sbatch` itself.

A cluster user may supply resources externally:

```bash
sbatch --partition=<partition> --account=<account> --gpus=<count> \
  --time=<HH:MM:SS> \
  --export=ALL,PROJECT_DIR=<project>,EXPERIMENT_CONFIG=<config> \
  scripts/hpc/slurm_job.sh
```

No remote job was submitted and no paid resource was used.

## Implemented files and provenance

- `src/pipeline/config.py`: mode/config validation;
- `src/pipeline/factory.py`: official/project method and environment construction;
- `src/pipeline/records.py`: atomic statuses and provenance;
- `src/pipeline/metrics.py`: paper-primary and diagnostic metrics;
- `src/pipeline/runner.py`: training, resume, evaluation, trajectories, result rows;
- `src/pipeline/cli.py`: common CLI overrides;
- `scripts/*.py` and `scripts/hpc/*`: local, matrix, aggregation, Linux, and Slurm entry points.

The official repository was imported, not edited. All pipeline logic is course-project code.

## Validation and remaining gates

Phase 7 tests cover exact metric formulas, zero denominators, partition separation, method-independent official trace hashes, training logs/curves, checkpoint creation, resumed training, deterministic evaluation, completed-run skipping, overwrite rejection, failed-run null metrics, and unavailable-CUDA failure status.

Before formal experiments:

- benchmark the full 5-environment/200-step/15-epoch update;
- generate/freeze independent base-stock warm-up histories and validation-selected `z`;
- define the validation checkpoint-selection schedule and stopping rule;
- decide five versus preregistered three-seed fallback before test outcomes;
- keep final testing inaccessible until those decisions are frozen.
