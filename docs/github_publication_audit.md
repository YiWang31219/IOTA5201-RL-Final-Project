# GitHub Publication Audit

Audit date: 2026-11-29 (Asia/Shanghai)

## Intended repository

- Name: `IOTA5201-RL-Final-Project`
- Description: Reproduction and Extension of Multi-Agent Deep Reinforcement Learning for Multi-Echelon Inventory Management.
- Intended visibility: Private
- Default branch: `main`

## Git and GitHub status

- Git 2.47.1 is available.
- The project root originally had no Git repository, history, branch, or remote.
- A new independent Git repository was initialized on `main`; no history or remote was overwritten.
- The only pre-existing nested repository is the official clone under `upstream/original_repository/`. The entire `upstream/` tree is ignored and is not staged.
- GitHub CLI 2.106.0 was subsequently installed from GitHub's checksum-verified portable Windows archive and added to the current user's `PATH`. Authentication is still pending, so repository creation/upload remains blocked until the user completes browser login.
- No remote origin has been configured or invented.

## Upload-set audit

The candidate release contains project-owned source, configuration, tests, documentation, final summary tables, external-result provenance, and publication figures. Before adding this audit document, the upload set contained 143 files. The largest candidate was approximately 204 KiB; no candidate approached GitHub's large-file limits.

Included categories:

- `src/`, `scripts/`, `configs/`, and `tests/`;
- `environment.yml` and `requirements.txt`;
- English `README.md` and `UPSTREAM.md`;
- experiment design, implementation, findings, and audit documents;
- final reproduction/extension CSVs and evidence-level manifests;
- seven figures in PNG/PDF/SVG and their source manifest;
- user-provided result table/metric screenshots, transcription, hashes, and limitations.

Excluded through `.gitignore`:

- the unlicensed official upstream clone;
- paper PDFs and course assignment material;
- Conda/virtual environments and caches;
- Python caches and IDE/OS files;
- `work/`, `logs/`, `tmp/`, and `outputs/`;
- Smoke, Pilot, partial-10k, interrupted-Full, and base-stock raw run directories;
- model/optimizer checkpoints and weight formats;
- internal agent/session status files;
- common secret, credential, private-key, and local environment files.

No local file was deleted to prepare publication.

## Sensitive and portability audit

- No API key, access token, password, private-key header, GitHub token pattern, or credential file was found in the candidate set.
- No personal username, host name, or `C:\Users\...` path remains in the candidate set.
- Machine-specific `D:\Anaconda` commands were replaced with activated-environment or `conda run` commands.
- PowerShell setup and queue scripts now discover Conda/use a configurable Python command instead of a fixed drive path.
- All repository paths used by published scripts are relative to the project root or supplied as arguments.

## Upstream license and attribution

The pinned upstream commit `a7e5a3e83e21565a5799483bc534e39635ec65dd` contains no explicit license. Its source and nested Git history are excluded. `UPSTREAM.md` records attribution and the boundary between official components, compatibility code, and project-owned implementation. `scripts/fetch_upstream.ps1` and `scripts/fetch_upstream.sh` fetch and verify the pinned commit without redistributing it.

No new license is asserted for upstream code. The new repository intentionally does not present itself as the official implementation.

## Verification results

- Unit/integration tests: 49 passed, 0 failed, 0 skipped.
- Result figures: seven figures regenerated in PNG/PDF/SVG.
- PowerShell parsing: publication/setup/queue helpers passed.
- Pinned upstream fetch helper: passed against the existing clean checkout.
- README commands: train/evaluate/matrix/aggregate/plot entry points were previously executed or CLI-validated in the final project audit.
- Final result provenance: summary tables trace to `results/external/user_provided_2026-11-28/mean_results.csv` and its provenance record; per-seed raw evidence remains unavailable.

## Publication blocker and exact continuation commands

Open a new PowerShell window, authenticate through the browser, then create and push the private repository:

```powershell
gh auth login --hostname github.com --git-protocol https --web
gh auth status
gh repo create IOTA5201-RL-Final-Project `
  --private `
  --description "Reproduction and Extension of Multi-Agent Deep Reinforcement Learning for Multi-Echelon Inventory Management." `
  --source . --remote origin --push
```

Do not enter a password or personal access token into project files or chat. If the repository is created manually instead, verify it is Private and then run:

```powershell
git remote add origin https://github.com/<account>/IOTA5201-RL-Final-Project.git
git push -u origin main
```

Before either push, run `git remote -v`, `git status`, and `git diff --cached --check`. Never force push an existing repository.

## Remaining publication state

- GitHub URL: unavailable until repository creation.
- Visibility: intended Private, not yet created remotely.
- Upload: not performed because `gh` is unavailable.
- Local release commit: `b6add4c` (`Initial release: RL paper reproduction and extension for IOTA 5201`).

