# IOTA 5201 Final Project: Multi-Echelon Inventory Reinforcement Learning

This repository contains an independent course-project code and experiment package for HKUST(GZ) IOTA 5201, Path 1: reproduce and extend a peer-reviewed reinforcement-learning paper. It is **not** the authors' official implementation.

## Original paper

The selected paper is X. Liu et al., “Multi-Agent Deep Reinforcement Learning for Multi-Echelon Inventory Management,” DOI: <https://doi.org/10.1177/10591478241305863>. The authors' official repository is <https://github.com/xiaotianliu01/Multi-Agent-Deep-Reinforcement-Learning-on-Multi-Echelon-Inventory-Management>.

## Research questions

1. Reproduction: in the paper's three-echelon serial Merton-demand setting, can HAPPO reproduce the reported cost pattern relative to independent PPO and non-stationary Base Stock?
2. Extension: when Merton-trained/selected methods are frozen and evaluated without adaptation on Walmart retail demand, how do cost, method ranking, and global Bullwhip change?
3. Does lower operating cost necessarily coincide with lower global Bullwhip?

## Reproduction

The target is Figure 9(a), `M=3`, and the matching first row of Table 2: three serial echelons, Merton demand, lead time 4, no fixed ordering cost, and HAPPO/PPO/Base Stock comparisons.

## Extension

The executed extension is zero-shot Merton-to-Walmart evaluation. The final table was supplied by the user as arithmetic means across ten seeds. The policies were confirmed to be frozen with no Walmart retraining or tuning. Per-seed data, SD, CI, raw Walmart traces, checkpoints, training budget, cost units, and preprocessing are unavailable. The final result is therefore an approximate, summary-level reproduction and extension, not a locally reproducible Full run.

The local 1M formal queue was stopped at the user's request. Local Smoke, Pilot, three-seed 10k, and Poisson results are retained as diagnostics and are excluded from the final ten-seed outcome table.

## Methodology

- HAPPO reuses the official actor, critic, buffer, GAE, ValueNorm, PPO loss, and sequential importance-ratio correction.
- PaperPPO is the paper-defined independent PPO baseline: local actor, local critic, own-stage reward, and no HAPPO sequential correction.
- Non-stationary Base Stock is a project implementation of Appendix D with a causal rolling demand window and inventory position including backlog and pipeline stock.
- The project-owned environment adapter calls the official serial transition logic while adding validated configuration, deterministic traces, exact termination, and action checks.

## Experimental results

The values below are externally supplied ten-seed arithmetic means. Per-seed values, SD, CI, and raw checkpoints are unavailable.

| Demand | Method | Mean cost | Global Bullwhip |
|---|---|---:|---:|
| Merton | Base Stock | 26.449 | 1.440 |
| Merton | PPO | 26.645 | 1.794 |
| Merton | HAPPO | **20.968** | 1.764 |
| Walmart | Base Stock | 43.745 | **1.154** |
| Walmart | PPO | 49.088 | 1.221 |
| Walmart | HAPPO | **35.231** | 1.274 |

HAPPO has the lowest supplied mean cost in both domains. Base Stock has the lowest global Bullwhip in both domains. Under Walmart demand, HAPPO's lower cost but higher Bullwhip shows a descriptive cost-Bullwhip trade-off; it is not a causal or statistically significant result.

![Original paper and reproduced mean cost](figures/reproduction/paper_vs_reproduced_cost.png)

![Zero-shot cost across demand settings](figures/extension/average_cost_across_settings.png)

## Project structure

```text
configs/                    Algorithm, environment, Smoke, Pilot, and Full configs
docs/                       Requirements, design, validation, findings, and audits
figures/                    PNG/PDF/SVG research figures and source manifest
papers/                     Unmodified paper and electronic companion
results/                    Retained diagnostics, final tables, and provenance
scripts/                    Training, evaluation, aggregation, plotting, and HPC entry points
src/                        Project-owned environment, algorithms, baseline, and pipeline
tests/                      Unit and integration tests
upstream/original_repository/
                            Locally fetched, ignored official repository pinned to a7e5a3e
work/                       Regenerable checks and final-audit Smoke evidence
```

## Quick start

```bash
git clone <this-private-repository-url>
cd IOTA5201-RL-Final-Project
bash scripts/fetch_upstream.sh
conda env create -f environment.yml
conda activate iota5201-rl
python -m unittest discover -s tests -v
```

Windows users can replace the fetch command with `& .\scripts\fetch_upstream.ps1` and use `scripts/setup_env.ps1` for environment setup.

## Hardware and software requirements

The verified host used Windows 10, an Intel i7-11370H CPU, 15.79 GiB RAM, and CPU-only PyTorch. No CUDA device was available. The verified environment is:

- Python 3.9.7;
- NumPy 1.23.4;
- PyTorch 1.13.0+cpu;
- Gym 0.26.2;
- absl-py 1.3.0;
- tensorboardX 2.5.1;
- protobuf 3.20.1;
- typing-extensions 4.4.0.

Use at least 1 GiB free RAM per training process and place checkpoints on a drive with several GiB free. Formal training is CPU-intensive: the measured three-seed, two-method 1M stage is approximately 24.4 sequential CPU hours.

## Environment installation

### Conda

```bash
conda env create -f environment.yml
conda activate iota5201-rl
python scripts/check_environment.py --output work/environment_checks/environment_check.json
```

### Windows PowerShell

The helper supports an offline Python cache and a process-local proxy bypass:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
& .\scripts\setup_env.ps1
```

After `conda activate iota5201-rl`, set these variables for isolated runs:

```powershell
$env:PYTHONNOUSERSITE='1'
$env:PYTHONDONTWRITEBYTECODE='1'
```

### Linux

```bash
bash scripts/setup_env.sh
conda run -n iota5201-rl python scripts/check_environment.py \
  --output work/environment_checks/environment_check.json
```

## Tests

```powershell
$env:PYTHONNOUSERSITE='1'
$env:PYTHONDONTWRITEBYTECODE='1'
python -m unittest discover -s tests -v
```

The Phase 12 audit passed all 49 tests.

## Independent Smoke test

Use new experiment IDs so retained evidence is never overwritten:

```powershell
$smokeRuns='work\readme_smoke\runs'
$smokeCkpt='work\readme_smoke\checkpoints'

python scripts\train.py --config configs\smoke\happo.json `
  --experiment-id readme_happo_train --output-directory $smokeRuns `
  --checkpoint-directory $smokeCkpt

python scripts\evaluate.py --config configs\smoke\happo.json `
  --experiment-id readme_happo_eval --output-directory $smokeRuns `
  --checkpoint "$smokeCkpt\readme_happo_train\step_000000001000\model" `
  --split validation
```

Replace `happo.json` with `paper_ppo.json` for independent PPO. Base Stock uses `base_stock.json`; its prepared checkpoint is `<checkpoint-root>/<experiment-id>/baseline`. Smoke outputs are diagnostic only.

## Reproduction commands

Preview the frozen three-seed learned-method matrix without starting training:

```powershell
python scripts\run_reproduction.py `
  --template configs\pipeline\reproduction_stage1_full_template.json `
  --seeds 0,1,2 --methods happo,paper_ppo
```

Add `--execute` only when the approximately 24.4-hour CPU stage is intended. Runs are independently resumable through `scripts/train.py --resume`; completed experiment directories are skipped by default.

Evaluate a selected checkpoint on official testing traces:

```powershell
python scripts\evaluate.py `
  --config configs\reproduction\full_happo_1m.json `
  --experiment-id full_happo_seed0_test `
  --split testing `
  --checkpoint <selected-checkpoint-model-directory>
```

`scripts/select_base_stock.py` performs validation-only `z` selection and then one official Merton test. It refuses to overwrite an existing selection. `scripts/freeze_reproduction_protocol.py` now also refuses to overwrite its default output; use `--output <new-file>` for an independent verification copy.

## Extension commands

The locally runnable extension pipeline evaluates frozen Merton checkpoints on the archived stationary-Poisson scenario:

```powershell
python scripts\run_extension.py `
  --template configs\pipeline\extension_full_template.json `
  --checkpoint-map <method-seed-to-checkpoint.json>
```

The command is a dry run unless `--execute` is supplied. It does not retrain policies. This Poisson pipeline is not the final Walmart result. The final Walmart evidence is external mean-only data under `results/external/user_provided_2026-11-28/`; raw Walmart inputs are unavailable, so no honest local Walmart rerun command exists.

## Evaluation, aggregation, and figures

Aggregate ordinary pipeline records:

```powershell
python scripts\aggregate_results.py `
  --input-root <experiment-run-root> --output <results.csv>
```

Regenerate the final summary tables from preserved external evidence and the labelled local training diagnostic:

```powershell
python scripts\aggregate_phase11.py
```

Generate all seven figures in PNG, PDF, and SVG:

```powershell
python scripts\plot_results.py
```

Matplotlib 3.7.2 is pinned in the project environment. The script prefers Liberation Serif and falls back to Times New Roman or DejaVu Serif.

## HPC and Slurm

No remote job has been submitted. Site-specific resources must be provided explicitly:

```bash
sbatch --partition=<partition> --account=<account> --time=<HH:MM:SS> \
  --cpus-per-task=4 --mem=2G --array=0-5 \
  --export=ALL,PROJECT_DIR=<absolute-project-path>,CONDA_ENV_NAME=iota5201-rl \
  scripts/hpc/reproduction_array.slurm
```

For a single config, use `scripts/hpc/slurm_job.sh` with `PROJECT_DIR` and `EXPERIMENT_CONFIG`. Review every site parameter before submission; paid or remote compute is not authorized by this repository.

## Reproducibility

Every locally executed run records its resolved configuration, random seeds, command, dependency versions, upstream commit, timestamps, status, logs, checkpoints, and result paths. Validation and testing streams are separated; official trace names are sorted and hashed. Existing result directories are never silently overwritten.

The final external mean table is a deliberate exception: it is traceable to the preserved transcription and source hashes, but not to raw seed-level artifacts. See `docs/final_project_audit.md` and `results/phase11_data_audit.csv`.

## Expected outputs

- Protected runs: resolved config, provenance, status, JSONL logs, CSV/SVG curve, checkpoint, and result record.
- Evaluation: trace hashes, raw trajectories, per-trace metrics, summary, and standard result record.
- Final reproduction tables: `results/reproduction/*.csv`.
- Final extension tables: `results/extension/*.csv`.
- Unified inventory and audit: `results/experiment_manifest.csv` and `results/phase11_data_audit.csv`.
- Figures and source mapping: `figures/reproduction/`, `figures/extension/`, and `figures/figure_manifest.csv`.

## Known limitations

- The local 1M/3M formal learned-policy experiment is incomplete; only one HAPPO task reached 174k transitions before the queue was stopped.
- Final ten-seed results are externally supplied means with no per-seed SD/CI or raw artifacts.
- Exact cost units and Walmart preprocessing are unknown.
- The external global Bullwhip product is not comparable to the paper's Table 2 arithmetic-mean CV or amplification metric.
- The official code mixes individual reward with mean system reward, whereas the paper equation describes total system cost.
- Python 3.9.7 was used instead of the README's Python 3.8 because of host cache/network constraints.
- Gym 0.26.2 emits an expected maintenance warning.

## Citation and acknowledgements

The official code remains unchanged under `upstream/original_repository/`, branch `main`, commit `a7e5a3e83e21565a5799483bc534e39635ec65dd`. Project-owned wrappers, baselines, tests, pipeline, and analysis live outside that directory.

The pinned official repository contains no explicit `LICENSE`, `COPYING`, or source license notice. Do not assume permission to redistribute it. For a course submission, either keep the clone private within the required archive or, preferably, omit the upstream tree and provide the pinned URL/commit plus project-owned code and setup instructions. Obtain author clarification before public redistribution.

Please cite the original paper through its DOI and acknowledge the official repository when using this project. Detailed provenance boundaries are documented in `UPSTREAM.md`.

