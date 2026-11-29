"""Training/evaluation lifecycle with protected experiment directories."""

from __future__ import annotations

import csv
import hashlib
import json
import random
import time
import traceback
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
import torch

from src.environments.demand import SeededDemandGenerator

from .config import ExperimentConfig
from .factory import PROJECT_ROOT, environment_config, make_environment, make_method, resolve_device, resolve_path
from .metrics import compute_episode_metrics, summarize_episode_metrics
from .records import atomic_json, prepare_run, provenance, set_status, utc_now


RESULT_COLUMNS = (
    "experiment_id",
    "experiment_type",
    "method",
    "scenario",
    "training_seed",
    "evaluation_seed",
    "training_steps",
    "cost_parameters",
    "average_cost",
    "bullwhip_effect",
    "training_time",
    "checkpoint_path",
    "status",
)


def _append_jsonl(path: Path, payload: Dict[str, Any]) -> None:
    with Path(path).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(payload, sort_keys=True) + "\n")


def _write_curve_svg(path: Path, rows: Sequence[Dict[str, Any]]) -> None:
    width, height, margin = 720, 320, 45
    if not rows:
        return
    xs = np.asarray([row["training_steps"] for row in rows], dtype=float)
    ys = np.asarray([row["mean_rollout_reward"] for row in rows], dtype=float)
    xspan = max(float(np.ptp(xs)), 1.0)
    yspan = max(float(np.ptp(ys)), 1.0)
    points = " ".join(
        f"{margin + (x-xs.min())/xspan*(width-2*margin):.1f},"
        f"{height-margin-(y-ys.min())/yspan*(height-2*margin):.1f}"
        for x, y in zip(xs, ys)
    )
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
        '<rect width="100%" height="100%" fill="white"/>'
        f'<line x1="{margin}" y1="{height-margin}" x2="{width-margin}" y2="{height-margin}" stroke="black"/>'
        f'<line x1="{margin}" y1="{margin}" x2="{margin}" y2="{height-margin}" stroke="black"/>'
        f'<polyline fill="none" stroke="#2563eb" stroke-width="2" points="{points}"/>'
        f'<text x="{width/2}" y="{height-8}" text-anchor="middle">Training steps</text>'
        f'<text x="14" y="{height/2}" transform="rotate(-90 14 {height/2})" text-anchor="middle">Mean rollout reward</text>'
        '</svg>'
    )
    Path(path).write_text(svg, encoding="utf-8")


def _write_curve_csv(path: Path, rows: Sequence[Dict[str, Any]]) -> None:
    if not rows:
        return
    with Path(path).open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _save_rng(path: Path) -> None:
    torch.save(
        {
            "python": random.getstate(),
            "numpy": np.random.get_state(),
            "torch": torch.get_rng_state(),
            "cuda": torch.cuda.get_rng_state_all() if torch.cuda.is_available() else None,
        },
        path,
    )


def _load_rng(path: Path) -> None:
    state = torch.load(path, map_location="cpu")
    random.setstate(state["python"])
    np.random.set_state(state["numpy"])
    torch.set_rng_state(state["torch"])
    if state["cuda"] is not None and torch.cuda.is_available():
        torch.cuda.set_rng_state_all(state["cuda"])


def _checkpoint(method, checkpoint_dir: Path, steps: int, updates: int, elapsed: float) -> None:
    checkpoint_dir.mkdir(parents=True, exist_ok=False)
    method.save(checkpoint_dir / "model")
    _save_rng(checkpoint_dir / "rng_state.pt")
    atomic_json(
        checkpoint_dir / "training_state.json",
        {"training_steps": steps, "updates": updates, "elapsed_seconds": elapsed},
    )


def _result_record(
    config: ExperimentConfig,
    status: str,
    *,
    average_cost: Optional[float] = None,
    bullwhip_effect: Optional[float] = None,
    training_time: Optional[float] = None,
    checkpoint_path: Optional[str] = None,
) -> Dict[str, Any]:
    env = environment_config(config)
    return {
        "experiment_id": config.experiment_id,
        "experiment_type": config.experiment_type,
        "method": config.method,
        "scenario": env.name,
        "training_seed": config.training_seed,
        "evaluation_seed": config.evaluation_seed,
        "training_steps": config.training_steps,
        "cost_parameters": {
            "holding": list(env.holding_costs),
            "backorder": list(env.backorder_costs),
            "fixed_order": env.fixed_order_cost,
        },
        "average_cost": average_cost,
        "bullwhip_effect": bullwhip_effect,
        "training_time": training_time,
        "checkpoint_path": checkpoint_path,
        "status": status,
    }


def train_experiment(
    config: ExperimentConfig,
    *,
    resume: bool = False,
    skip_completed: bool = True,
    stop_after_updates: Optional[int] = None,
) -> Dict[str, Any]:
    """Train to the requested transition count; never evaluates final test data."""
    config.validate()
    if stop_after_updates is not None and stop_after_updates <= 0:
        raise ValueError("stop_after_updates must be positive")
    run_dir, skipped = prepare_run(
        resolve_path(config.output_root), config.experiment_id,
        resume=resume, skip_completed=skip_completed,
    )
    if skipped:
        return {"status": "skipped", "run_dir": str(run_dir)}
    atomic_json(run_dir / "config_resolved.json", config.to_dict())
    set_status(run_dir, "running", phase="training", requested_device=config.device, started_at_utc=utc_now())
    start = time.perf_counter()
    try:
        device = resolve_device(config.device)
        atomic_json(run_dir / "provenance.json", provenance(PROJECT_ROOT, device))
        method = make_method(config, device)
        checkpoint_root = resolve_path(config.checkpoint_root) / config.experiment_id
        checkpoint_root.mkdir(parents=True, exist_ok=True)
        if config.method == "base_stock":
            target = checkpoint_root / "baseline"
            if target.exists():
                raise FileExistsError(f"Checkpoint already exists: {target}")
            method.save(target)
            elapsed = time.perf_counter() - start
            result = _result_record(config, "completed", training_time=elapsed, checkpoint_path=str(target))
            atomic_json(run_dir / "result_record.json", result)
            set_status(run_dir, "completed", phase="training", training_steps=0, result_path=str(run_dir / "result_record.json"))
            return result

        batch_steps = method.episode_length * method.n_rollout_threads
        if config.training_steps % batch_steps:
            raise ValueError(
                f"training_steps must be a multiple of rollout batch {batch_steps}"
            )
        steps = updates = 0
        prior_elapsed = 0.0
        curves: List[Dict[str, Any]] = []
        if resume:
            checkpoints = sorted(checkpoint_root.glob("step_*"))
            if not checkpoints:
                raise FileNotFoundError("--resume requested but no checkpoint exists")
            latest = checkpoints[-1]
            state = json.loads((latest / "training_state.json").read_text(encoding="utf-8"))
            steps, updates = int(state["training_steps"]), int(state["updates"])
            prior_elapsed = float(state["elapsed_seconds"])
            method.load(latest / "model")
            _load_rng(latest / "rng_state.pt")
            curve_path = run_dir / "training_curve.csv"
            if curve_path.is_file():
                with curve_path.open(newline="", encoding="utf-8") as stream:
                    curves = [dict(row) for row in csv.DictReader(stream)]
                    for row in curves:
                        row["update"] = int(row["update"])
                        row["training_steps"] = int(row["training_steps"])
                        row["mean_rollout_reward"] = float(row["mean_rollout_reward"])

        invocation_updates = 0
        while steps < config.training_steps:
            envs = [
                make_environment(config, config.training_seed * 1_000_003 + updates * method.n_rollout_threads + index)
                for index in range(method.n_rollout_threads)
            ]
            rollout = method.collect_rollout(envs)
            before_parameters = [
                [parameter.detach().cpu().clone() for parameter in policy.actor.parameters()]
                for policy in method.policy
            ]
            train_info = method.update()
            actor_delta = 0.0
            for agent_id, policy in enumerate(method.policy):
                for before, after in zip(before_parameters[agent_id], policy.actor.parameters()):
                    difference = after.detach().cpu() - before
                    actor_delta += float(torch.sum(difference * difference))
            actor_delta = actor_delta ** 0.5
            if not np.isfinite(actor_delta):
                raise FloatingPointError("Non-finite actor parameter update norm")
            steps += int(rollout["steps"])
            updates += 1
            invocation_updates += 1
            curve = {
                "update": updates,
                "training_steps": steps,
                "mean_rollout_reward": float(rollout["mean_reward"]),
                "actor_parameter_delta_l2": actor_delta,
            }
            curves.append(curve)
            _append_jsonl(run_dir / "training_log.jsonl", {**curve, "train_info": train_info})
            _write_curve_csv(run_dir / "training_curve.csv", curves)
            _write_curve_svg(run_dir / "training_curve.svg", curves)
            should_stop = (
                stop_after_updates is not None
                and invocation_updates >= stop_after_updates
                and steps < config.training_steps
            )
            if updates % config.checkpoint_interval_updates == 0 or steps == config.training_steps or should_stop:
                elapsed = prior_elapsed + time.perf_counter() - start
                _checkpoint(method, checkpoint_root / f"step_{steps:012d}", steps, updates, elapsed)
            if should_stop:
                elapsed = prior_elapsed + time.perf_counter() - start
                interrupted_checkpoint = checkpoint_root / f"step_{steps:012d}" / "model"
                result = _result_record(
                    config, "interrupted", training_time=elapsed,
                    checkpoint_path=str(interrupted_checkpoint),
                )
                result["completed_training_steps"] = steps
                atomic_json(run_dir / "result_record.json", result)
                set_status(
                    run_dir, "interrupted", phase="training", training_steps=steps,
                    result_path=str(run_dir / "result_record.json"),
                )
                return result

        elapsed = prior_elapsed + time.perf_counter() - start
        final_checkpoint = checkpoint_root / f"step_{steps:012d}" / "model"
        result = _result_record(config, "completed", training_time=elapsed, checkpoint_path=str(final_checkpoint))
        atomic_json(run_dir / "result_record.json", result)
        set_status(run_dir, "completed", phase="training", training_steps=steps, result_path=str(run_dir / "result_record.json"))
        return result
    except Exception as error:
        atomic_json(run_dir / "failure.json", {"error": repr(error), "traceback": traceback.format_exc()})
        atomic_json(run_dir / "result_record.json", _result_record(config, "failed"))
        set_status(run_dir, "failed", phase="training", error=repr(error))
        raise


def _episode(method, env, trace: Sequence[int], deterministic: bool) -> Dict[str, Any]:
    observations = env.reset(train=False, demand_trace=trace)
    method.reset_states()
    actions: List[List[int]] = []
    holding: List[List[float]] = []
    backorder_cost: List[List[float]] = []
    other_cost: List[List[float]] = []
    inventories: List[List[float]] = []
    backorders: List[List[float]] = []
    for period in range(env.config.episode_length):
        order = method.act(observations, deterministic=deterministic)
        observations, _, dones, infos = env.step(order)
        method.observe_transition([float(trace[period])] + [float(x) for x in order[:-1]])
        inventory = env.inventory
        backlog = env.backlog
        actions.append([int(x) for x in order])
        inventories.append([float(x) for x in inventory])
        backorders.append([float(x) for x in backlog])
        holding.append([inventory[i] * env.config.holding_costs[i] for i in range(env.agent_num)])
        backorder_cost.append([backlog[i] * env.config.backorder_costs[i] for i in range(env.agent_num)])
        other_cost.append([
            float(infos[i]["stage_cost"]) - holding[-1][i] - backorder_cost[-1][i]
            for i in range(env.agent_num)
        ])
    if not all(dones):
        raise RuntimeError("evaluation episode did not terminate")
    metrics = compute_episode_metrics(
        actions=actions,
        external_demand=trace,
        holding_costs=holding,
        backorder_costs=backorder_cost,
        inventories=inventories,
        backorders=backorders,
        other_costs=other_cost,
    )
    return {
        "metrics": metrics,
        "trajectory": {
            "external_demand": [int(value) for value in trace],
            "actions": actions,
            "inventories": inventories,
            "backorders": backorders,
            "holding_costs": holding,
            "backorder_costs": backorder_cost,
            "other_costs": other_cost,
        },
    }


def _evaluation_traces(config: ExperimentConfig, split: str):
    env = make_environment(config, config.evaluation_seed)
    if split == "testing":
        records = env.eval_trace_records[: config.evaluation_traces]
        return [(row.name, list(row.values), row.sha256) for row in records]
    if split != "validation":
        raise ValueError("split must be validation or testing")
    env_config = environment_config(config)
    result = []
    for index in range(config.evaluation_traces):
        generator = SeededDemandGenerator(config.evaluation_seed + index, env_config.demand)
        values = generator.generate(env_config.episode_length)
        digest = hashlib.sha256(json.dumps(values).encode("utf-8")).hexdigest()
        result.append((f"validation_seed_{config.evaluation_seed + index}", values, digest))
    return result


def evaluate_experiment(
    config: ExperimentConfig,
    *,
    split: str,
    checkpoint_path: Optional[Path] = None,
    skip_completed: bool = True,
) -> Dict[str, Any]:
    """Deterministically evaluate on validation or immutable testing traces."""
    config.validate()
    run_dir, skipped = prepare_run(
        resolve_path(config.output_root), config.experiment_id,
        resume=False, skip_completed=skip_completed,
    )
    if skipped:
        return {"status": "skipped", "run_dir": str(run_dir)}
    atomic_json(run_dir / "config_resolved.json", config.to_dict())
    set_status(run_dir, "running", phase="evaluation", split=split, requested_device=config.device, started_at_utc=utc_now())
    start = time.perf_counter()
    try:
        device = resolve_device(config.device)
        atomic_json(run_dir / "provenance.json", provenance(PROJECT_ROOT, device))
        method = make_method(config, device)
        if checkpoint_path is not None:
            method.load(Path(checkpoint_path))
        elif config.method != "base_stock":
            raise ValueError("learned-policy evaluation requires checkpoint_path")
        traces = _evaluation_traces(config, split)
        metrics = []
        for name, trace, digest in traces:
            env = make_environment(config, config.evaluation_seed)
            episode = _episode(method, env, trace, config.deterministic_evaluation)
            row = episode["metrics"]
            row.update({"trace_name": name, "trace_sha256": digest, "split": split})
            metrics.append(row)
            _append_jsonl(run_dir / "trace_metrics.jsonl", row)
            safe_name = "".join(character if character.isalnum() or character in "-_." else "_" for character in name)
            atomic_json(run_dir / "trajectories" / f"{safe_name}.json", episode["trajectory"])
        summary = summarize_episode_metrics(metrics)
        summary.update({"split": split, "evaluation_seed": config.evaluation_seed})
        atomic_json(run_dir / "evaluation_summary.json", summary)
        elapsed = time.perf_counter() - start
        result = _result_record(
            config,
            "completed",
            average_cost=summary["average_total_cost"],
            bullwhip_effect=summary["bullwhip_effect"],
            training_time=None,
            checkpoint_path=None if checkpoint_path is None else str(checkpoint_path),
        )
        result["evaluation_time"] = elapsed
        result["split"] = split
        atomic_json(run_dir / "result_record.json", result)
        set_status(run_dir, "completed", phase="evaluation", split=split, result_path=str(run_dir / "result_record.json"))
        return result
    except Exception as error:
        atomic_json(run_dir / "failure.json", {"error": repr(error), "traceback": traceback.format_exc()})
        atomic_json(run_dir / "result_record.json", _result_record(config, "failed"))
        set_status(run_dir, "failed", phase="evaluation", split=split, error=repr(error))
        raise
