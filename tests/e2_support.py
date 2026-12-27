"""Fixtures exclusively for the disposable server in run-database-tests.py."""

import json
import os
import unittest
from uuid import uuid4

import pymysql

from prototypes.e1.demo import HERE, baseline
from prototypes.e1.entity import Role, VERSIONS
from prototypes.e1.interface.CatalogueDb import CatalogueDb
from prototypes.e2.activity.Admission import Admission
from prototypes.e2.entity import Approval
from prototypes.e2.interface.ExecutionDb import ExecutionDb
from prototypes.interface.DbMgr import DbMgr
from prototypes.e2.interface.PodDb import HistoryDb


LOCAL = Approval("primary", "a" * 32)


def member_sockets():
    primary = os.environ["SNAKELAB_TEST_DB_SOCKET"]
    if "SNAKELAB_TEST_GALERA" not in os.environ:
        return [primary]
    paths = json.loads(os.environ["SNAKELAB_TEST_GALERA"])
    if len(set(paths)) != 3 or paths[0] != primary:
        raise ValueError("Expected the three disposable Galera sockets in writer-first order")
    return paths


class SocketHistory(HistoryDb):
    """Local sockets have no TLS or required cluster provider. Exercise the real gate."""

    @staticmethod
    def _cluster(db):
        cluster = db.query("SHOW STATUS LIKE 'wsrep_cluster_state_uuid'")
        return cluster[0]["Value"] if cluster else ""


def seed_gate(admin, database, approval=LOCAL, registrar="registrar", controller="root", sidecar="sidecar"):
    with admin.cursor() as cursor:
        cursor.execute("SHOW STATUS LIKE 'wsrep_cluster_state_uuid'")
        cluster = cursor.fetchone()
        cursor.execute("INSERT INTO e3_approval (singleton,history,approval_revision,catalogue,"
                       "cluster_uuid,registrar,controller,sidecar,phase) VALUES (1,%s,%s,%s,%s,%s,%s,%s,'open')",
                       (approval.history, approval.approval_revision, database, cluster[1] if cluster else "",
                        registrar, controller, sidecar))


def socket_manager(database, member, user="root", password=""):
    return DbMgr(unix_socket=member_sockets()[member], host="localhost", port=0,
                 user=user, password=password, database=database)


def connect(database, member=0, *, user="root", password="", role="controller", approval=LOCAL):
    def open_db():
        return socket_manager(database, member, user, password)
    return SocketHistory(open_db, approval, role, database, user)


class E2Fixture(unittest.TestCase):
    def setUp(self):
        if not os.getenv("SNAKELAB_E2_LOCAL") or not os.getenv("SNAKELAB_TEST_DB_SOCKET"):
            self.skipTest("Requires the E2 disposable database harness")
        self.open_database()

    def open_database(self):
        self.database = "e2_" + uuid4().hex
        admin = pymysql.connect(unix_socket=os.environ["SNAKELAB_TEST_DB_SOCKET"],
                                user="root", autocommit=True)
        self.addCleanup(admin.close)
        with admin.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE {self.database} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            self.addCleanup(admin.query, f"DROP DATABASE {self.database}")
            admin.select_db(self.database)
            self.migrate(admin)
            seed_gate(admin, self.database, **self.gate())
        self.store = self.connection()
        self.catalogue = CatalogueDb(self.store.db)
        self.client = Admission(self.catalogue, self.store)
        self.config = baseline() | dict.fromkeys(VERSIONS.values(), 1)

    def gate(self):
        return {}

    def migrate(self, admin):
        with admin.cursor() as cursor:
            for file in (HERE / "catalogue.sql", HERE.parent / "e2/execution.sql"):
                for statement in file.read_text().split(";"):
                    if statement.strip():
                        cursor.execute(statement)

    def connection(self, member=0):
        db = connect(self.database, member)
        self.addCleanup(db.close)
        return ExecutionDb(db)

    def seed_catalogue(self):
        for role in Role:
            source = (HERE / "builtin" / f"{role}.py").read_text()
            self.catalogue.record(role, bytes(32), source, "", "builtin", None)


def report(count):
    rows = [dict(episode=i, seed=i + 42, score=0, steps=1, reward=0.0, epsilon=0.5,
                 epsilon_injections=0, epsilon_nice_injections=0, loss=None, outcome="wall")
            for i in range(1, count + 1)]
    return dict(status="completed", epochs=rows, summary=dict(
        epochs=count, completed_epochs=count, total_steps=count,
        high_score=0, total_reward=0.0, last_loss=None))
