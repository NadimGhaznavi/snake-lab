"""Run the DBA handoff in an empty temporary database, one identity per role."""

import json
from pathlib import Path
import secrets
from uuid import uuid4

import pymysql

from prototypes.e1.interface.CatalogueDb import CatalogueDb
from prototypes.e2.activity.Admission import Admission
from prototypes.e3.interface.AttemptDb import AttemptDb
from prototypes.e3.owner import register
from snakelab.database.DbMgr import DbMgr
from tests.e2_support import E2Fixture, member_sockets, report

PACKAGE = Path(__file__).resolve().parents[1] / "deploy/e3"


class MigrationTests(E2Fixture):
    def migrate(self, admin):
        self.accounts = {}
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
            cursor.execute("SELECT role, next_version FROM e1_sequences")
            self.assertEqual(dict(cursor.fetchall()), dict(model=1, replay=1, training=1))
            cursor.execute("SELECT slot_id, simulation_id, owner, halted FROM e2_slot")
            self.assertEqual(cursor.fetchall(), ((1, None, None, 0),))
            cursor.execute("SELECT TABLE_COLLATION FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s",
                           (self.database,))
            self.assertEqual(cursor.fetchall(), (("utf8mb4_unicode_ci",),) * 9)

    def test_handoff(self):
        for role, conn in self.accounts.items():
            with conn.cursor() as cursor:
                for sql in ("DELETE FROM e2_results WHERE FALSE", "SELECT * FROM e2_interventions",
                            "ALTER TABLE e2_slot ADD extra INT", "CREATE TABLE other (id INT)",
                            "UPDATE e1_modules SET version=1 WHERE FALSE"):
                    with self.subTest(role=role, sql=sql), self.assertRaises(pymysql.Error) as error:
                        cursor.execute(sql)
                    self.assertIn(error.exception.args[0], (1044, 1142))
                cursor.execute("SHOW GRANTS")
                self.assertNotIn("WITH GRANT OPTION", str(cursor.fetchall()))
            conn.rollback()

        catalogue = CatalogueDb(DbMgr(self.accounts["registration"]))
        self.assertEqual(register(catalogue), register(catalogue))
        ctrl = AttemptDb(DbMgr(self.accounts["controller"]))
        side = AttemptDb(DbMgr(self.accounts["sidecar"]))
        client = Admission(CatalogueDb(ctrl.db), ctrl)
        config = json.loads((PACKAGE / "baseline-1500.json").read_text())
        run_id = client.submit(config)["simulation_id"]
        attempt = ctrl.claim(uuid4().hex, simulation_id=run_id)
        uid = str(uuid4())
        ctrl.bind_pod(attempt, "snakelab4-dev", uid)
        self.assertEqual(side.pod_attempt(run_id, 1, "snakelab4-dev", uid), attempt)
        self.assertEqual(ctrl.last_attempt(run_id)[1], attempt)
        side.finish(attempt, report(1500))
        self.assertEqual(ctrl.read(run_id)["result"], report(1500))
        short = json.loads((PACKAGE / "baseline-1000.json").read_text())
        self.assertEqual(client.submit(short)["simulation_id"], run_id)
