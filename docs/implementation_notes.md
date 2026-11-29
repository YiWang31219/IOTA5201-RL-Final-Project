# Implementation Notes

## Provenance boundary

The upstream repository at `upstream/original_repository/` remains unmodified. Its checked-out commit is still `a7e5a3e83e21565a5799483bc534e39635ec65dd`, and `git status --short` was empty after all Phase 4 imports and smoke checks.

All Phase 4 additions are project-owned:

- `environment.yml`
- `requirements.txt`
- `scripts/setup_env.sh`
- `scripts/setup_env.ps1`
- `scripts/check_environment.py`
- `docs/environment_setup.md`
- this file
- `work/environment_checks/environment_check.json`

No algorithm, environment, reward, metric, or training source was changed in this phase.

## Compatibility decisions

### Python 3.9.7 instead of 3.8

The README's Python 3.8 could not be installed because Conda network access was blocked by an existing stale user proxy and no Python 3.8 package was cached locally. Python 3.9.7 was available in the local cache and is supported by the pinned scientific packages. Imports and a serial-environment step pass. This decision must remain visible in every run manifest.

### CPU-only PyTorch

The host exposes only Intel Iris Xe integrated graphics. It has no NVIDIA device, `nvidia-smi`, CUDA driver, or CUDA-visible PyTorch device. `torch==1.13.0+cpu` avoids unnecessary CUDA runtime packages while preserving the official PyTorch major/minor/patch version.

Do not interpret the CUDA skip as a failed installation. A later move to a CUDA host must create a separate environment and record the PyTorch/CUDA build rather than mutating this one in place.

### Legacy Gym retained

Gym 0.26.2 emits a maintenance warning but imports and the custom environment work. The repository does not rely on Gym's modern `Env.step` API directly. No Gymnasium migration was attempted because it is unnecessary for Phase 4 and would be a code compatibility change.

### Transitive pins

`protobuf==3.20.1` is retained because tensorboardX 2.5.1 requires protobuf no newer than 3.20.1. `typing-extensions==4.4.0` is installed inside the Conda environment so PyTorch never relies on a user-level package.

During installation, pip initially saw and removed a pre-existing user-site `typing-extensions 4.11.0`. That exact user-site version was immediately restored. Final validation used `PYTHONNOUSERSITE=1`, and the new environment resolves its own 4.4.0 copy. The base Conda environment continues to resolve its own 3.10.0.2 copy.

## Isolation controls

- Use `PYTHONNOUSERSITE=1` for setup, validation, and experiment commands.
- Use `PYTHONDONTWRITEBYTECODE=1` when importing upstream modules so validation does not alter tracked `__pycache__` artifacts.
- Invoke the `iota5201-rl` environment explicitly in recorded commands, for example with `conda run -n iota5201-rl python`.
- Store outputs and caches on D:, not C:.
- Do not run `pip install` from an activated base environment.
- Do not edit the user's `.condarc` merely to work around its proxy.

## Check script behavior

`scripts/check_environment.py` performs no training. It:

1. records platform, interpreter, package, disk, and PyTorch/CUDA facts;
2. imports NumPy, PyTorch, absl, Gym, and tensorboardX;
3. checks a deterministic CPU tensor operation and conditionally a GPU operation;
4. imports the official HAPPO policy/trainer and serial environment;
5. seeds Python and NumPy, instantiates the serial environment, resets it, and executes one zero-order action step;
6. writes JSON only to the requested project-owned output path;
7. exits nonzero if a required import, CPU tensor operation, or upstream smoke check fails.

CUDA absence is recorded as `SKIP_NO_CUDA` and does not make the environment check fail.

## Deferred work

Phase 4 does not implement or validate:

- IPPO behavior;
- non-stationary base-stock;
- corrected 200-period bullwhip calculations;
- reward aggregation corrections/diagnostics;
- checkpoint selection or data partitions;
- training throughput, convergence, or formal results.

Those remain subject to the gates in `docs/experiment_plan.md`. No formal training should begin until the project-owned validation tests and wrappers are ready.

## Platform-script validation

The Python checker and PowerShell setup script passed syntax validation on this host. `environment.yml` parsed successfully as YAML. `scripts/setup_env.sh` was not executed or syntax-checked because the Windows WSL `bash.exe` installation returned `E_ACCESSDENIED`; it remains a best-effort Unix helper, while `scripts/setup_env.ps1` is the verified setup path for the current machine.
