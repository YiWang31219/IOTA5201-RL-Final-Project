"""Atomic run records and provenance helpers."""

from __future__ import annotations

import json
import os
import platform
import socket
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path: Path, payload: Dict[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    os.replace(str(temporary), str(path))


def _git_commit(directory: Path) -> Optional[str]:
    try:
        return subprocess.check_output(
            ["git", "-c", f"safe.directory={directory.as_posix()}", "-C", str(directory), "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def provenance(project_root: Path, device: str) -> Dict[str, Any]:
    import numpy
    import torch

    upstream = project_root / "upstream" / "original_repository"
    return {
        "recorded_at_utc": utc_now(),
        "hostname": socket.gethostname(),
        "platform": platform.platform(),
        "python": sys.version,
        "executable": sys.executable,
        "command_line": list(sys.argv),
        "numpy_version": numpy.__version__,
        "torch_version": torch.__version__,
        "device": device,
        "project_git_commit": _git_commit(project_root),
        "upstream_git_commit": _git_commit(upstream),
    }


def prepare_run(
    output_root: Path,
    experiment_id: str,
    *,
    resume: bool,
    skip_completed: bool,
) -> Tuple[Path, bool]:
    run_dir = Path(output_root) / experiment_id
    status_path = run_dir / "status.json"
    if run_dir.exists():
        status = None
        if status_path.is_file():
            status = json.loads(status_path.read_text(encoding="utf-8")).get("status")
        if status == "completed" and skip_completed:
            return run_dir, True
        if not resume:
            raise FileExistsError(
                f"Experiment directory already exists ({status or 'unknown'}): {run_dir}. "
                "Use --resume for an incomplete run or choose a new experiment_id."
            )
    else:
        run_dir.mkdir(parents=True, exist_ok=False)
    return run_dir, False


def set_status(run_dir: Path, status: str, **details: Any) -> None:
    if status not in {"not_started", "running", "interrupted", "completed", "failed"}:
        raise ValueError(f"Unsupported status: {status}")
    payload = {"status": status, "updated_at_utc": utc_now(), **details}
    atomic_json(Path(run_dir) / "status.json", payload)
