"""UC-002 through the actual disposable MariaDB and MCP stdio entry point."""

import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import Mock
import tempfile
import unittest
from uuid import uuid4

import pymysql

from prototypes.e1.activity.Experiment import Experiment
from prototypes.e1.demo import baseline
from prototypes.e1.entity import Module, Role, VERSIONS
from prototypes.interface.DbMgr import DbMgr
from prototypes.reporting.ingest import drain
from prototypes.reporting.queue import completed, enqueue
from prototypes.reporting.interface.Mcp import Mcp, VERSION
from prototypes.reporting.interface.ReaderDb import ReaderDb, read_statement
from prototypes.reporting.interface.ReportDb import ReportDb

ROOT = Path(__file__).resolve().parents[1]
SOCKET = os.environ.get("SNAKELAB_TEST_DB_SOCKET")
HELLO = dict(protocolVersion=VERSION, capabilities={}, clientInfo=dict(name="test", version="1"))


def request(method, params, number=1):
    message = dict(jsonrpc="2.0", method=method, params=params)
    if number is not None:
        message["id"] = number
    return json.dumps(message)


def fixture():
    episode = dict(episode=1, seed=17, score=0, steps=1, reward=-10, outcome="wall",
                   epsilon=0.85, epsilon_injections=1, epsilon_nice_injections=0, loss=None)
    summary = dict(epochs=1, completed_epochs=1, high_score=0, total_steps=1, total_reward=-10,
                   last_loss=None, epsilon_injections=1, epsilon_nice_injections=0)
    move = dict(step=1, head=[0, 0], body=[[0, 1]], heading=[0, -1], food=[1, 1],
                observation=[0.0] * 24, model_output=None, model_action=None, executed_action=1,
                action_source="epsilon", remaining_moves=200, score=0, reward=-10,
                terminal=True, outcome="wall")
    batch = dict(episode=1, sample=2, size=8, terminal=1, positive_reward=0)
    return dict(request=dict(seed=11, epochs=1),
                result=dict(status="completed", epochs=[episode], summary=summary,
                            traces={"1": [move]}, replay_batches=[batch]))


class ProtocolTests(unittest.TestCase):
    def test_malformed_and_uninitialized(self):
        server = Mcp(None)
        for line, code in [("{", -32700), ("[]", -32600), (request("tools/list", {}), -32002)]:
            self.assertEqual(server.respond(line)["error"]["code"], code)
        self.assertEqual(server.respond(request("initialize", HELLO))["result"]["protocolVersion"], VERSION)
        self.assertIsNone(server.respond(request("notifications/initialized", {}, None)))
        for args in [dict(sql=1), dict(sql="SELECT 1", limit=True), dict(sql="SELECT 1", offset=-1)]:
            result = server.respond(request("tools/call", dict(name="query", arguments=args)))
            self.assertEqual(result["error"]["code"], -32602)

    def test_trusted_runner_enqueues_only_new_completed_results(self):
        with tempfile.TemporaryDirectory() as root:
            pending = Path(root)
            settings = baseline() | dict.fromkeys(VERSIONS.values(), 1)
            store, worker = Mock(), Mock()
            store.read.side_effect = lambda role, n: Module(role, n, "source", "", "builtin")
            experiment = Experiment(store, worker, report_directory=pending)
            for status in ("failed", "rejected"):
                worker.call.return_value = dict(status=status, ok=True)
                self.assertEqual(experiment.run(settings)["status"], status)
            self.assertEqual(list(pending.iterdir()), [])
            settings["seed"] += 1
            worker.call.return_value = dict(status="completed", ok=True)
            result = experiment.run(settings)
            [path] = list(pending.iterdir())
            item = json.loads(path.read_bytes())
            self.assertEqual(item["simulation_id"], result["simulation_id"])
            self.assertEqual(item["record"]["request"], settings)
            self.assertEqual(set(item["record"]["sources"]), set(Role))
            worker.call.return_value = result
            experiment.run(settings)
            self.assertEqual(list(pending.iterdir()), [path])
            self.assertEqual(completed(pending, {"operation": "parse"}, {"ok": True}), {"ok": True})
            self.assertEqual(list(pending.iterdir()), [path])

    def test_statement_scope(self):
        for sql in ["UPDATE episodes SET score=1", "SELECT 1; SELECT 2", "SELECT 1 INTO @a",
                    "SELECT sleep(1)", "SELECT 1 /* comment */", "SELECT 1) x UNION SELECT (2",
                    "SELECT * FROM information_schema.tables"]:
            with self.subTest(sql=sql), self.assertRaises(ValueError):
                read_statement(sql)


@unittest.skipUnless(SOCKET, "Run scripts/run-database-tests.py")
class ReportTests(unittest.TestCase):
    def setUp(self):
        self.schema = "report" + uuid4().hex[:10]
        self.account = "reader" + uuid4().hex[:10]
        settings = dict(host="localhost", port=3306, password="", unix_socket=SOCKET)
        admin = DbMgr(**settings, database="mysql", user="root")
        self.addCleanup(admin.close)
        admin.execute(f"CREATE DATABASE {self.schema} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        self.addCleanup(admin.execute, f"DROP DATABASE {self.schema}")
        admin.execute(f"CREATE USER '{self.account}'@'localhost'")
        self.addCleanup(admin.execute, f"DROP USER '{self.account}'@'localhost'")
        admin.execute(f"GRANT SELECT ON {self.schema}.* TO '{self.account}'@'localhost'")
        self.writer = DbMgr(**settings, database=self.schema, user="root")
        self.addCleanup(self.writer.close)
        for ddl in (ROOT / "prototypes/reporting/schema.sql").read_text().split(";"):
            if ddl.strip():
                self.writer.execute(ddl)
        self.store = ReportDb(self.writer)
        self.db = DbMgr(**settings, database=self.schema, user=self.account)
        self.addCleanup(self.db.close)
        self.reader = ReaderDb(self.db, self.schema)

    def test_two_formats_query_trace_and_paging(self):
        a = fixture()
        a["details"] = "🐍" * 4000
        digest = self.store.publish("a", a)
        self.assertEqual(self.store.publish("a", a), digest)
        b = fixture()
        b.pop("request")
        b["result"].pop("traces")
        b["result"].pop("replay_batches")
        b.update(simulation_id="b", config=dict(epochs=1, seed=22), status="completed")
        self.store.publish("b", b)
        sql = ("WITH data AS (SELECT s.simulation_id,master_seed,score,loss,traced FROM simulations s "
               "JOIN episodes USING(simulation_id)) SELECT * FROM data ORDER BY simulation_id")
        first = self.reader.query(sql, 1)
        self.assertEqual(first["next_offset"], 1)
        self.assertEqual(first["rows"], [dict(simulation_id="a", master_seed=11, score=0, loss=None, traced=1)])
        self.assertEqual(self.reader.query(sql, 1, 1)["rows"][0]["traced"], 0)
        self.assertEqual(self.reader.query("SELECT action_source,model_action FROM moves")["rows"],
                         [dict(action_source="epsilon", model_action=None)])
        self.assertEqual(self.reader.query("SELECT sample FROM replay_batches")["rows"], [dict(sample=2)])
        self.assertEqual(self.reader.query("SELECT 5 % 2 AS n")["rows"], [dict(n=1)])
        parts, index = [], 0
        while index is not None:
            reply = self.reader.artifact("a", index)
            parts.append(reply["content"])
            index = reply["next_part"]
        self.assertGreater(len(parts), 1)
        self.assertEqual(json.loads("".join(parts)), a)
        with self.assertRaises(ValueError):
            self.store.publish("a", fixture())

    def test_refuse_incomplete_conflicting_and_partial_records(self):
        for change in [dict(status="failed"), dict(epochs=[]), dict(traces={"1": []})]:
            record = fixture()
            record["result"].update(change)
            with self.assertRaises(ValueError):
                self.store.publish("broken", record)
        record = fixture()
        record["result"]["traces"]["1"][0]["model_action"] = 2
        with self.assertRaises(ValueError):
            self.store.publish("invalid", record)
        record = fixture()
        record["result"]["replay_batches"] *= 2
        with self.assertRaises(pymysql.IntegrityError):
            self.store.publish("partial", record)
        for table in ["simulations", "episodes", "moves", "replay_batches", "artifacts"]:
            self.assertEqual(self.reader.query("SELECT * FROM " + table)["rows"], [])

    def test_durable_redelivery_after_lost_reply_and_poison_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("pending", "archive", "rejected"):
                (root / name).mkdir()
            directory = root / "pending"
            (directory / ".stage-unfinished").write_text("{")
            enqueue(directory, "one", fixture())
            # Commit succeeded but the client lost its acknowledgement.
            self.store.publish("one", fixture())
            offline = Mock()
            offline.publish.side_effect = pymysql.OperationalError(2006, "lost")
            with self.assertRaises(pymysql.OperationalError):
                drain(root, offline)
            self.assertEqual(len(list(directory.glob("*.json"))), 1)
            self.assertEqual(drain(root, self.store), 1)
            (directory / "bad.json").write_text("{")
            enqueue(directory, "one", fixture() | dict(different=True))
            enqueue(directory, "two", fixture())
            self.assertEqual(drain(root, self.store), 1)
            self.assertEqual(drain(root, self.store), 0)
            self.assertEqual(len(list((root / "rejected").iterdir())), 2)
            self.assertEqual(len(list((root / "archive").iterdir())), 2)
            self.assertTrue((directory / ".stage-unfinished").is_file())
            self.assertEqual(self.reader.query("SELECT COUNT(*) n FROM episodes")["rows"], [dict(n=2)])

    def test_grants_and_real_stdio(self):
        self.store.publish("a", fixture())
        with self.assertRaises(ValueError):
            ReaderDb(self.writer, self.schema)
        for sql in ["DELETE FROM episodes", "ALTER TABLE episodes ADD bad INT",
                    "GRANT INSERT ON " + self.schema + ".* TO CURRENT_USER"]:
            with self.assertRaises(pymysql.MySQLError):
                self.db.execute(sql)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.json"
            path.write_text(json.dumps(dict(database=self.schema, unix_socket=SOCKET,
                                            user=self.account, password="")))
            path.chmod(0o400)
            lines = [request("initialize", HELLO), request("notifications/initialized", {}, None),
                     request("tools/list", {}, 2)]
            for name, arguments in [("query", dict(sql="DELETE FROM episodes")),
                                    ("query", dict(sql="SELECT count(*) AS n FROM episodes")),
                                    ("describe_table", dict(table="episodes")), ("simulation_contract", {})]:
                lines.append(request("tools/call", dict(name=name, arguments=arguments), len(lines)))
            result = subprocess.run([sys.executable, "-B", "-m", "prototypes.reporting",
                                     "--connection", str(path), "serve"], input="\n".join(lines)+"\n",
                                    capture_output=True, check=True, text=True, timeout=10)
        replies = [json.loads(line)["result"] for line in result.stdout.splitlines()]
        self.assertEqual(len(replies), 6)
        self.assertEqual(len(replies[1]["tools"]), 5)
        self.assertTrue(replies[2]["isError"])
        self.assertEqual(json.loads(replies[3]["content"][0]["text"])["rows"], [{"n": 1}])
        self.assertIn("traced", replies[4]["content"][0]["text"])
        self.assertIn("move_count", replies[5]["content"][0]["text"])
