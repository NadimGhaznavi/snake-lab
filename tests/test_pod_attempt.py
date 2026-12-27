"""LCA rehearsal with real processes, isolated DB accounts and test pod metadata."""

from io import BytesIO
import json
import os
from pathlib import Path
import secrets
import shutil
import ssl
import select
import subprocess
import sys
import tempfile
import time
import unittest
from uuid import uuid4

import pymysql
from pymysql.constants import CR

from prototypes.e1.activity.Catalogue import Catalogue
from prototypes.e1.demo import HERE
from prototypes.e1.entity import Role
from prototypes.e1.interface.LocalWorker import LocalWorker
from prototypes.e2.activity.PodSidecar import PodSidecar
from prototypes.e2.entity import RetiredAttempt
from prototypes.e2.interface.PodDb import BindingError, connect_galera
from tests.e2_support import LOCAL, E2Fixture, member_sockets, report
from tests.pod_sidecar import runtime_db


class StreamTests(unittest.TestCase):
    def setUp(self):
        self.reader = PodSidecar(None, None)
        self.outcome = report(2)
        self.rows = self.outcome.pop("epochs")
        self.outcome["metrics"] = {}

    def receive(self, *items):
        raw = b"".join(json.dumps(item).encode() + b"\n" for item in items)
        return self.reader.receive(None, BytesIO(raw), 2, 0)

    def test_disconnect_and_partial_report(self):
        with self.assertRaises(ConnectionError):
            self.receive(self.rows[0])
        with self.assertRaises(ValueError):
            self.receive(self.rows[0], {"report": self.outcome})
        with self.assertRaises(ValueError):
            self.receive(self.rows[1])
        with self.assertRaises(ValueError):
            self.receive(*self.rows, {"report": self.outcome}, self.rows[0])

    def test_untrusted_report_cannot_supply_its_own_dataset(self):
        with self.assertRaises(ValueError):
            self.receive({"report": report(2)})
        failure = {"status": "failed", "epoch": 2, "error": "bad training"}
        self.assertEqual(self.receive(self.rows[0], {"report": failure}), failure)


class PodTests(E2Fixture):
    def gate(self):
        return dict(sidecar="side_" + self.database)

    def migrate(self, admin):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name) / self.database
        self.directory.mkdir()
        self.feed = self.directory / "feed"
        self.feed.mkdir()
        migration = "ddl_" + self.database
        runtime = "side_" + self.database
        secret = secrets.token_hex(32)
        ddl_secret = secrets.token_hex(32)
        tls = os.environ.get("SNAKELAB_POD_TLS_FIXTURE")
        runtime_host = "127.0.0.1" if tls else "localhost"
        with admin.cursor() as cursor:
            for name, password in ((migration, ddl_secret), (runtime, secret)):
                host = runtime_host if name == runtime else "localhost"
                require = " REQUIRE SSL" if tls and name == runtime else ""
                cursor.execute("CREATE USER %s@%s IDENTIFIED BY %s" + require, (name, host, password))
                self.addCleanup(admin.query, f"DROP USER '{name}'@'{host}'")
            cursor.execute(f"GRANT CREATE, INSERT, REFERENCES ON {self.database}.* TO '{migration}'@localhost")
            with pymysql.connect(unix_socket=member_sockets()[0], database=self.database, user=migration,
                                 password=ddl_secret, autocommit=True) as ddl:
                super().migrate(ddl)
            cursor.execute("SHOW TABLES")
            self.assertEqual({row[0] for row in cursor.fetchall()}, {
                "e3_approval", "e1_sequences", "e1_modules", "e1_rejections", "e2_runs", "e2_slot",
                "e2_attempts", "e2_pods", "e2_interventions", "e2_results"})
            package = Path(__file__).resolve().parents[1] / "deploy/e3/grants.json"
            for table, rights in json.loads(package.read_text())["sidecar"].items():
                cursor.execute(f"GRANT {rights} ON {self.database}.{table} TO '{runtime}'@'{runtime_host}'")
        self.delivery = self.directory / "delivery"
        self.delivery.mkdir(mode=0o700)
        if tls:
            ca = self.delivery / "ca.pem"
            shutil.copyfile(Path(tls) / "loopback.pem", ca)
            ca.chmod(0o400)
        credential = self.delivery / "value"
        credential.write_text(secret)
        credential.chmod(0o400)

    @unittest.skipUnless(os.environ.get("SNAKELAB_POD_TLS_FIXTURE"), "Requires Galera --pod-tls")
    def test_tls_delivery(self):
        db = runtime_db(self.database, self.directory)
        self.addCleanup(db.close)
        for reconnect in (False, True):
            if reconnect:
                db.close()
            with db.transaction(read_only=True), db.manager._connection.cursor() as cursor:
                cursor.execute("SELECT @@wsrep_sync_wait AS causal, @@collation_connection AS coll")
                self.assertEqual(cursor.fetchone(), dict(causal=1, coll="utf8mb4_unicode_ci"))
                cursor.execute("SHOW SESSION STATUS LIKE 'Ssl_version'")
                self.assertEqual(cursor.fetchone()["Value"], "TLSv1.3")
        self.store.db.manager.execute("UPDATE e3_approval SET approval_revision=REPEAT('b',32)")
        db.close()
        with self.assertRaises(BindingError), db.transaction():
            self.fail("A replaced TLS session wrote under an obsolete revision")
        params = dict(approval=LOCAL, role="sidecar", delivery=self.delivery, user="side_" + self.database, database=self.database)
        for host, port, problem in [("localhost", 33306, ssl.SSLCertVerificationError),
                                    ("127.0.0.1", 33307, ssl.SSLError),
                                    ("127.0.0.1", 33308, None)]:
            with self.subTest(host=host, port=port):
                with self.assertRaises(pymysql.OperationalError) as error:
                    connect_galera(host=host, port=port, **params)
                if problem:
                    self.assertIsInstance(error.exception.original_exception, problem)
                else:
                    self.assertEqual(error.exception.args[0], CR.CR_SSL_CONNECTION_ERROR)
        ca = self.delivery / "ca.pem"
        ca.unlink()
        with self.assertRaises(FileNotFoundError):
            connect_galera(host="127.0.0.1", port=33306, **params)
        shutil.copyfile(Path(os.environ["SNAKELAB_POD_TLS_FIXTURE"]) / "untrusted.pem", ca)
        ca.chmod(0o400)
        with self.assertRaises(pymysql.OperationalError) as error:
            connect_galera(host="127.0.0.1", port=33306, **params)
        self.assertIsInstance(error.exception.original_exception, ssl.SSLCertVerificationError)
        (self.delivery / "value").chmod(0o600)
        with self.assertRaises(ValueError):
            connect_galera(host="127.0.0.1", port=33306, **params)

    def test_runtime_denials_and_stale_pod(self):
        db = runtime_db(self.database, self.directory)
        self.addCleanup(db.close)
        with db.manager._connection.cursor() as cursor:
            for query in ("CREATE TABLE forbidden (id INT)", "ALTER TABLE e2_runs ADD extra INT",
                          "DELETE FROM e2_results", "UPDATE e1_modules SET version = 9",
                          "SELECT * FROM e2_interventions"):
                with self.subTest(query=query), self.assertRaises(pymysql.Error) as raised:
                    cursor.execute(query)
                self.assertEqual(raised.exception.args[0], 1142)
            # The restricted sidecar cannot pass its own privileges on.
            cursor.execute("SHOW GRANTS")
            self.assertNotIn("WITH GRANT OPTION", str(cursor.fetchall()))
        db.manager._connection.rollback()
        self.seed_catalogue()
        run_id = self.client.submit(self.config)["simulation_id"]
        attempt = self.store.claim(uuid4().hex)
        sidecar = PodSidecar(self.store, self.catalogue, self.feed)
        uid = str(uuid4())
        with self.assertRaises(TimeoutError):
            sidecar.run_once(run_id, 1, "demo", uid, bind_timeout=0)
        self.store.bind_pod(attempt, "demo", uid)
        for args in ((run_id, 1, "demo", "old"), (run_id, 2, "demo", uid),
                     ("0" * 32, 1, "demo", uid), (run_id, 1, "other", uid)):
            with self.assertRaises(RetiredAttempt):
                sidecar.run_once(*args)
        self.assertEqual(list(self.feed.iterdir()), [])
        self.assertEqual(self.store.read(run_id)["status"], "running")

    @staticmethod
    def stop(process):
        if process.poll() is None:
            process.kill()
        process.wait()
        for pipe in (process.stdin, process.stdout):
            if pipe:
                pipe.close()

    def test_separate_learner_and_sidecar(self):
        catalogue = Catalogue(self.catalogue, LocalWorker())
        for role in Role:
            source = (HERE / "builtin" / f"{role}.py").read_text()
            self.assertEqual(catalogue.register(role, source, builtin=True).version, 1)
        replacement = (HERE / "examples/recent_replay.py").read_text() + """
import os
from pathlib import Path
if Path('/feed').exists():
    assert set(os.listdir('/feed')) == {'attempt.sock'}
    assert not Path('/value').exists()
    assert not Path('/var/run/secrets/kubernetes.io/serviceaccount/token').exists()
    assert not any(k.startswith('SNAKELAB_') for k in os.environ)
"""
        registered = catalogue.register(Role.REPLAY, replacement)
        self.assertEqual(registered.version, 2, registered)
        self.config["replay_memory_version"] = registered.version
        self.run_bound_trial()
        if os.environ.get("SNAKELAB_POD_LONG"):
            self.config.update(epochs=1500, replay_memory_version=1)
            record = self.run_bound_trial()
            if target := os.environ.get("SNAKELAB_POD_EVIDENCE"):
                with Path(target).open("x") as evidence:
                    json.dump(record, evidence, allow_nan=False, default=str)

    def run_bound_trial(self):
        started = time.monotonic()
        feed = Path(tempfile.mkdtemp(dir=self.directory))
        run_id = self.client.submit(self.config)["simulation_id"]
        attempt = self.store.claim(uuid4().hex)
        uid = str(uuid4())
        learner = subprocess.Popen(LocalWorker().command(feed) + ["--pod"], env={},
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        self.addCleanup(self.stop, learner)
        sidecar = subprocess.Popen([sys.executable, "-B", "-m", "tests.pod_sidecar",
                                    str(self.directory), run_id, uid, str(feed)],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.stop, sidecar)
        self.store.bind_pod(attempt, "demo", uid)
        self.assertEqual(learner.wait(timeout=950 if self.config["epochs"] == 1500 else 80), 0)
        self.assertTrue(select.select([sidecar.stdout], [], [], 10)[0])
        self.assertEqual(sidecar.stdout.readline().strip(), "buffered")
        fresh = self.connection(member=-1)
        self.assertEqual(fresh.active_pod()["pod_uid"], uid)
        self.assertNotIn("result", fresh.read(run_id))
        output, _ = sidecar.communicate("commit\n", timeout=30)
        self.assertEqual(sidecar.returncode, 0)
        self.assertEqual(json.loads(output)["status"], "completed")
        record = fresh.read(run_id)
        self.assertEqual(record["status"], "completed")
        self.assertEqual(len(record["result"]["epochs"]), self.config["epochs"])
        self.assertGreater(record["result"]["replay_calls"]["batches"], 0)
        duplicate = self.client.submit(self.config)
        self.assertTrue(duplicate["duplicate"])
        self.assertEqual(duplicate["simulation_id"], run_id)
        self.assertIsNone(fresh.active_pod())
        self.assertEqual(record, self.connection().read(run_id))
        print("Pod trial", json.dumps(dict(epochs=self.config["epochs"],
                                           steps=record["result"]["summary"]["total_steps"],
                                           elapsed_s=round(time.monotonic() - started, 3))), flush=True)
        return record
