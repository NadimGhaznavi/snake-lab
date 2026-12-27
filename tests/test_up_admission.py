"""I3 executable examples for UC-001. No storage or server required."""

import json
from pathlib import Path
import unittest

from prototypes.admission import Decision, Outcome, Record, Request, decide


CATALOGUE = {"model_version": {1, 12}, "replay_memory_version": {1, 8},
             "training_version": {1, 21}}
BASELINE = json.loads((Path(__file__).resolve().parents[1] /
                       "examples/transformer-epsilon.json").read_text())
B = BASELINE | {
    "seed": 42, "epochs": 1500,
    "model_version": 1, "replay_memory_version": 8, "training_version": 1,
    "model_options": {}, "replay_options": {"epochs": 3, "order": [1, 2]},
    "training_options": {},
}


def request(epochs=1500, **changes):
    return Request.resolve(B | {"epochs": epochs} | changes, CATALOGUE)


class AdmissionTests(unittest.TestCase):
    def test_all_eight_selections_are_distinct(self):
        combinations = [(1, 1, 1), (1, 8, 1), (12, 8, 21), (12, 1, 1),
                        (1, 1, 21), (12, 8, 1), (12, 1, 21), (1, 8, 21)]
        history = []
        for name, (model, memory, trainer) in zip("ABCDEFGH", combinations, strict=True):
            candidate = request(model_version=model, replay_memory_version=memory,
                                training_version=trainer)
            self.assertEqual(decide(candidate, history), Decision(Outcome.RESERVE))
            history.append(Record(name, candidate, Outcome.COMPLETED))
            self.assertEqual(decide(candidate, history), Decision(Outcome.COMPLETED, name))

    def test_versions_are_role_specific_and_required(self):
        for key in (*CATALOGUE, "seed", "epochs"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                Request.resolve({k: v for k, v in B.items() if k != key}, CATALOGUE)
        for changes in ({"model_version": 8}, {"model_version": True}, {"seed": False},
                        {"epochs": 0}, {"epochs": 1.5}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                request(**changes)

    def test_identity_preserves_nested_fields_types_and_array_order(self):
        reordered = dict(reversed(B.items()))
        reordered["replay_options"] = {"order": [1, 2], "epochs": 3}
        snapshot = Request.resolve(reordered, CATALOGUE)
        reordered["replay_options"]["epochs"] = 4
        self.assertEqual(snapshot, request())
        for candidate in (request(seed=43), Request.resolve(reordered, CATALOGUE),
                          request(replay_options={"epochs": 3, "order": [2, 1]}),
                          request(replay_options={"epochs": 3, "order": [True, 2]})):
            self.assertNotEqual(candidate.identity, snapshot.identity)

    def test_longest_completion_has_priority_over_the_slot(self):
        shorter = Record("S", request(1000), Outcome.COMPLETED)
        longer = Record("L", request(), Outcome.COMPLETED)
        running = Record("A", request(2000), Outcome.ACTIVE)
        for history in ([shorter, longer], [longer, shorter]):
            for budget in (800, 1000, 1500):
                reply = decide(request(budget), history, active=running)
                self.assertEqual(reply, Decision(Outcome.COMPLETED, "L"))
                self.assertTrue(reply.duplicate)
            self.assertEqual(decide(request(1501), history), Decision(Outcome.RESERVE))
        active = Record("L", request(), Outcome.ACTIVE)
        self.assertEqual(decide(request(800), [shorter], active=active), Decision(Outcome.COMPLETED, "S"))
        self.assertEqual(decide(request(1200), [shorter], active=active), Decision(Outcome.ACTIVE, "L"))
        self.assertEqual(decide(request(1501), [shorter], active=active), Decision(Outcome.BUSY))

    def test_active_match_then_failure_at_1200(self):
        active = Record("A", request(), Outcome.ACTIVE)
        self.assertEqual(decide(request(1000), [], active=active), Decision(Outcome.ACTIVE, "A"))
        for candidate in (request(1501), request(seed=43)):
            self.assertEqual(decide(candidate, [], active=active), Decision(Outcome.BUSY))
        failure = Record("A", request(), Outcome.CLIENT_ERROR, failed_at=1200)
        other = Record("B", request(seed=43), Outcome.ACTIVE)
        for budget in (1000, 1199):
            reply = decide(request(budget), [failure])
            self.assertEqual(reply.outcome, Outcome.RESERVE)
            self.assertFalse(reply.duplicate)
        for budget in (1200, 1500, 1501):
            reply = decide(request(budget), [failure], active=other)
            self.assertEqual(reply, Decision(Outcome.CLIENT_ERROR, "A"))
            self.assertTrue(reply.duplicate)
        self.assertEqual(decide(request(seed=43), [failure]), Decision(Outcome.RESERVE))

    def test_validation_only_matches_exact_budget(self):
        rejected = Record("R", request(), Outcome.REJECTED)
        self.assertEqual(decide(request(), [rejected]), Decision(Outcome.REJECTED, "R"))
        for candidate in (request(1499), request(1501), request(model_version=12)):
            self.assertEqual(decide(candidate, [rejected]), Decision(Outcome.RESERVE))
        with self.assertRaises(ValueError):
            Record("R", request(), Outcome.REJECTED, failed_at=1)

    def test_halt_prevents_new_work_and_preserves_retrieval(self):
        completed = Record("S", request(), Outcome.COMPLETED)
        self.assertEqual(decide(request(), [completed], halted=True), Decision(Outcome.COMPLETED, "S"))
        self.assertEqual(decide(request(seed=43), [completed], halted=True), Decision(Outcome.HALTED))

    def test_inconsistent_snapshot_cannot_free_a_slot(self):
        with self.assertRaises(ValueError):
            decide(request(), [Record("S", request(), Outcome.ACTIVE)])
        with self.assertRaises(ValueError):
            decide(request(), [], active=Record("S", request(), Outcome.COMPLETED))
        with self.assertRaises(ValueError):
            Record("S", request(), Outcome.BUSY)
        for invalid in (None, 0, 1501):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                Record("S", request(), Outcome.CLIENT_ERROR, failed_at=invalid)
