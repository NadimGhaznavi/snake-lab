"""T03 worker and negative contract examples. Linux namespace isolation required."""

from copy import deepcopy
import os
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from prototypes.e1.activity.Experiment import check_config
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
