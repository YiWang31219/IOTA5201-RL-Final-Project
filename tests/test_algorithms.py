import math
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np
import torch

from src.algorithms import (
    HAPPOAlgorithm,
    OnPolicyConfig,
    PaperPPOAlgorithm,
    load_on_policy_config,
    run_evaluation_episode,
)
from src.baselines import BaseStockConfig, NonstationaryBaseStockPolicy
from src.environments import SerialInventoryEnv
from tests.helpers import PROJECT_ROOT, small_config


def smoke_algorithm_config(algorithm: str, seed: int = 7) -> OnPolicyConfig:
    return OnPolicyConfig(
        name=f"smoke_{algorithm}",
        algorithm=algorithm,
        rollout_length=4,
        n_rollout_threads=1,
        hidden_size=8,
        layer_count=1,
        recurrent_layers=1,
        actor_lr=1e-3,
        critic_lr=1e-3,
        optimizer_epsilon=1e-5,
        weight_decay=0.0,
        ppo_epochs=1,
        clip_parameter=0.2,
        mini_batches=1,
        entropy_coefficient=0.01,
        value_loss_coefficient=0.5,
        gamma=0.95,
        gae_lambda=0.95,
        huber_delta=10.0,
        use_value_normalization=False,
        seed=seed,
    )


def make_env(seed: int = 0):
    config = replace(small_config(episode_length=4), normalize_observations=True)
    return SerialInventoryEnv(config, seed=seed)


class AlgorithmTests(unittest.TestCase):
    def test_model_initialization_and_information_structure(self):
        happo = HAPPOAlgorithm(
            smoke_algorithm_config("happo"), 2, 5, 21
        )
        ppo = PaperPPOAlgorithm(
            smoke_algorithm_config("paper_ppo"), 2, 5, 21
        )
        self.assertEqual(happo.critic_spaces[0].shape, (10,))
        self.assertEqual(ppo.critic_spaces[0].shape, (5,))
        self.assertIsNot(happo.policy[0].actor, happo.policy[1].actor)
        self.assertIsNot(ppo.policy[0].actor, ppo.policy[1].actor)

    def test_formal_happo_and_ppo_configs_match_except_algorithm_identity(self):
        happo = load_on_policy_config(
            PROJECT_ROOT / "configs" / "algorithms" / "happo.json"
        )
        ppo = load_on_policy_config(
            PROJECT_ROOT / "configs" / "algorithms" / "paper_ppo.json"
        )
        self.assertEqual(happo.algorithm, "happo")
        self.assertEqual(ppo.algorithm, "paper_ppo")
        left = happo.__dict__.copy()
        right = ppo.__dict__.copy()
        left.pop("name")
        right.pop("name")
        left.pop("algorithm")
        right.pop("algorithm")
        self.assertEqual(left, right)

    def test_action_generation_validity_and_determinism(self):
        algorithm = HAPPOAlgorithm(
            smoke_algorithm_config("happo"), 2, 5, 21
        )
        obs = make_env().reset(demand_trace=[4, 8, 1, 0])
        algorithm.reset_states()
        first = algorithm.act(obs, deterministic=True)
        algorithm.reset_states()
        second = algorithm.act(obs, deterministic=True)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 2)
        self.assertTrue(all(0 <= action < 21 for action in first))

    def _assert_finite_update(self, algorithm, expected_factor_mode):
        env = make_env(seed=5)
        before = next(algorithm.policy[0].actor.parameters()).detach().clone()
        rollout = algorithm.collect_rollout([env], [[4, 8, 1, 0]])
        self.assertEqual(rollout["steps"], 4)
        for buffer in algorithm.buffer:
            self.assertTrue(np.isfinite(buffer.returns).all())
        result = algorithm.update()
        after = next(algorithm.policy[0].actor.parameters()).detach().clone()
        self.assertFalse(torch.equal(before, after))
        self.assertEqual(result["factor_updates"], 2)
        for agent_info in result["agents"]:
            self.assertTrue(agent_info)
            self.assertTrue(all(math.isfinite(value) for value in agent_info.values()))

        factors = [entry["factor"] for entry in algorithm.last_factor_sequence]
        self.assertTrue(np.allclose(factors[0], 1.0))
        if expected_factor_mode == "independent":
            self.assertTrue(all(np.allclose(factor, 1.0) for factor in factors))
        else:
            self.assertTrue(any(not np.allclose(factor, 1.0) for factor in factors[1:]))

    def test_happo_rollout_update_and_sequential_correction(self):
        algorithm = HAPPOAlgorithm(
            smoke_algorithm_config("happo", seed=10), 2, 5, 21
        )
        self._assert_finite_update(algorithm, expected_factor_mode="sequential")

    def test_paper_ppo_rollout_update_has_unit_factor(self):
        algorithm = PaperPPOAlgorithm(
            smoke_algorithm_config("paper_ppo", seed=11), 2, 5, 21
        )
        self._assert_finite_update(algorithm, expected_factor_mode="independent")

    def test_reward_source_differs_as_defined(self):
        trace = [[4, 8, 1, 0]]
        happo = HAPPOAlgorithm(smoke_algorithm_config("happo"), 2, 5, 21)
        ppo = PaperPPOAlgorithm(smoke_algorithm_config("paper_ppo"), 2, 5, 21)
        happo.collect_rollout([make_env(seed=1)], trace)
        ppo.collect_rollout([make_env(seed=1)], trace)
        happo_raw = np.asarray(happo.last_rollout_raw_rewards)
        happo_env = np.asarray(happo.last_rollout_environment_rewards)
        ppo_raw = np.asarray(ppo.last_rollout_raw_rewards)
        for agent_id in range(2):
            self.assertTrue(
                np.allclose(
                    happo.buffer[agent_id].rewards[:, 0, 0],
                    happo_env[:, agent_id],
                )
            )
            self.assertTrue(
                np.allclose(
                    ppo.buffer[agent_id].rewards[:, 0, 0],
                    ppo_raw[:, agent_id],
                )
            )
        self.assertFalse(np.allclose(happo_env, happo_raw))

    def test_checkpoint_save_load_preserves_deterministic_actions(self):
        obs = make_env().reset(demand_trace=[4, 8, 1, 0])
        for algorithm_name, cls in (
            ("happo", HAPPOAlgorithm),
            ("paper_ppo", PaperPPOAlgorithm),
        ):
            config = smoke_algorithm_config(algorithm_name, seed=12)
            original = cls(config, 2, 5, 21)
            original.reset_states()
            expected = original.act(obs, deterministic=True)

            work_dir = PROJECT_ROOT / "work"
            with tempfile.TemporaryDirectory(dir=work_dir) as temp_dir:
                original.save(Path(temp_dir))
                restored = cls(config, 2, 5, 21)
                restored.load(Path(temp_dir))
                restored.reset_states()
                actual = restored.act(obs, deterministic=True)
                self.assertEqual(actual, expected)

    def test_environment_interaction_for_both_learned_methods(self):
        for algorithm_name, cls in (
            ("happo", HAPPOAlgorithm),
            ("paper_ppo", PaperPPOAlgorithm),
        ):
            algorithm = cls(smoke_algorithm_config(algorithm_name), 2, 5, 21)
            env = make_env()
            obs = env.reset(demand_trace=[1, 2, 3, 4])
            algorithm.reset_states()
            for _ in range(4):
                actions = algorithm.act(obs, deterministic=True)
                obs, rewards, dones, infos = env.step(actions)
                self.assertEqual(len(rewards), 2)
                self.assertTrue(all(0 <= action <= 20 for action in actions))
            self.assertEqual(dones, [True, True])

    def test_unified_evaluator_accepts_learned_and_heuristic_methods(self):
        env = make_env()
        trace = [1, 2, 3, 4]
        learned = HAPPOAlgorithm(smoke_algorithm_config("happo"), 2, 5, 21)
        baseline = NonstationaryBaseStockPolicy(
            BaseStockConfig(
                name="unified_test",
                num_agents=2,
                lead_time=2,
                history_window=4,
                z_value=0.0,
                max_order=20,
                normalized_observations=True,
                observation_scale=20.0,
            ),
            warmup_histories=[[4] * 4, [4] * 4],
        )
        learned_result = run_evaluation_episode(learned, env, trace)
        baseline_result = run_evaluation_episode(baseline, env, trace)
        for result in (learned_result, baseline_result):
            self.assertEqual(result["periods"], 4)
            self.assertEqual(len(result["actions"]), 4)
            self.assertTrue(math.isfinite(result["total_cost"]))


if __name__ == "__main__":
    unittest.main()
