"""UC-001 and UC-002. A fresh controller and a separate database reader on every step."""

from unittest.mock import Mock
from uuid import uuid4

from prototypes.e2.entity import RetiredAttempt
from prototypes.e3.activity.Controller import Controller
from prototypes.e3.interface.AttemptDb import AttemptDb
from prototypes.e3.interface.Pine import NAMESPACE, Unconfirmed
from tests.e2_support import E2Fixture, report


class ControllerTests(E2Fixture):
    def setUp(self):
        super().setUp()
        self.seed_catalogue()
        self.run_id = self.client.submit(self.config)["simulation_id"]
        self.pine = Mock()
        self.uid = str(uuid4())

    def event(self, state):
        obs = dict(uid=self.uid, namespace=NAMESPACE, state=state)
        return dict(state=state, attempt=dict(uid=self.uid, observation=obs))

    def step(self, *events):
        self.pine.request.side_effect = events
        return Controller(AttemptDb(self.connection(member=-1).db), self.pine).step(self.run_id)

    def test_resume_reconcile_and_retire(self):
        with self.assertRaises(Unconfirmed):
            self.step(Unconfirmed("lost start"))
        self.assertEqual(self.step(dict(state="pending", attempt={})), "pending")
        self.assertEqual(self.step(self.event("pending")), "bound")
        for call in self.pine.request.call_args_list:
            self.assertEqual(call.args, ("start-attempt", self.run_id, 1))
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
