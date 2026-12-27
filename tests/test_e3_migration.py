"""Run the DBA handoff in an empty temporary database, one identity per role."""

import json
from pathlib import Path
import secrets
from unittest.mock import patch
from uuid import uuid4

import pymysql

from prototypes.e1.interface.CatalogueDb import CatalogueDb
from prototypes.e2.activity.Admission import Admission
from prototypes.e3.interface.AttemptDb import AttemptDb
from prototypes.e3 import runner
from prototypes.e3.interface.Runner import Runner
from prototypes.e2.entity import Approval
from prototypes.e2.interface.PodDb import BindingError
from tests.e2_support import LOCAL, connect, E2Fixture, member_sockets, report

PACKAGE = Path(__file__).resolve().parents[1] / "deploy/e3"


class MigrationTests(E2Fixture):
    approval = LOCAL

    def connection(self, member=0):
        return AttemptDb(self.consumer("controller", member))

    def migrate(self, admin):
        self.admin = admin
        self.accounts = {}
        self.secrets = {}
        self.names = {}
        with admin.cursor() as cursor:
            for role, grants in json.loads((PACKAGE / "grants.json").read_text()).items():
                name = role + "_" + uuid4().hex
                password = secrets.token_hex(32)
                cursor.execute("CREATE USER %s@localhost IDENTIFIED BY %s", (name, password))
                self.addCleanup(admin.query, f"DROP USER '{name}'@localhost")
                for table, rights in grants.items():
                    cursor.execute(f"GRANT {rights} ON {self.database}.{table} TO '{name}'@localhost")
                connection = pymysql.connect(unix_socket=member_sockets()[0], user=name,
                                             password=password, database=self.database, autocommit=False,
                                             cursorclass=pymysql.cursors.DictCursor)
                if role == "migration":
                    with connection:
                        super().migrate(connection)
                        connection.commit()
                else:
                    self.addCleanup(connection.close)
                    self.accounts[role] = connection
                    self.names[role] = name
                    self.secrets[role] = password
            cursor.execute("SELECT role, next_version FROM e1_sequences")
            self.assertEqual(dict(cursor.fetchall()), dict(model=1, replay=1, training=1))
            cursor.execute("SELECT slot_id, simulation_id, owner, halted FROM e2_slot")
            self.assertEqual(cursor.fetchall(), ((1, None, None, 0),))
            cursor.execute("SELECT TABLE_COLLATION FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s",
                           (self.database,))
            self.assertEqual(cursor.fetchall(), (("utf8mb4_unicode_ci",),) * 10)

    def test_runtime_denials(self):
        for role, conn in self.accounts.items():
            with conn.cursor() as cursor:
                for sql in ("DELETE FROM e2_results WHERE FALSE", "SELECT * FROM e2_interventions",
                            "ALTER TABLE e2_slot ADD extra INT", "CREATE TABLE other (id INT)",
                            "UPDATE e1_modules SET version=1 WHERE FALSE"):
                    with self.subTest(role=role, sql=sql), self.assertRaises(pymysql.Error) as error:
                        cursor.execute(sql)
                    self.assertIn(error.exception.args[0], (1044, 1142))
                with self.assertRaises(pymysql.Error):
                    cursor.execute("UPDATE e3_approval SET phase='closed'")
                with self.assertRaises(pymysql.Error):
                    cursor.execute("UPDATE e2_runs SET approval_revision=REPEAT('e',32) WHERE FALSE")
                cursor.execute("SHOW GRANTS")
                self.assertNotIn("WITH GRANT OPTION", str(cursor.fetchall()))
            conn.rollback()

        for role, sql in (
            ("controller", "INSERT INTO e2_results SELECT * FROM e2_results WHERE FALSE"),
            ("sidecar", "INSERT INTO e1_modules SELECT * FROM e1_modules WHERE FALSE"),
            ("sidecar", "INSERT INTO e2_pods SELECT * FROM e2_pods WHERE FALSE"),
            ("registration", "SELECT * FROM e2_results"),
        ):
            with self.subTest(role=role, sql=sql), self.accounts[role].cursor() as cursor:
                with self.assertRaises(pymysql.Error) as error:
                    cursor.execute(sql)
                self.assertEqual(error.exception.args[0], 1142)

    def gate(self):
        return dict(approval=self.approval, registrar=self.names["registration"],
                    controller=self.names["controller"], sidecar=self.names["sidecar"])

    def consumer(self, role, member=0):
        db = connect(self.database, member, user=self.names[role], password=self.secrets[role],
                     role="registrar" if role == "registration" else role, approval=self.approval)
        self.addCleanup(db.close)
        return db

    def transport(self):
        def exchange(role, raw):
            def connect_role(name, approval):
                self.assertEqual(approval, self.approval)
                return self.consumer("registration" if name == "registrar" else name)
            with patch.object(runner, "verify_release"), patch.object(runner, "connect", connect_role):
                return runner.respond(role, raw)

        self.enterContext(patch("prototypes.e3.interface.Runner.exchange", exchange))
        return Runner(dict(tag="v4.0.4", commit="c"*40, digest="sha256:"+"a"*64), self.approval)

    def test_controller_can_record_limit_under_restricted_grants(self):
        run = self.transport()
        run("register")
        receipt = run("submit", config=self.config, allow_new=True)
        simulation = receipt["simulation_id"]
        number = run("claim", simulation=simulation, number=0)
        key = dict(simulation=simulation, number=number, uid=str(uuid4()))
        run("bind", **key)
        self.assertEqual(run("reconcile", **key, state="limit_exceeded"), "failed")
        run("retired", **key)
        self.assertTrue(run("submit", config=self.config, allow_new=True)["duplicate"])

    def registered_clients(self):
        run = self.transport()
        self.assertEqual(run("register"), run("register"))
        ctrl = AttemptDb(self.consumer("controller"))
        side = AttemptDb(self.consumer("sidecar"))
        client = Admission(CatalogueDb(ctrl.db), ctrl)
        return client, ctrl, side

    def complete(self, clients, config):
        client, ctrl, side = clients
        receipt = client.submit(config)
        self.assertFalse(receipt["duplicate"])
        run_id = receipt["simulation_id"]
        attempt = ctrl.claim(uuid4().hex, simulation_id=run_id)
        uid = str(uuid4())
        ctrl.bind_pod(attempt, "snakelab4-dev", uid)
        self.assertEqual(side.pod_attempt(run_id, 1, "snakelab4-dev", uid), attempt)
        self.assertEqual(ctrl.last_attempt(run_id)[1], attempt)
        expected = report(config["epochs"])
        side.finish(attempt, expected)
        self.assertEqual(ctrl.read(run_id)["result"], expected)
        ctrl.retired(attempt, uid)
        return run_id

    def test_stale_first_write_and_reconnect(self):
        registrar = self.consumer("registration")
        controller = self.consumer("controller")
        sidecar = self.consumer("sidecar")
        self.admin.query("UPDATE e3_approval SET approval_revision=REPEAT('e',32)")
        sidecar.close()
        for session in (registrar, controller, sidecar):
            with self.subTest(role=session.role), self.assertRaises(BindingError):
                with session.transaction():
                    self.fail("Stale session entered an application write")
        with self.assertRaises(BindingError):
            CatalogueDb(registrar).record("model", b"x"*32, "test", "", "client", None)
        with self.assertRaises(BindingError):
            self.store.reserve(self.config)
        with self.admin.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM e1_modules")
            self.assertEqual(cursor.fetchone(), (0,))
            cursor.execute("SELECT write_seq FROM e3_approval")
            self.assertEqual(cursor.fetchone(), (0,))
            cursor.execute("SELECT COUNT(*) FROM e2_runs")
            self.assertEqual(cursor.fetchone(), (0,))

    def test_handoff(self):
        # T07 storage only. Isolated fixture schemas do not test managed routing.
        short = json.loads((PACKAGE / "baseline-1000.json").read_text())
        long = json.loads((PACKAGE / "baseline-1500.json").read_text())
        self.assertEqual(short | {"epochs": 1500}, long)
        original = self.registered_clients()
        client, reader, _ = original
        first = self.complete(original, short)
        second = self.complete(original, long)
        repeat = client.submit(short)
        self.assertTrue(repeat["duplicate"])
        self.assertEqual(repeat["simulation_id"], second)

        # Retain the original schema while the fresh control alone admits work.
        prior_admin, prior_names, prior_secrets = self.admin, self.names, self.secrets
        prior_admin.query("UPDATE e3_approval SET phase='closed'")
        with self.assertRaises(BindingError):
            client.submit(short)
        prior_schema, prior_accounts = self.database, self.accounts
        self.approval = Approval("control", "b" * 32)
        self.open_database()
        control = self.registered_clients()
        for accounts, other in ((prior_accounts, self.database), (self.accounts, prior_schema)):
            for role, conn in accounts.items():
                with self.subTest(other=other, role=role), conn.cursor() as cursor:
                    with self.assertRaises(pymysql.Error) as error:
                        cursor.execute(f"USE `{other}`")
                    self.assertEqual(error.exception.args[0], 1044)
                    target = ("e1_sequences SET next_version=1" if role == "registration"
                              else "e2_slot SET halted=0")
                    with self.assertRaises(pymysql.Error) as denied:
                        cursor.execute(f"UPDATE `{other}`.{target} WHERE FALSE")
                    self.assertEqual(denied.exception.args[0], 1142)
        third = self.complete(control, short)
        self.assertEqual(len({first, second, third}), 3)
        self.assertEqual(control[0].submit(short)["simulation_id"], third)
        self.admin.query("UPDATE e3_approval SET phase='closed'")
        prior_admin.query("UPDATE e3_approval SET phase='open', approval_revision=REPEAT('c',32)")
        with self.assertRaises(BindingError):
            reader.read(first)
        self.database, self.names, self.secrets = prior_schema, prior_names, prior_secrets
        self.approval = Approval("primary", "c"*32)
        restored = self.connection()
        self.assertEqual(restored.read(first)["result"], report(1000))
        self.assertEqual(restored.read(second)["result"], report(1500))
        repeat = Admission(CatalogueDb(restored.db), restored).submit(short)
        self.assertTrue(repeat["duplicate"])
        self.assertEqual(repeat["simulation_id"], second)
        with self.assertRaises(BindingError):
            restored.last_attempt(second)
