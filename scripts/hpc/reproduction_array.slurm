#!/usr/bin/env bash
# Submit only after supplying site-specific resources, for example:
# sbatch --partition=<partition> --account=<account> --time=06:00:00 \
#   --cpus-per-task=4 --mem=2G --array=0-5 \
#   --export=ALL,PROJECT_DIR=<project>,CONDA_ENV_NAME=iota5201-rl \
#   scripts/hpc/reproduction_array.slurm
# No job is submitted by this file itself.
#SBATCH --job-name=iota-repro
#SBATCH --output=slurm-%x-%A_%a.out
#SBATCH --error=slurm-%x-%A_%a.err

set -euo pipefail
: "${PROJECT_DIR:?Set PROJECT_DIR through --export}"
: "${CONDA_ENV_NAME:=iota5201-rl}"

methods=(happo happo happo paper_ppo paper_ppo paper_ppo)
seeds=(0 1 2 0 1 2)
configs=(
  configs/reproduction/full_happo_1m.json
  configs/reproduction/full_happo_1m.json
  configs/reproduction/full_happo_1m.json
  configs/reproduction/full_paper_ppo_1m.json
  configs/reproduction/full_paper_ppo_1m.json
  configs/reproduction/full_paper_ppo_1m.json
)

index="${SLURM_ARRAY_TASK_ID:?Use --array=0-5}"
method="${methods[$index]}"
seed="${seeds[$index]}"
config="${configs[$index]}"
cd "$PROJECT_DIR"
export PYTHONNOUSERSITE=1
export PYTHONDONTWRITEBYTECODE=1
conda run -n "$CONDA_ENV_NAME" python scripts/train.py \
  --config "$config" \
  --experiment-id "full_${method}_seed${seed}_train" \
  --training-seed "$seed"
