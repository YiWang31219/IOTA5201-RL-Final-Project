#!/usr/bin/env bash
# Resource values are intentionally supplied to sbatch, for example:
# sbatch --partition=<partition> --account=<account> --gpus=<n> --time=<HH:MM:SS> \
#   --export=ALL,PROJECT_DIR=...,EXPERIMENT_CONFIG=... scripts/hpc/slurm_job.sh
# This file does not submit any job by itself.
#SBATCH --job-name=iota5201-rl
#SBATCH --output=slurm-%x-%j.out
#SBATCH --error=slurm-%x-%j.err

set -euo pipefail
: "${PROJECT_DIR:?Set PROJECT_DIR through --export}"
exec "$PROJECT_DIR/scripts/hpc/run_train.sh"
