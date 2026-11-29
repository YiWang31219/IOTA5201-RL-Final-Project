# Code and Experiment Submission Checklist

## Include

- [x] `README.md`.
- [x] `AGENTS.md` and `PROJECT_STATUS.md` as internal provenance records.
- [x] `environment.yml` and `requirements.txt`.
- [x] `src/`, `scripts/`, `configs/`, and `tests/`.
- [x] Relevant `docs/`, especially assignment compliance, experiment plans, metric definitions, findings, and final audit.
- [x] Final CSV tables under `results/reproduction/` and `results/extension/`.
- [x] `results/experiment_manifest.csv`, `results/phase11_data_audit.csv`, and external provenance/hashes.
- [x] `figures/` in PNG/PDF/SVG plus `figure_manifest.csv`.
- [x] Paper citation and upstream URL/commit instructions.

## Exclude from a compact submission archive

- [ ] Conda environments or package caches.
- [ ] `__pycache__`, `.pyc`, editor caches, and temporary PDF renders.
- [ ] `work/final_audit/` unless the instructor requests raw Smoke evidence.
- [ ] Large Smoke/Pilot checkpoints and intermediate checkpoints not needed to support a reported claim.
- [ ] Interrupted 100k/174k local Full checkpoint unless explicitly requested for audit.
- [ ] Duplicate archived plots or regenerated cache files.
- [ ] Unrelated user files.

Do not delete these retained workspace artifacts merely to prepare the archive; construct the archive from an allow-list.

## Upstream license action

- [ ] Decide whether the private course archive is permitted to contain the upstream clone.
- [ ] If uncertain, exclude `upstream/original_repository/` and include the URL, branch `main`, commit `a7e5a3e83e21565a5799483bc534e39635ec65dd`, and clone instructions.
- [ ] Do not attach a new open-source license to upstream files.
- [ ] Obtain author clarification before any public redistribution.

## Manual checks before submission

- [ ] Replace machine-specific absolute Python paths in any report snippets if the archive will run elsewhere.
- [ ] Verify the archive on a clean directory or second machine.
- [ ] Confirm final CSVs and figures match the report numbers exactly.
- [ ] Keep `PARTIAL` labels for local Full reproduction and external-result reproducibility.
- [ ] State that SD/CI and statistical significance are unavailable for final ten-seed means.
- [ ] State that the external global Bullwhip metric differs from the paper's Table 2 metrics.
- [ ] Add the later IEEE report and presentation/video only after they are created and checked.

## Suggested project-owned allow-list

```text
README.md
environment.yml
requirements.txt
src/
scripts/
configs/
tests/
docs/
figures/
results/reproduction/*.csv
results/extension/*.csv
results/experiment_manifest.csv
results/phase11_data_audit.csv
results/external/user_provided_2026-11-28/{mean_results.csv,provenance.json,README.md}
```

The paper PDFs may be cited rather than redistributed if copyright or submission policy is uncertain.

