# Upstream Code and Attribution

This is an independent IOTA 5201 course project, not the official implementation of the paper.

## Official source

- Repository: <https://github.com/xiaotianliu01/Multi-Agent-Deep-Reinforcement-Learning-on-Multi-Echelon-Inventory-Management>
- Branch: `main`
- Pinned commit: `a7e5a3e83e21565a5799483bc534e39635ec65dd`
- Paper DOI: <https://doi.org/10.1177/10591478241305863>

The inspected upstream snapshot contains no explicit `LICENSE`, `COPYING`, `NOTICE`, package-license field, or source-file license notice. It is therefore excluded from this repository. No license is asserted or added on behalf of the original authors.

Run `scripts/fetch_upstream.ps1` on Windows or `scripts/fetch_upstream.sh` on Linux/macOS to clone and check out the exact commit under `upstream/original_repository/`. The scripts do not pull, modify, or redistribute upstream source.

## Provenance boundaries

### Original upstream components used at runtime

- HAPPO actor and critic networks;
- categorical action head and neural-network utilities;
- HAPPO/PPO trainer, replay buffer, GAE, and ValueNorm;
- sequential HAPPO importance-ratio update logic;
- serial supply-chain state-transition implementation;
- official synthetic demand trace files after the upstream clone is fetched.

### Project-owned compatibility and correction layer

- configurable serial-environment adapter;
- deterministic trace sorting, hashing, seeding, and injection;
- corrected exact-horizon termination and 200-action metrics;
- protected experiment directories, statuses, resume state, and provenance;
- standalone deterministic evaluation and result aggregation.

### Project-owned new implementation

- paper-defined independent PPO baseline;
- causal non-stationary Base Stock baseline from the electronic companion;
- unified training/evaluation pipeline;
- configurations, tests, experiment management, analysis, and visualization.

The project-owned files do not grant redistribution rights for upstream code or paper PDFs.

