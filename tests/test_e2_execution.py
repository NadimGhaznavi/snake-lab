"""T04–T06 exercises through independent SQL connections."""

from concurrent.futures import ThreadPoolExecutor
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from threading import Barrier
from unittest.mock import Mock, patch
from uuid import uuid4

import pymysql

from prototypes.e1.interface.CatalogueDb import CatalogueDb
from prototypes.e2.activity.Admission import Admission
from prototypes.e2.activity.Sidecar import Sidecar
from prototypes.e2.activity.PodRecovery import PodRecovery
from prototypes.e2.entity import RetiredAttempt, matches_pod
from prototypes.reporting.interface.ReportDb import ReportDb
from tests.e2_support import E2Fixture, member_sockets, report, socket_manager


class ExecutionTests(E2Fixture):
    def setUp(self):
        super().setUp()
        self.seed_catalogue()
        self.config["epochs"] = 1500

    def test_concurrent_admission_lost_reply_and_service_restart(self):
        fresh = self.connection()
        other = Admission(CatalogueDb(fresh.db), fresh)
        with ThreadPoolExecutor(2) as pool:
            replies = list(pool.map(lambda client: client.submit(self.config), [self.client, other]))
        self.assertEqual(sorted(r["duplicate"] for r in replies), [False, True])
        self.assertEqual(replies[0]["simulation_id"], replies[1]["simulation_id"])
        attempt = self.store.claim(uuid4().hex)
        self.assertEqual(fresh.claim(attempt.owner), attempt)
        self.assertIsNone(fresh.claim(uuid4().hex))
        reply = other.submit(dict(reversed(self.config.items())) | {"epochs": 1000})
        self.assertEqual(reply["simulation_id"], attempt.simulation_id)
        self.assertTrue(reply["duplicate"])
        self.assertNotIn("result", fresh.read(attempt.simulation_id))
        for extra in ({"epochs": 2000}, {"seed": 5}):
            self.assertEqual(other.submit(self.config | extra)["status"], "busy")

    def test_admission_retries_only_a_known_conflict_once(self):
        for code, expected in ((1213, 2), (2013, 1), (1142, 1)):
            with self.subTest(code=code):
                fault = pymysql.OperationalError(code, "admission failure")
                with patch("prototypes.interface.DbMgr.DbMgr.insert", side_effect=fault) as write:
                    with self.assertRaises(pymysql.Error):
                        self.client.submit(self.config)
                    self.assertEqual(write.call_count, expected)
        self.assertEqual(self.connection().db.manager.query("SELECT simulation_id FROM e2_runs"), [])

    def test_two_members_admit_one_id(self):
        if len(member_sockets()) == 1:
            self.skipTest("Requires the three-member Galera harness")
        remote = self.connection(member=1)
        other = Admission(CatalogueDb(remote.db), remote)
        barrier = Barrier(2, timeout=10)

        def submit(client):
            # Both members hold their local slot lock before either can commit.
            lock = client.executions._slot
            first = True

            def synchronize():
                nonlocal first
                row = lock()
                if first:
                    first = False
                    barrier.wait()
                return row

            with patch.object(client.executions, "_slot", synchronize):
                return client.submit(self.config)

        with ThreadPoolExecutor(2) as pool:
            replies = list(pool.map(submit, (self.client, other)))
        self.assertEqual(sorted(r["duplicate"] for r in replies), [False, True])
        run_id = replies[0]["simulation_id"]
        self.assertEqual(replies[1]["simulation_id"], run_id)
        observer = self.connection(member=2)
        self.assertEqual(observer.db.manager.query("SELECT simulation_id FROM e2_runs"),
                         [{"simulation_id": run_id}])
        self.assertEqual(observer.read(run_id)["status"], "reserved")

    def test_controller_restart_and_pod_name_reuse(self):
        # These are test observations, never a live K3s API call.
        run_id = self.client.submit(self.config)["simulation_id"]
        first = self.store.claim(uuid4().hex)
        controller = self.connection(member=-1)
        self.assertIsNone(controller.active_pod())
        pod = dict(namespace="demo", name="trial", uid=str(uuid4()))
        with self.assertRaises(ValueError):
            self.store.bind_pod(first, "demo", "")
        self.store.bind_pod(first, pod["namespace"], pod["uid"])
        self.connection().bind_pod(first, pod["namespace"], pod["uid"])
        active = controller.active_pod()
        self.assertEqual(active, dict(simulation_id=run_id, attempt=1, namespace="demo",
                                      pod_uid=pod["uid"]))
        self.assertTrue(matches_pod(active, pod))
        self.assertFalse(matches_pod(active, None))
        self.assertFalse(matches_pod(active, pod | {"namespace": "other"}))
        replacement = pod | {"uid": str(uuid4())}
        self.assertFalse(matches_pod(active, replacement))
        with self.assertRaises(ValueError):
            self.store.bind_pod(first, replacement["namespace"], replacement["uid"])
        self.assertIsNone(self.store.claim(uuid4().hex))
        self.store.lost(first, "confirmed eviction")
        second = self.store.claim(uuid4().hex)
        with self.assertRaises(RetiredAttempt):
            self.store.bind_pod(first, pod["namespace"], pod["uid"])
        with self.assertRaises(pymysql.Error):
            self.store.bind_pod(second, pod["namespace"], pod["uid"])
        self.store.bind_pod(second, replacement["namespace"], replacement["uid"])
        self.assertFalse(matches_pod(controller.active_pod(), pod))
        self.assertTrue(matches_pod(controller.active_pod(), replacement))
        self.store.finish(second, report(1500))
        self.assertIsNone(controller.active_pod())

    def bound_controller(self):
        run_id = self.client.submit(self.config)["simulation_id"]
        attempt = self.store.claim(uuid4().hex)
        controller = PodRecovery(self.connection(member=-1), Mock())
        self.assertEqual(controller.reconcile(run_id), "pending")
        controller.observe.assert_not_called()
        self.store.bind_pod(attempt, "demo", "uid1")
        return controller, attempt, run_id

    def test_observe_before_replacing(self):
        controller, first, run_id = self.bound_controller()
        pod = dict(namespace="demo", uid="uid1", state="evicted")
        controller.observe.side_effect = [None, TimeoutError(), ConnectionError(),
                                          pod | {"namespace": "other"}, pod | {"uid": "uid2"},
                                          pod | {"state": "unknown"}, pod | {"state": "healthy"},
                                          pod | {"state": "draining"}, pod]
        for expected in ["pending"] * 6 + ["healthy", "draining"]:
            self.assertEqual(controller.reconcile(run_id), expected)
            controller.observe.assert_called_with("demo", "uid1")
            self.assertEqual(self.store.claim(first.owner), first)
        self.assertEqual(controller.reconcile(run_id), "reserved")
        second = self.store.claim(uuid4().hex)
        self.assertEqual((second.simulation_id, second.number), (run_id, 2))
        self.store.bind_pod(second, "demo", "uid2")
        controller.observe.side_effect = None
        controller.observe.return_value = pod
        self.assertEqual(controller.reconcile(run_id), "pending")
        with self.assertRaises(RetiredAttempt):
            self.store.finish(first, report(1500))
        self.store.finish(second, report(1500))
        self.assertEqual(controller.reconcile(run_id), "completed")
        self.assertEqual([a["status"] for a in self.store.read(run_id)["attempts"]], ["lost", "completed"])

    def test_assigned_limit_ends_the_run(self):
        controller, _, run_id = self.bound_controller()
        controller.observe.return_value = dict(namespace="demo", uid="uid1", state="limit_exceeded")
        self.assertEqual(controller.reconcile(run_id), "failed")
        self.assertEqual(self.store.read(run_id)["diagnostic"]["operation"], "resource_limit")
        self.assertIsNone(self.store.claim(uuid4().hex))

    def test_commit_during_eviction_lookup(self):
        controller, first, run_id = self.bound_controller()

        def observe(namespace, uid):
            self.store.finish(first, report(1500))
            return dict(namespace=namespace, uid=uid, state="evicted")

        controller.observe.side_effect = observe
        self.assertEqual(controller.reconcile(run_id), "completed")
        self.assertIsNone(self.store.claim(uuid4().hex))
        self.assertEqual(self.store.read(run_id)["result"], report(1500))

    def test_sidecar_automatically_queues_committed_history(self):
        with TemporaryDirectory() as tmp:
            queue = Path(tmp)
            self.config["epochs"] = 1
            sidecar = Sidecar(self.store, self.catalogue, None, report_directory=queue)
            for status in ("failed", "completed"):
                self.config["seed"] += 1
                run_id = self.client.submit(self.config)["simulation_id"]
                outcome = report(1) if status == "completed" else dict(status="failed", operation="test")
                with patch.object(sidecar, "_run", return_value=outcome):
                    self.assertEqual(sidecar.run_once()["status"], status)
                if status == "failed":
                    self.assertEqual(list(queue.iterdir()), [])
            [path] = list(queue.iterdir())
            item = json.loads(path.read_bytes())
            self.assertEqual(item["simulation_id"], run_id)
            self.assertEqual(item["record"]["result"], self.store.read(run_id)["result"])
            self.assertNotIn("diagnostic", item["record"]["attempts"][0])

    def test_completed_history_exports_to_reporting_only_after_success(self):
        run_id = self.client.submit(self.config)["simulation_id"]
        first = self.store.claim(uuid4().hex)
        self.store.lost(first, "private diagnostic")
        self.store.finish(self.store.claim(uuid4().hex), report(1500))
        with socket_manager(self.database, 0) as db:
            for sql in (Path(__file__).parents[1] / "prototypes/reporting/schema.sql").read_text().split(";"):
                if sql.strip():
                    db.execute(sql)
            store = ReportDb(db)
            with self.assertRaises(ValueError):
                store.publish(run_id, self.store.read(run_id, (1, 3)))
            store.publish(run_id, self.store.read(run_id))
            rows = db.query("SELECT content FROM artifacts ORDER BY part")
            saved = json.loads("".join(row["content"] for row in rows))
            self.assertEqual(saved["result"], report(1500))
            self.assertEqual([a["status"] for a in saved["attempts"]], ["lost", "completed"])
            self.assertNotIn("diagnostic", saved["attempts"][0])

    def test_worker_loss_and_late_writer(self):
        run_id = self.client.submit(self.config)["simulation_id"]
        first = self.store.claim(uuid4().hex)
        self.store.lost(first, "eviction")
        second = self.connection().claim(uuid4().hex)
        with self.assertRaises(RetiredAttempt):
            self.store.finish(first, report(1500))
        self.store.finish(second, report(1500))
        reply = self.connection().read(run_id, (350, 450))
        self.assertEqual([r["episode"] for r in reply["result"]["epochs"]], list(range(350, 451)))
        self.assertEqual([r["status"] for r in reply["attempts"]], ["lost", "completed"])
        self.assertEqual(reply["config"]["epochs"], 1500)
        with self.assertRaises(ValueError):
            self.store.read(run_id, (0, 2))

    def test_longest_completed_and_specific_id(self):
        ids = []
        for budget in (1000, 1500):
            ids.append(self.client.submit(self.config | {"epochs": budget})["simulation_id"])
            self.store.finish(self.store.claim(uuid4().hex), report(budget))
        active = self.client.submit(self.config | {"seed": 99})
        self.assertEqual(active["status"], "reserved")
        self.assertEqual(self.client.submit(self.config | {"epochs": 800})["simulation_id"], ids[1])
        self.assertEqual(len(self.store.read(ids[0])["result"]["epochs"]), 1000)

    def test_partial_or_out_of_order_never_commits(self):
        run_id = self.client.submit(self.config)["simulation_id"]
        attempt = self.store.claim(uuid4().hex)
        for malformed in (report(1), report(1500)):
            malformed["epochs"][-1]["episode"] = 1
            with self.assertRaises(ValueError):
                self.store.finish(attempt, malformed)
        with patch.object(self.store.db.manager._connection, "commit", side_effect=RuntimeError("before commit")):
            with self.assertRaises(RuntimeError):
                self.store.finish(attempt, report(1500))
        self.assertEqual(self.store.db.manager.query("SELECT simulation_id FROM e2_results"), [])
        self.assertEqual(self.store.read(run_id)["status"], "running")
        self.store.finish(attempt, report(1500))
        self.assertEqual(self.store.read(run_id)["status"], "completed")

    def test_known_failure_blocks_only_covered_budgets(self):
        original = self.client.submit(self.config)["simulation_id"]
        self.store.finish(self.store.claim(uuid4().hex),
                          {"status": "failed", "epoch": 1200, "error": "bad actions"})
        for count in (1200, 1501):
            repeat = self.client.submit(self.config | {"epochs": count})
            self.assertTrue(repeat["duplicate"])
            self.assertEqual(repeat["diagnostic"]["error"], "bad actions")
        self.assertNotIn("result", self.store.read(original, (1, 1000)))
        self.assertFalse(self.client.submit(self.config | {"epochs": 1199})["duplicate"])

    def test_exact_validation_and_retry_exhaustion(self):
        self.client.submit(self.config)
        self.store.finish(self.store.claim(uuid4().hex), {"status": "rejected", "errors": ["x"]})
        self.assertTrue(self.client.submit(self.config)["duplicate"])
        short = self.client.submit(self.config | {"epochs": 1499})
        self.assertFalse(short["duplicate"])
        for _ in range(2):
            self.store.lost(self.store.claim(uuid4().hex), "eviction", retries=1)
        self.assertEqual(self.connection().read(short["simulation_id"])["status"], "halted")
        self.assertIsNone(self.store.claim(uuid4().hex))
        self.assertEqual(self.client.submit(self.config | {"seed": 91})["status"], "halted")
