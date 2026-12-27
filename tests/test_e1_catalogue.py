"""E1. Run with the disposable MariaDB harness, never an installed database."""

from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import version
import os
from pathlib import Path
import threading
import unittest
from unittest.mock import patch
import uuid

import pymysql

from prototypes.e1.activity.Catalogue import Catalogue
from prototypes.e1.entity import Role, normalize
from prototypes.e1.interface.CatalogueDb import CatalogueDb
from prototypes.e1.interface.LocalWorker import LocalWorker, WorkerUnavailable
from snakelab.database.DbMgr import DbMgr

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


@unittest.skipUnless(os.getenv("SNAKELAB_TEST_DB_SOCKET"), "requires disposable MariaDB")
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
        self.store = self.connect()
        self.worker = LocalWorker()
        self.catalogue = Catalogue(self.store, self.worker)

    def connect(self):
        manager = DbMgr(pymysql.connect(unix_socket=self.socket, user="root",
                                        database=self.database, autocommit=False,
                                        cursorclass=pymysql.cursors.DictCursor))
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
        self.assertEqual(len(self.store.db.select("e1_rejections", ("source", "error"))), 3)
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

    def test_worker_failure_cannot_reject_or_register_source(self):
        with patch("subprocess.run", side_effect=FileNotFoundError):
            with self.assertRaises(WorkerUnavailable):
                self.catalogue.register(Role.REPLAY, SOURCE)
        self.assertEqual(self.store.db.select("e1_rejections", ("source",)), [])
        self.assertEqual(self.store.db.select("e1_modules", ("source",)), [])
