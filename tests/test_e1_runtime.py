"""T03 worker and negative contract examples. Linux namespace isolation required."""

from copy import deepcopy
import os
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from prototypes.e1.activity.Experiment import Experiment, check_config
from prototypes.e1.demo import baseline, HERE
from prototypes.e1.entity import Module, Role, VERSIONS, combine
from prototypes.e1.interface.LocalWorker import LocalWorker


def settings():
    return baseline() | dict.fromkeys(VERSIONS.values(), 1)


class ConfigTests(unittest.TestCase):
    def test_missing_settings_do_not_use_defaults(self):
        config = settings()
        check_config(config)
        for field in (*VERSIONS.values(), "epochs", "seed", "model_options"):
            incomplete = config.copy()
            del incomplete[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                check_config(incomplete)
        incomplete = deepcopy(config)
        del incomplete["training"]["gamma"]
        with self.assertRaises(ValueError):
            check_config(incomplete)

    def test_observation_requires_a_boolean_before_catalogue_access(self):
        with self.assertRaisesRegex(ValueError, "observe_replay"):
            Experiment(None, None).run(settings(), observe_replay="false")

    def test_trace_bounds_checked_before_registration(self):
        for selection in [[0], [5], [1, 1], [True], "1"]:
            with self.assertRaisesRegex(ValueError, "trace_episodes"):
                Experiment(None, None).run(settings(), trace_episodes=selection)

    def test_same_pin_is_shared_between_roles(self):
        modules = [Module(role, 1, "", "A-B==1" if role == Role.MODEL else "a_b==1", "client")
                   for role in Role]
        self.assertEqual(combine(modules), {"a-b": "1"})


def fixture_wheel(directory, number):
    """Two tiny local distributions. No package index or host installation."""
    name = f"e1_marker-{number}"
    info = name + ".dist-info"
    with ZipFile(Path(directory) / f"{name}-py3-none-any.whl", "w") as wheel:
        wheel.writestr("e1_marker.py", f"VALUE = {number}")
        wheel.writestr(info + "/WHEEL", "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n")
        wheel.writestr(info + "/METADATA", f"Metadata-Version: 2.1\nName: e1-marker\nVersion: {number}\n")
        wheel.writestr(info + "/RECORD", "")


@unittest.skipUnless(os.environ.get("SNAKELAB_E1_LOCAL"), "requires Linux worker namespaces")
class RuntimeTests(unittest.TestCase):
    def run_modules(self, **updates):
        sources = {role: (HERE / "builtin" / f"{role}.py").read_text() for role in Role}
        return LocalWorker().call("run", config=settings(), sources=sources | updates, pins={})

    def test_neuromancer_thread_setting_reaches_the_model(self):
        worker = LocalWorker()
        command = worker.command()
        index = command.index("--clearenv") + 1
        command[index:index] = ["--setenv", "SNAKELAB_TORCH_THREADS", "11"]
        sources = {role: (HERE / "builtin" / f"{role}.py").read_text() for role in Role}
        sources[Role.MODEL] += """
import torch
original = build_model
def build_model(config):
    assert torch.get_num_threads() == 11
    return original(config)
"""
        with patch.object(worker, "command", return_value=command):
            report = worker.call("run", config=settings() | {"epochs": 1}, sources=sources, pins={})
        self.assertEqual(report["status"], "completed", report)
        self.assertEqual(report["torch_threads"], 11)

    def test_trace_observes_real_actions_without_changing_run(self):
        sources = {role: (HERE / "builtin" / f"{role}.py").read_text() for role in Role}
        worker = LocalWorker()
        control = worker.call("run", config=settings(), sources=sources, pins={})
        observed = worker.call("run", config=settings(), sources=sources, pins={}, trace_episodes=[2])
        self.assertEqual(control["torch_threads"], 1)
        traces = observed.pop("traces")
        self.assertEqual(observed, control)
        self.assertEqual(list(traces), ["2"])
        rows = traces["2"]
        episode = control["epochs"][1]
        self.assertEqual(len(rows), episode["steps"])
        self.assertEqual(rows[-1]["outcome"], episode["outcome"])
        self.assertTrue(rows[-1]["terminal"])
        self.assertEqual(sum(m["action_source"] == "epsilon" for m in rows), episode["epsilon_injections"])
        for move in rows:
            self.assertEqual(len(move["observation"]), 24)
            if move["action_source"] == "epsilon":
                self.assertIsNone(move["model_action"])
                self.assertIsNone(move["model_output"])
            else:
                self.assertEqual(len(move["model_output"]), 3)
                self.assertEqual(move["model_action"], move["executed_action"])

    def test_batch_counts_skip_empty_samples_and_capture_before_training(self):
        config = settings()
        config["epochs"] = 2
        config["training"]["batch_size"] = 8
        sources = {Role.MODEL: (HERE / "builtin/model.py").read_text(), Role.REPLAY: """
import numpy as np
def validate_config(config): return []
class Replay:
    calls = 0
    def append(self, transition): pass
    def sample(self):
        self.calls += 1
        if self.calls == 1:
            return None
        states = np.zeros((8, 4, 24), dtype=np.float32)
        return dict(states=states, next_states=states, actions=np.zeros(8, dtype=np.int64),
                    rewards=np.array([-10, 10, 0, 0, 0, 0, 0, 0], dtype=np.float32),
                    dones=np.array([True, self.calls == 4] + [False] * 6))
def build_replay(config): return Replay()
""", Role.TRAINING: """
def validate_config(config): return []
def build_trainer(config, model, replay):
    class Trainer:
        def train(self):
            for _ in range(2):
                batch = replay.sample()
                if batch is not None:
                    assert batch["rewards"].tolist() == [-10, 10, 0, 0, 0, 0, 0, 0]
                    batch["rewards"].fill(0)
            return 0.0
    return Trainer()
"""}
        worker = LocalWorker()
        control = worker.call("run", config=config, sources=sources, pins={})
        result = worker.call("run", config=config, sources=sources, pins={}, observe_replay=True)
        self.assertEqual(result["status"], "completed", result)
        self.assertEqual(result["replay_calls"]["sample"], 4)
        self.assertEqual(result["replay_calls"]["batches"], 3)
        self.assertEqual(result.pop("replay_batches"), [
            dict(episode=1, sample=2, size=8, terminal=1, positive_reward=1),
            dict(episode=2, sample=3, size=8, terminal=1, positive_reward=1),
            dict(episode=2, sample=4, size=8, terminal=2, positive_reward=1),
        ])
        self.assertEqual(result, control)

        # A later failure must discard previously observed batches.
        sources[Role.TRAINING] = sources[Role.TRAINING].replace(
            "return 0.0", "raise RuntimeError('after sampling')")
        failed = worker.call("run", config=config, sources=sources, pins={}, observe_replay=True)
        self.assertEqual((failed["status"], failed["operation"]), ("failed", "train"))
        self.assertNotIn("replay_batches", failed)

    def test_inspection_and_execution_have_disposable_namespaces(self):
        with NamedTemporaryFile() as marker, patch.dict(os.environ, {"E1_CREDENTIAL": "canary"}):
            source = f"""
import os
from pathlib import Path
assert "E1_CREDENTIAL" not in os.environ
assert not Path({marker.name!r}).exists()
assert not Path('/opt/prod').exists()
assert not Path('/run/secrets').exists()
assert not os.access('/app/snakelab', os.W_OK)
assert os.readlink('/proc/self/ns/net') != {os.readlink('/proc/self/ns/net')!r}
assert os.readlink('/proc/self/ns/pid') != {os.readlink('/proc/self/ns/pid')!r}
assert not Path('/tmp/checker').exists()
Path('/tmp/checker').touch()

def validate_config(config): return ["probe reached validation"]
def build_replay(config): raise AssertionError("training must stay closed")
"""
            self.assertTrue(LocalWorker().call("inspect", role="replay", source=source, pins={})["checked"])
            response = self.run_modules(replay=source)
            self.assertEqual(response["status"], "rejected")
            self.assertEqual(response["errors"][0]["error"], "probe reached validation")

    def test_read_only_config_and_role_diagnostics(self):
        result = self.run_modules(replay="""
def validate_config(config):
    config['game']['rewards']['wall'] = 999
    return []
def build_replay(config): pass
""")
        self.assertEqual((result["status"], result["role"], result["operation"]),
                         ("failed", "replay", "validate_config"))
        self.assertIsNone(result["epoch"])
        self.assertIn("TypeError", result["error"])
        self.assertNotIn("epochs", result)

    def test_incorrect_return_shape_identifies_origin(self):
        result = self.run_modules(replay="""
def validate_config(config): return []
class Invalid:
    def append(self, row): pass
    def sample(self): return {}
def build_replay(config): return Invalid()
""")
        self.assertEqual((result["status"], result["role"], result["operation"], result["epoch"]),
                         ("failed", "replay", "sample", 1))
        self.assertIn("states", result["error"])
        self.assertNotIn("epochs", result)

    def test_nested_arrays_are_read_only(self):
        options = {"windows": [{"length": 2}]}
        sources = {role: (HERE / "builtin" / f"{role}.py").read_text() for role in Role}
        sources[Role.MODEL] = """
def validate_config(config):
    config['model_options']['windows'][0]['length'] = 4
    return []
def build_model(config): pass
"""
        result = LocalWorker().call("run", config=settings() | {"model_options": options},
                                    sources=sources, pins={})
        self.assertEqual((result["status"], result["operation"]), ("failed", "validate_config"))
        self.assertIn("TypeError", result["error"])

    def test_model_shape_error_survives_nested_trainer_calls(self):
        result = self.run_modules(model="""
import torch
def validate_config(config): return []
def build_model(config):
    return torch.nn.Sequential(torch.nn.Flatten(), torch.nn.Linear(96, 2))
""")
        self.assertEqual((result["status"], result["role"], result["operation"]),
                         ("failed", "model", "forward"))
        self.assertIn("float32", result["error"])
        self.assertNotIn("epochs", result)

    def test_offline_packages_are_disposable(self):
        with TemporaryDirectory() as directory:
            fixture_wheel(directory, 1)
            source = """
import e1_marker
assert e1_marker.VALUE == 1
def validate_config(config): return []
def build_model(config): pass
"""
            worker = LocalWorker(Path(directory))
            self.assertTrue(worker.call("inspect", role="model", source=source,
                                        pins={"e1-marker": "1"})["checked"])
            self.assertIn("ModuleNotFoundError",
                          worker.call("inspect", role="model", source=source, pins={})["error"])
