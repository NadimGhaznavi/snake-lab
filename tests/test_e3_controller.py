"""UC-001 and UC-002. A fresh controller and a separate database reader on every step."""

import json
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4

import pymysql

from prototypes.e2.entity import RetiredAttempt
from prototypes.e2.interface.PodDb import BindingError
from prototypes.e3.activity.Controller import Controller
from prototypes.e3.interface.Runner import Runner
from prototypes.e3 import owner, runner
from prototypes.e3.interface.Pine import NAMESPACE, OPERATIONS, Pine, SCOPE, TEMPLATE, Unconfirmed, Unrecorded
from tests.e2_support import LOCAL, E2Fixture, member_sockets, report


class ControllerTests(E2Fixture):
    def setUp(self):
        super().setUp()
        self.seed_catalogue()
        self.run_id = self.client.submit(self.config)["simulation_id"]
        self.admin = self.connection().db.manager
        self.pine = Mock()
        self.uid = str(uuid4())

        self.remote = Runner(dict(tag="v4.0.4", commit="c"*40, digest="sha256:"+"a"*64), LOCAL)
        self.drop = None
        self.enterContext(patch("prototypes.e3.interface.Runner.exchange", self.exchange))
        self.enterContext(patch.object(runner, "verify_release"))
        self.enterContext(patch.object(runner, "connect", self.connect_runner))

    def connect_runner(self, role, approval):
        self.assertEqual((role, approval), ("controller", LOCAL))
        return self.connection(member=-1).db

    def exchange(self, role, raw):
        reply = runner.respond(role, raw)
        if json.loads(raw)["action"] == self.drop:
            self.drop = None
            raise ConnectionError("Lost after commit")
        return reply

    def event(self, state):
        obs = dict(uid=self.uid, namespace=NAMESPACE, state=state)
        return dict(state=state, attempt=dict(uid=self.uid, observation=obs))

    def step(self, *events):
        self.pine.request.side_effect = events
        return Controller(self.remote, self.pine).step(self.run_id)

    def test_resume_reconcile_and_retire(self):
        with self.assertRaises(Unconfirmed):
            self.step(Unconfirmed("lost start"))
        self.assertEqual(self.step(dict(state="pending", attempt={})), "pending")
        self.assertEqual(self.step(self.event("pending")), "bound")
        self.assertEqual([call.args for call in self.pine.request.call_args_list],
                         [(op, self.run_id, 1) for op in ("start-attempt", "observe-attempt", "observe-attempt")])
        old = self.store.pod_attempt(self.run_id, 1, NAMESPACE, self.uid)
        for state in ("healthy", "draining", "pending"):
            self.assertEqual(self.step(self.event(state)), state)
        self.assertNotIn("result", self.store.read(self.run_id))
        with self.assertRaises(Unconfirmed):
            self.step(self.event("evicted"), Unconfirmed("lost retirement"))
        self.pine.request.assert_called_with("retire-attempt", self.run_id, 1, self.uid)
        self.assertEqual(self.step(self.event("retiring"), self.event("retiring")), "retiring")
        self.assertEqual(self.store.read(self.run_id)["attempt"], 1)
        retired = self.event("retired")
        self.uid = str(uuid4())
        self.assertEqual(self.step(retired, self.event("healthy")), "bound")
        self.pine.request.assert_called_with("start-attempt", self.run_id, 2)
        with self.assertRaises(RetiredAttempt):
            self.store.finish(old, report(4))
        attempt = self.store.pod_attempt(self.run_id, 2, NAMESPACE, self.uid)
        self.store.finish(attempt, report(4))
        self.assertEqual(self.step(self.event("completed"), self.event("retired")), "completed")
        self.assertEqual(self.store.read(self.run_id)["result"], report(4))
        self.pine.request.assert_called_with("retire-attempt", self.run_id, 2, self.uid)

    def test_owner_resubmission_while_active_and_awaiting_retirement(self):
        self.assertEqual(self.step(self.event("healthy")), "bound")
        release = dict(tag="v4.0.2", commit="c" * 40, digest="sha256:" + "a" * 64)
        pine = Pine(**release, call=Mock())
        offer = dict(history=LOCAL.history, approval_revision=LOCAL.approval_revision, template=TEMPLATE, operations=list(OPERATIONS), **pine.image)
        catalog = dict(**SCOPE, protocol=1, services={"attempt": offer})
        image = dict(**SCOPE, **pine.image, resource=release["tag"], service="image", state="verified")
        pod = dict(**SCOPE, **pine.image, resource=self.run_id + "-1", service="attempt", state="healthy", attempt=offer)
        inventory = dict(**SCOPE, protocol=1, view="inventory", before=None,
                         enrollment={"state": "ready"}, records=[image, pod])

        def submit(epochs):
            args = SimpleNamespace(action="submit", release=Mock(), config=Mock(),
                                   approval_revision=LOCAL.approval_revision)
            args.release.read_text.return_value = json.dumps(release)
            args.config.read_text.return_value = json.dumps(self.config | {"epochs": epochs})
            pine.call.side_effect = [catalog, inventory]
            with (patch.object(owner, "verify_checkout"), patch.object(owner, "Pine", return_value=pine)):
                return owner.execute(args)

        for expected in ("running", "completed"):
            duplicate = submit(3)
            self.assertTrue(duplicate["duplicate"])
            self.assertEqual(duplicate["simulation_id"], self.run_id)
            self.assertEqual(duplicate["status"], expected)
            self.assertEqual(submit(5), {"status": "busy", "duplicate": False})
            if expected == "running":
                attempt = self.store.pod_attempt(self.run_id, 1, NAMESPACE, self.uid)
                self.store.finish(attempt, report(4))
                pod["state"] = "retiring"
        self.step(self.event("retired"))
        inventory["records"] = [image]
        self.assertEqual(submit(5)["status"], "reserved")

    def drain(self):
        self.admin.execute("UPDATE e3_approval SET phase='draining' WHERE singleton=1")

    def close_history(self):
        # DBA fixture only. A free slot without a retirement receipt is insufficient.
        # A step may have committed on another member. Start with a synchronized read.
        with self.admin.transaction():
            gate = self.admin.query(
                "SELECT phase,approval_revision FROM e3_approval WHERE singleton=1 FOR UPDATE")
            if gate != [dict(phase="draining", approval_revision=LOCAL.approval_revision)]:
                return 0
            return self.admin.execute(
                "UPDATE e3_approval SET phase='closed' WHERE singleton=1 "
                "AND EXISTS (SELECT 1 FROM e2_slot WHERE slot_id=1 AND simulation_id IS NULL "
                "AND owner IS NULL AND halted=0) AND NOT EXISTS (SELECT 1 FROM e2_pods WHERE retired=0) "
                "AND NOT EXISTS (SELECT 1 FROM e2_runs WHERE status IN ('reserved','running','halted')) "
                "AND NOT EXISTS (SELECT 1 FROM e2_attempts WHERE status='running')")

    def test_drain_lost_start_and_lost_retirement(self):
        with self.assertRaises(Unconfirmed):
            self.step(Unconfirmed("lost start reply"))
        self.drain()
        self.assertEqual(self.close_history(), 0)
        with self.assertRaises(Unconfirmed):
            self.step(Unconfirmed("unknown"))
        self.assertEqual(self.store.read(self.run_id)["status"], "running")
        self.assertEqual(self.step(self.event("healthy")), "bound")
        self.pine.request.assert_called_with("observe-attempt", self.run_id, 1)
        attempt = self.store.pod_attempt(self.run_id, 1, NAMESPACE, self.uid)
        self.store.finish(attempt, report(4))
        with self.assertRaises(Unconfirmed):
            self.step(self.event("completed"), Unconfirmed("lost retirement"))
        self.assertEqual(self.close_history(), 0)
        self.assertEqual(self.step(self.event("retired")), "completed")
        self.assertEqual(self.store.read(self.run_id)["result"], report(4))
        self.assertEqual(self.close_history(), 1)
        with self.assertRaises(BindingError):
            self.store.read(self.run_id)

    def test_unrecorded_claim_does_not_replay(self):
        self.store.claim(uuid4().hex)
        self.drain()
        self.assertEqual(self.close_history(), 0)
        self.assertEqual(self.step(Unrecorded()), "unrecorded")
        self.assertEqual(self.step(), "unrecorded")
        self.pine.request.assert_called_once_with("observe-attempt", self.run_id, 1)
        self.assertEqual(self.close_history(), 1)

    def test_other_member_closes_admission_during_claim(self):
        if len(member_sockets()) == 1:
            self.skipTest("Requires multiple Galera members")
        other = self.connection(member=1).db.manager
        # Another member closes the gate after the write but before certification.
        commit = self.store.db.manager._connection.commit

        def close_then_commit():
            other.execute("UPDATE e3_approval SET phase='draining' WHERE singleton=1")
            commit()

        with patch.object(self.store.db.manager._connection, "commit", close_then_commit):
            with self.assertRaises(pymysql.OperationalError) as aborted:
                self.store.claim(uuid4().hex)
        self.assertEqual(aborted.exception.args[0], 1213)
        self.assertEqual(self.connection().read(self.run_id)["attempt"], 0)
        self.assertEqual(self.close_history(), 0)
        self.assertEqual(self.step(), "unrecorded")

    def test_old_revision_does_not_submit_after_primary_returns(self):
        release = dict(tag="v4.0.3", commit="c"*40, digest="sha256:" + "a"*64)
        pine = Pine(**release, call=Mock())
        offer = dict(history="primary", approval_revision="b"*32, template=TEMPLATE,
                     operations=list(OPERATIONS), **pine.image)
        catalog = dict(**SCOPE, protocol=1, services={"attempt": offer})
        image = dict(**SCOPE, **pine.image, resource=release["tag"], service="image", state="verified")
        inventory = dict(**SCOPE, protocol=1, view="inventory", before=None,
                         enrollment={"state":"ready"}, records=[image])
        for action in ("register", "submit", "step", "read"):
            args = SimpleNamespace(action=action, approval_revision=LOCAL.approval_revision, release=Mock())
            args.release.read_text.return_value = json.dumps(release)
            pine.call.side_effect = [catalog, inventory]
            with (self.subTest(action=action), patch.object(owner, "verify_checkout"),
                  patch.object(owner, "Pine", return_value=pine), patch.object(owner, "Runner") as dial):
                with self.assertRaisesRegex(Unconfirmed, "approval change"):
                    owner.execute(args)
                dial.assert_not_called()

    def test_reservation_without_claim_blocks_switch(self):
        self.drain()
        self.assertEqual(self.close_history(), 0)
        with self.assertRaises(BindingError):
            self.store.claim(uuid4().hex)
        self.assertEqual(self.step(), "unrecorded")
        self.pine.request.assert_not_called()
        self.assertEqual(self.close_history(), 1)

    def test_unconfirmed_commit_never_retires(self):
        self.assertEqual(self.step(self.event("healthy")), "bound")
        for state in ("completed", "failed"):
            with self.assertRaises(Unconfirmed):
                self.step(self.event(state))
            self.pine.request.assert_called_with("observe-attempt", self.run_id, 1, self.uid)
            self.assertEqual(self.store.read(self.run_id)["status"], "running")

    def test_refusal_before_claim_and_wrong_slot(self):
        self.pine.check.side_effect = Unconfirmed("disabled")
        with self.assertRaises(Unconfirmed):
            self.step()
        self.assertIsNone(self.store.claim(uuid4().hex, simulation_id=uuid4().hex))
        self.assertEqual(self.store.read(self.run_id)["attempt"], 0)
        self.pine.request.assert_not_called()

    def test_lost_claim_reply_never_issues_speculative_start(self):
        self.drop = "claim"
        with self.assertRaises(Unconfirmed):
            self.step()
        self.pine.request.assert_not_called()
        self.assertEqual(self.store.read(self.run_id)["attempt"], 1)
        self.drain()
        self.assertEqual(self.step(Unrecorded()), "unrecorded")
        self.pine.request.assert_called_once_with("observe-attempt", self.run_id, 1)

    def test_lost_binding_and_retirement_replies_preserve_result(self):
        self.drop = "bind"
        with self.assertRaises(Unconfirmed):
            self.step(self.event("pending"))
        self.assertEqual(self.step(self.event("healthy")), "healthy")
        self.pine.request.assert_called_with("observe-attempt", self.run_id, 1, self.uid)
        attempt = self.store.pod_attempt(self.run_id, 1, NAMESPACE, self.uid)
        self.store.finish(attempt, report(4))
        self.drop = "retired"
        with self.assertRaises(Unconfirmed):
            self.step(self.event("completed"), self.event("retired"))
        self.assertEqual(self.step(self.event("retired")), "completed")
        self.assertEqual(self.remote("read", simulation=self.run_id)["result"], report(4))
        self.drop = "submit"
        config = self.config | {"epochs": 5}
        with self.assertRaises(Unconfirmed):
            self.remote("submit", config=config, allow_new=True)
        again = self.remote("submit", config=config, allow_new=True)
        self.assertTrue(again["duplicate"])
        self.assertEqual(again["attempt"], 0)

    def test_wrong_uid_and_replayed_claim_after_eviction(self):
        self.assertEqual(self.step(self.event("healthy")), "bound")
        key = dict(simulation=self.run_id, number=1, uid=self.uid)
        with self.assertRaises(Unconfirmed):
            self.remote("reconcile", **(key | dict(uid=str(uuid4()))), state="evicted")
        self.assertEqual(self.store.read(self.run_id)["status"], "running")
        self.assertEqual(self.remote("reconcile", **key, state="evicted"), "reserved")
        with self.assertRaises(Unconfirmed):
            self.remote("claim", simulation=self.run_id, number=1)
        self.remote("retired", **key)
        with self.assertRaises(Unconfirmed):
            self.remote("claim", simulation=self.run_id, number=0)
        self.assertEqual(self.store.read(self.run_id)["attempt"], 1)
