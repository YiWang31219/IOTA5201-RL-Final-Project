#!/usr/bin/env python
"""Record a non-training health check for the IOTA 5201 environment."""

from __future__ import annotations

import argparse
import importlib
import json
import os
import platform
import random
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict


sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT / "upstream" / "original_repository"


def package_version(name: str) -> str:
    try:
        from importlib import metadata

        return metadata.version(name)
    except Exception as exc:  # pragma: no cover - diagnostic path
        return f"UNAVAILABLE: {type(exc).__name__}: {exc}"


def import_check(module_name: str) -> Dict[str, Any]:
    try:
        module = importlib.import_module(module_name)
        return {
            "status": "PASS",
            "module_file": str(getattr(module, "__file__", None)),
        }
    except Exception as exc:
        return {
            "status": "FAIL",
            "error": f"{type(exc).__name__}: {exc}",
        }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    disk = shutil.disk_usage(ROOT.anchor or str(ROOT))
    result: Dict[str, Any] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "project_root": str(ROOT),
        "upstream_root": str(UPSTREAM),
        "system": {
            "platform": platform.platform(),
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "logical_cpu_count": os.cpu_count(),
            "python_version": platform.python_version(),
            "python_executable": sys.executable,
            "user_site_enabled": bool(getattr(sys.flags, "no_user_site", 0) == 0),
            "disk_total_bytes": disk.total,
            "disk_free_bytes": disk.free,
        },
        "packages": {},
        "imports": {},
        "torch": {},
        "upstream": {},
    }

    package_names = [
        "numpy",
        "torch",
        "absl-py",
        "gym",
        "tensorboardX",
        "protobuf",
        "typing-extensions",
    ]
    result["packages"] = {name: package_version(name) for name in package_names}

    for module_name in ["numpy", "torch", "absl", "gym", "tensorboardX"]:
        result["imports"][module_name] = import_check(module_name)

    required_failures = [
        name
        for name, check in result["imports"].items()
        if check["status"] != "PASS"
    ]

    try:
        import torch

        cpu_a = torch.tensor([1.0, 2.0])
        cpu_b = torch.tensor([3.0, 4.0])
        cpu_value = float(torch.dot(cpu_a, cpu_b).item())
        cuda_available = bool(torch.cuda.is_available())
        torch_result: Dict[str, Any] = {
            "version": torch.__version__,
            "built_cuda_version": torch.version.cuda,
            "cuda_available": cuda_available,
            "cuda_device_count": int(torch.cuda.device_count()),
            "cpu_tensor_dot": cpu_value,
            "cpu_tensor_status": "PASS" if cpu_value == 11.0 else "FAIL",
            "gpu_tensor_status": "SKIP_NO_CUDA",
        }
        if cuda_available:
            device = torch.device("cuda:0")
            props = torch.cuda.get_device_properties(device)
            gpu_value = float(torch.dot(cpu_a.to(device), cpu_b.to(device)).cpu().item())
            torch_result.update(
                {
                    "gpu_name": props.name,
                    "gpu_total_memory_bytes": int(props.total_memory),
                    "gpu_tensor_dot": gpu_value,
                    "gpu_tensor_status": "PASS" if gpu_value == 11.0 else "FAIL",
                }
            )
        result["torch"] = torch_result
        if torch_result["cpu_tensor_status"] != "PASS":
            required_failures.append("torch_cpu_tensor")
        if cuda_available and torch_result["gpu_tensor_status"] != "PASS":
            required_failures.append("torch_gpu_tensor")
    except Exception as exc:
        result["torch"] = {
            "status": "FAIL",
            "error": f"{type(exc).__name__}: {exc}",
        }
        required_failures.append("torch_runtime")

    sys.path.insert(0, str(UPSTREAM))
    result["upstream"]["algorithm_policy_import"] = import_check(
        "algorithms.happo_policy"
    )
    result["upstream"]["algorithm_trainer_import"] = import_check(
        "algorithms.happo_trainer"
    )
    result["upstream"]["serial_environment_import"] = import_check("envs.serial")

    original_cwd = Path.cwd()
    try:
        os.chdir(UPSTREAM)
        random.seed(0)
        import numpy as np

        np.random.seed(0)
        from envs.serial import Env

        env = Env()
        obs = env.reset(train=True, normalize=True)
        next_obs, reward, done, info = env.step([0, 0, 0], one_hot=False)
        result["upstream"]["serial_environment_smoke"] = {
            "status": "PASS",
            "agent_count": env.agent_num,
            "observation_shapes": [list(np.asarray(x).shape) for x in obs],
            "next_observation_shapes": [list(np.asarray(x).shape) for x in next_obs],
            "reward_shape": list(np.asarray(reward).shape),
            "done_count": len(done),
            "info_count": len(info),
        }
    except Exception as exc:
        result["upstream"]["serial_environment_smoke"] = {
            "status": "FAIL",
            "error": f"{type(exc).__name__}: {exc}",
        }
    finally:
        os.chdir(original_cwd)

    for name, check in result["upstream"].items():
        if check.get("status") != "PASS":
            required_failures.append(name)

    result["overall_status"] = "PASS" if not required_failures else "FAIL"
    result["required_failures"] = sorted(set(required_failures))

    rendered = json.dumps(result, indent=2, ensure_ascii=False)
    print(rendered)
    if args.output is not None:
        output_path = args.output.resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered + "\n", encoding="utf-8")
        print(f"WROTE {output_path}")

    return 0 if result["overall_status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
