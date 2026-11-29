# Phase 4 Environment Setup

Setup date: 2026-11-25 (Asia/Shanghai)

## Outcome

An independent Conda environment named `iota5201-rl` was created at:

`<conda-root>/envs/iota5201-rl`

The official direct dependencies are installed at their pinned versions, with a CPU-only PyTorch build. The environment check, official RL imports, one-step serial-environment smoke check, `pip check`, and training-entry argument parsing all pass. No formal training was run.

Raw machine-readable check output:

`work/environment_checks/environment_check.json`

## Host inventory

| Item | Observed value | Evidence/notes |
|---|---|---|
| Operating system | Windows 10, build 19045, AMD64 | Python/platform and Windows PnP inspection |
| Conda | 4.10.3 at the host Conda installation | `conda --version`; existing environments were not changed |
| Base Python | 3.9.7 at the host base environment | inspection only |
| CPU | 11th Gen Intel Core i7-11370H @ 3.30 GHz | 4 physical cores, 8 logical processors |
| System memory | 16,952,647,680 bytes (15.79 GiB) | approximately 3.0 GiB available during final snapshot; 81.9% in use |
| Display adapter | Intel Iris Xe Graphics | integrated adapter reported by `pnputil`; no NVIDIA adapter present |
| GPU memory | No CUDA VRAM available | integrated graphics uses shared system memory; a dedicated-memory value was not exposed by the accessible inspection interfaces |
| NVIDIA/CUDA driver | unavailable | `nvidia-smi` not found; no NVIDIA device enumerated |
| PyTorch CUDA | unavailable | `torch.cuda.is_available() == False`; device count 0 |
| C: free space | 991,096,832 bytes (0.92 GiB) at final snapshot | critically low; do not place experiment outputs/caches on C: |
| D: free space | 159,792,541,696 bytes (148.82 GiB) at final snapshot | project and Conda environment are on D: |
| Environment size | approximately 0.96 GiB | measured recursively after installation |

The host has no usable CUDA device. GPU tensor execution is therefore recorded as `SKIP_NO_CUDA`, not as a passing GPU test. CPU execution is the supported mode for this machine.

## Installed environment

| Package | Installed version | Relationship to upstream |
|---|---:|---|
| Python | 3.9.7 | compatibility deviation; upstream README states 3.8 |
| NumPy | 1.23.4 | exact upstream pin |
| PyTorch | 1.13.0+cpu | upstream pins 1.13.0; CPU build selected because no NVIDIA GPU exists |
| absl-py | 1.3.0 | exact upstream pin |
| Gym | 0.26.2 | exact upstream pin |
| tensorboardX | 2.5.1 | exact upstream pin |
| protobuf | 3.20.1 | transitive compatibility pin required by tensorboardX 2.5.1 |
| typing-extensions | 4.4.0 | environment-isolation/reproducibility pin compatible with PyTorch 1.13 |

Other resolved packages include `cloudpickle 3.1.3`, `gym-notices 0.1.0`, `importlib-metadata 8.7.1`, and `zipp 3.23.1`. `pip check` reports no broken requirements.

## Why Python 3.9 was used

The first attempt requested Python 3.8.18, matching the README. Conda failed before solving because the user's existing `.condarc` contains an unreachable `trycloudflare.com` proxy. The project did not edit that user configuration.

The local Conda cache contained Python 3.9.7 but no Python 3.8 package. The environment was therefore created offline with Python 3.9.7. All five direct upstream dependencies support Python 3.9, and all import/runtime checks pass. This is the smallest workable deviation from the documented setup.

Pip downloads were completed with a process-local direct-connection override (`NO_PROXY=*` and `--proxy=`). This did not change Windows, Conda, or persistent pip proxy settings.

## Commands used on this Windows host

PowerShell creation and installation:

```powershell
conda create `
  -n iota5201-rl --offline python=3.9.7 pip=21.2.4 -y

$env:PYTHONNOUSERSITE = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:NO_PROXY = '*'

conda run -n iota5201-rl python -m pip install `
  --isolated --no-cache-dir --proxy= -r '.\requirements.txt'

conda run -n iota5201-rl python `
  '.\scripts\check_environment.py' `
  --output '.\work\environment_checks\environment_check.json'
```

Reusable wrapper for this host:

```powershell
.\scripts\setup_env.ps1 -UseOfflinePythonCache -BypassBrokenProxy
```

Activation for interactive work:

```powershell
conda init powershell
conda activate iota5201-rl
$env:PYTHONNOUSERSITE = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
```

Direct invocation without activation is preferred in recorded experiment commands:

```powershell
conda run -n iota5201-rl python .\scripts\check_environment.py
```

For Unix-like hosts, `scripts/setup_env.sh` provides the corresponding workflow. It has not been executed on this Windows host.

## Verification results

| Check | Result |
|---|---|
| Python executable belongs to `iota5201-rl` | PASS |
| User site disabled during validation | PASS |
| NumPy import/version | PASS — 1.23.4 |
| PyTorch import/version | PASS — 1.13.0+cpu |
| CPU tensor computation | PASS — dot product returned 11.0 |
| CUDA detection | PASS — correctly reports unavailable |
| GPU tensor computation | SKIP — no CUDA device |
| absl, Gym, tensorboardX imports | PASS |
| HAPPO policy import | PASS |
| HAPPO trainer import | PASS |
| Serial environment import | PASS |
| Serial environment reset + one step | PASS |
| Agent/observation shape | PASS — 3 agents, each observation shape `[7]` |
| Reward shape | PASS — `[3,1]` |
| `pip check` | PASS — no broken requirements |
| `python train_env.py --help` | PASS |
| Formal training | NOT RUN — outside Phase 4 scope |

Gym prints its upstream maintenance warning. It remains installed because the official repository pins and imports Gym 0.26.2; silently replacing it with Gymnasium would be a source compatibility change.

## Remaining operational risks

- CPU-only formal training may be slow. Runtime must be measured with a short Phase 5 smoke benchmark before freezing the formal seed/budget decision.
- Available RAM was only about 3 GiB during setup; close other large applications before training.
- C: has less than 1 GiB free. Keep checkpoints, logs, temporary files, and caches on D: and monitor free space.
- Conda's user-level proxy configuration is stale. The project scripts avoid editing it, but a clean system may use ordinary network commands instead of the documented bypass.
- Python 3.9.7 is verified locally but differs from the README's Python 3.8 claim.
- No CUDA or GPU acceleration is available on this host.
