"""E1. Run with the disposable MariaDB harness, never an installed database."""

from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from multiprocessing import get_context
from importlib.metadata import version
import json
import os
from tempfile import TemporaryDirectory
from pathlib import Path
import threading
import unittest
from unittest.mock import patch
import uuid

import pymysql

from prototypes.e1.activity.Catalogue import Catalogue
from prototypes.e1.activity.Experiment import Experiment
from prototypes.e1.demo import run_pair
from scripts.check_epoch_prefix import simulate
from tests.test_e1_runtime import fixture_wheel, settings
from prototypes.e1.entity import Role, normalize
from prototypes.e1.interface.CatalogueDb import CatalogueDb
from prototypes.e1.interface.LocalWorker import LocalWorker, WorkerUnavailable
from tests.e2_support import connect, seed_gate

ROOT = Path(__file__).resolve().parents[1]
SOURCE = """def validate_config(config): return []
def build_replay(config): return None
def build_model(config): return None
"""


class PinTests(unittest.TestCase):
    def test_normalized_exact_pins(self):
        self.assertEqual(normalize("A.b_c == 1.2 # hi\nz==4.0+cpu\na-b-c==1.2"),
                         {"a-b-c": "1.2", "z": "4.0+cpu"})
        for bad in ("x>=1", "a==1.*", "x==1\nX==2", "x", "-r foo", "x==1; os_name"):
            with self.subTest(pin=bad), self.assertRaises(ValueError):
                normalize(bad)


@unittest.skipUnless(os.getenv("SNAKELAB_TEST_DB_SOCKET") and os.getenv("SNAKELAB_E1_LOCAL"),
                     "requires disposable MariaDB and isolated workers")
class CatalogueTests(unittest.TestCase):
    def setUp(self):
        self.socket = os.environ["SNAKELAB_TEST_DB_SOCKET"]
        self.database = "e1_" + uuid.uuid4().hex
        admin = pymysql.connect(unix_socket=self.socket, user="root", autocommit=True)
        self.addCleanup(admin.close)
        with admin.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE {self.database}")
            self.addCleanup(admin.query, f"DROP DATABASE {self.database}")
            admin.select_db(self.database)
            for statement in (ROOT / "prototypes/e1/catalogue.sql").read_text().split(";"):
                if statement.strip():
                    cursor.execute(statement)
            seed_gate(admin, self.database)
        self.store = self.connect()
        self.worker = LocalWorker()
        self.catalogue = Catalogue(self.store, self.worker)

    def connect(self):
        manager = connect(self.database)
        self.addCleanup(manager.close)
        return CatalogueDb(manager)

    def test_registration_retrieval_and_bad_source(self):
        register = self.catalogue.register
        bad = register(Role.REPLAY, "def !!!")
        self.assertIsNone(bad.version)
        self.assertTrue(bad.error)
        self.assertTrue(register(Role.REPLAY, "def !!!").duplicate)
        self.assertIn("build_replay", register(Role.REPLAY, SOURCE.replace("(config): return None",
                                                                          "(): return None")).error)
        self.assertTrue(register(Role.REPLAY, SOURCE, "x>=1").error)
        self.assertEqual(len(self.store.db.manager.query("SELECT source FROM e1_rejections")), 3)
        first = register(Role.REPLAY, SOURCE, builtin=True)
        self.assertEqual((first.version, first.duplicate), (1, False))
        duplicate = register(Role.REPLAY, "# comment\n" + SOURCE)
        self.assertEqual((duplicate.version, duplicate.duplicate), (1, True))
        self.assertEqual(register(Role.MODEL, SOURCE).version, 1)
        pin = "numpy==" + version("numpy")
        self.assertEqual(register(Role.REPLAY, SOURCE, pin).version, 2)
        self.assertTrue(register(Role.REPLAY, SOURCE, " NumPy == " + version("numpy") + " # pinned").duplicate)
        reader = self.connect()
        original = reader.read(Role.REPLAY, 1)
        self.assertIsNotNone(original.registered_at)
        self.assertEqual((original.source, original.origin), (SOURCE, "builtin"))
        self.assertEqual(reader.read(Role.REPLAY, 2).requirements, pin)
        with self.assertRaises(LookupError):
            reader.read(Role.MODEL, 2)

    def test_concurrent_writers(self):
        barrier = threading.Barrier(2, timeout=10)

        def submit(store):
            class SynchronizedWorker(LocalWorker):
                def call(self, operation, **payload):
                    report = super().call(operation, **payload)
                    if operation == "inspect":
                        barrier.wait()
                    return report
            return Catalogue(store, SynchronizedWorker()).register(Role.REPLAY, SOURCE)

        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(submit, [self.store, self.connect()]))
        self.assertEqual(sorted((r.version, r.duplicate) for r in replies), [(1, False), (1, True)])
        self.assertEqual(self.catalogue.register(Role.REPLAY, SOURCE + "x=1").version, 2)

    def test_replacement_exercises_real_training(self):
        demo = run_pair(self.store, self.worker, self.connect())
        self.assertTrue(demo["source_recovered"])
        self.assertEqual(demo["replacement"], demo["baseline"] | {"replay_memory_version": 2})
        self.assertEqual(demo["A"]["packages"], demo["B"]["packages"])
        for label in ("A", "B"):
            run = demo[label]
            self.assertEqual(run["status"], "completed")
            self.assertEqual(len(run["epochs"]), 4)
            self.assertEqual(run["replay_calls"]["append"], run["summary"]["total_steps"])
            self.assertEqual(run["replay_calls"]["sample"], 4)
            self.assertGreater(run["replay_calls"]["batches"], 0)
        self.assertEqual([row["seed"] for row in demo["A"]["epochs"]],
                         [row["seed"] for row in demo["B"]["epochs"]])
        self.assertNotEqual(demo["A"]["epochs"], demo["B"]["epochs"])
        self.assertNotIn("replay_batches", demo["B"])
        observed = Experiment(self.store, self.worker).run(demo["replacement"], observe_replay=True)
        rows = observed.pop("replay_batches")
        self.assertEqual(observed, demo["B"])
        self.assertEqual(len(rows), observed["replay_calls"]["batches"])
        self.assertEqual([row["episode"] for row in rows],
                         [row["episode"] for row in observed["epochs"] if row["loss"] is not None])
        # A separate process uses the shipped setup without any versioned factories.
        original = json.loads((ROOT / "examples/transformer-epsilon.json").read_text())
        with ProcessPoolExecutor(max_workers=1, mp_context=get_context("spawn")) as pool:
            _, epochs = pool.submit(simulate, original | {"epochs": 4}, 1).result()
        self.assertEqual(demo["A"]["epochs"], epochs)
        demo["reference_epochs"] = epochs
        print("E1 report " + json.dumps(demo), flush=True)

    def test_combination_conflict_preserves_original_registrations(self):
        with TemporaryDirectory() as directory:
            worker = LocalWorker(Path(directory))
            catalogue = Catalogue(self.store, worker)
            for number, role in enumerate((Role.MODEL, Role.REPLAY), 1):
                fixture_wheel(directory, number)
                source = f"import e1_marker\nassert e1_marker.VALUE == {number}\n" + SOURCE
                self.assertEqual(catalogue.register(role, source, f"e1-marker=={number}").version, 1)
            trainer = SOURCE + "def build_trainer(config, model, replay): pass\n"
            self.assertEqual(catalogue.register(Role.TRAINING, trainer).version, 1)
            with self.assertRaisesRegex(ValueError, "model==1 and replay==2"):
                Experiment(self.store, worker).run(settings())
            for role in Role:
                self.assertEqual(self.store.read(role, 1).version, 1)

    def test_registration_while_busy_and_exact_validation_cache(self):
        started = threading.Event()
        resume = threading.Event()

        class PausedWorker(LocalWorker):
            def call(self, operation, **payload):
                if operation == "run":
                    started.set()
                    if not resume.wait(15):
                        raise TimeoutError
                return super().call(operation, **payload)

        for role in Role:
            source = SOURCE + "def build_trainer(config, model, replay): pass\n"
            if role != Role.REPLAY:
                source = source.replace("return []", f"return ['{role} setting']")
            self.assertEqual(self.catalogue.register(role, source).version, 1)
        driver = Experiment(self.store, PausedWorker())
        other = Catalogue(self.connect(), self.worker)
        with ThreadPoolExecutor(max_workers=1) as pool:
            first = pool.submit(driver.run, settings())
            try:
                self.assertTrue(started.wait(10))
                self.assertEqual(driver.run(settings() | {"seed": 43})["status"], "busy")
                self.assertEqual(other.register(Role.REPLAY, SOURCE + "x = 7").version, 2)
            finally:
                resume.set()
            rejected = first.result()
        self.assertEqual(rejected["status"], "rejected")
        self.assertEqual([e["role"] for e in rejected["errors"]], ["model", "training"])
        self.assertFalse(rejected["duplicate"])
        with patch.object(driver.worker, "call", side_effect=AssertionError):
            self.assertTrue(driver.run(dict(reversed(settings().items())))["duplicate"])
        self.assertFalse(driver.run(settings() | {"epochs": 5})["duplicate"])

    def test_worker_failure_cannot_reject_or_register_source(self):
        with patch("subprocess.run", side_effect=FileNotFoundError):
            with self.assertRaises(WorkerUnavailable):
                self.catalogue.register(Role.REPLAY, SOURCE)
        self.assertEqual(self.store.db.manager.query("SELECT source FROM e1_rejections"), [])
        self.assertEqual(self.store.db.manager.query("SELECT source FROM e1_modules"), [])
