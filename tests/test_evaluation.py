import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from src.pipeline.config import ExperimentConfig
from src.pipeline.runner import _evaluation_traces, evaluate_experiment, train_experiment
from tests.helpers import PROJECT_ROOT, small_config


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=PROJECT_ROOT / "work")
        self.root = Path(self.temp.name)
        scenario = small_config(episode_length=4)
        scenario_payload = {
            "name": scenario.name,
            "num_echelons": scenario.num_echelons,
            "lead_time": scenario.lead_time,
            "episode_length": scenario.episode_length,
            "initial_inventory": scenario.initial_inventory,
            "initial_pipeline_order": scenario.initial_pipeline_order,
            "holding_costs": list(scenario.holding_costs),
            "backorder_costs": list(scenario.backorder_costs),
            "max_order": scenario.max_order,
            "alpha": scenario.alpha,
            "reward_mode": scenario.reward_mode,
            "normalize_observations": True,
            "fixed_order_cost": scenario.fixed_order_cost,
            "demand": scenario.demand.__dict__,
        }
        self.scenario_path = self.root / "scenario.json"
        self.scenario_path.write_text(json.dumps(scenario_payload), encoding="utf-8")
        algorithm = {
            "name": "pipeline_smoke_happo", "algorithm": "happo",
            "rollout_length": 4, "n_rollout_threads": 1,
            "hidden_size": 8, "layer_count": 1, "recurrent_layers": 1,
            "actor_lr": 0.001, "critic_lr": 0.001,
            "optimizer_epsilon": 0.00001, "weight_decay": 0.0,
            "ppo_epochs": 1, "clip_parameter": 0.2, "mini_batches": 1,
            "entropy_coefficient": 0.01, "value_loss_coefficient": 0.5,
            "gamma": 0.95, "gae_lambda": 0.95, "huber_delta": 10.0,
            "use_value_normalization": False, "seed": 0,
        }
        self.algorithm_path = self.root / "algorithm.json"
        self.algorithm_path.write_text(json.dumps(algorithm), encoding="utf-8")
        self.config = ExperimentConfig(
            experiment_id="tiny_train", experiment_type="diagnostic",
            mode="smoke", method="happo",
            scenario_config=str(self.scenario_path),
            algorithm_config=str(self.algorithm_path), baseline_config=None,
            training_seed=3, evaluation_seed=300,
            training_steps=4, episode_length=4, device="cpu",
            output_root=str(self.root / "runs"),
            checkpoint_root=str(self.root / "checkpoints"),
            holding_costs=(1.0, 1.0), backorder_costs=(1.0, 1.0),
            checkpoint_interval_updates=1, evaluation_traces=1,
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_minimal_train_resume_evaluate_and_completion_skip(self):
        trained = train_experiment(self.config)
        self.assertEqual(trained["status"], "completed")
        run_dir = Path(self.config.output_root) / self.config.experiment_id
        for name in ("training_log.jsonl", "training_curve.csv", "training_curve.svg",
                     "config_resolved.json", "provenance.json", "status.json"):
            self.assertTrue((run_dir / name).is_file(), name)
        self.assertEqual(train_experiment(self.config)["status"], "skipped")
        with self.assertRaises(FileExistsError):
            train_experiment(self.config, skip_completed=False)

        (run_dir / "status.json").write_text(json.dumps({"status": "failed"}), encoding="utf-8")
        resumed_config = replace(self.config, training_steps=8)
        resumed = train_experiment(resumed_config, resume=True, skip_completed=False)
        self.assertEqual(resumed["training_steps"], 8)
        checkpoint = Path(resumed["checkpoint_path"])
        self.assertTrue((checkpoint / "metadata.json").is_file())

        evaluation_config = replace(
            resumed_config,
            experiment_id="tiny_testing",
            training_steps=8,
        )
        evaluated = evaluate_experiment(
            evaluation_config, split="testing", checkpoint_path=checkpoint
        )
        self.assertEqual(evaluated["status"], "completed")
        self.assertIsNotNone(evaluated["average_cost"])
        eval_dir = Path(evaluation_config.output_root) / evaluation_config.experiment_id
        self.assertTrue((eval_dir / "trace_metrics.jsonl").is_file())
        self.assertEqual(evaluate_experiment(
            evaluation_config, split="testing", checkpoint_path=checkpoint
        )["status"], "skipped")

    def test_controlled_interruption_and_resume(self):
        interrupted_config = replace(
            self.config, experiment_id="controlled_interrupt", training_steps=8
        )
        interrupted = train_experiment(interrupted_config, stop_after_updates=1)
        self.assertEqual(interrupted["status"], "interrupted")
        self.assertEqual(interrupted["completed_training_steps"], 4)
        resumed = train_experiment(
            interrupted_config, resume=True, skip_completed=False
        )
        self.assertEqual(resumed["status"], "completed")
        self.assertEqual(resumed["training_steps"], 8)

    def test_validation_and_testing_partitions_are_distinct_and_method_independent(self):
        validation = _evaluation_traces(self.config, "validation")
        testing = _evaluation_traces(self.config, "testing")
        ppo_config = replace(self.config, method="paper_ppo")
        self.assertNotEqual(validation[0][2], testing[0][2])
        self.assertEqual(testing, _evaluation_traces(ppo_config, "testing"))
        self.assertTrue(validation[0][0].startswith("validation_seed_"))

    def test_failed_run_records_status_without_fake_metrics(self):
        invalid = replace(self.config, experiment_id="invalid_steps", training_steps=5)
        with self.assertRaises(ValueError):
            train_experiment(invalid)
        record = json.loads(
            (Path(invalid.output_root) / invalid.experiment_id / "result_record.json").read_text(encoding="utf-8")
        )
        self.assertEqual(record["status"], "failed")
        self.assertIsNone(record["average_cost"])
        self.assertIsNone(record["bullwhip_effect"])

    def test_cuda_request_fails_explicitly_when_unavailable(self):
        import torch
        if torch.cuda.is_available():
            self.skipTest("host has CUDA")
        with self.assertRaises(RuntimeError):
            train_experiment(replace(self.config, experiment_id="cuda", device="cuda"))
        status = json.loads(
            (Path(self.config.output_root) / "cuda" / "status.json").read_text(encoding="utf-8")
        )
        self.assertEqual(status["status"], "failed")


if __name__ == "__main__":
    unittest.main()
