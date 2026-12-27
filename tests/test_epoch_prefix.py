"""T07 checks for the independent-run experiment."""

import json
import unittest

from scripts.check_epoch_prefix import ROOT, compare, experiment


class EpochPrefixTests(unittest.TestCase):
    def test_extra_epochs_are_excluded(self):
        first = {"episode": 1, "seed": 42, "loss": None}
        report = compare([first], [first.copy(), {"episode": 2}])
        self.assertEqual(report, {"epochs": 1, "differences": {}, "first": None})

    def test_budget_dependent_schedule_changes_prefix(self):
        def schedule(budget):
            return [{"episode": i, "epsilon": 1 - i / budget}
                    for i in range(1, budget + 1)]

        report = compare(schedule(2), schedule(4))
        self.assertEqual(report["differences"], {"epsilon": 2})
        self.assertEqual(report["first"], {"epoch": 1, "field": "epsilon",
                                          "original": 0.5, "observed": 0.75})

    def test_zero_is_distinct_from_missing_loss(self):
        row = {"episode": 1, "loss": None}
        self.assertEqual(compare([row], [row | {"loss": 0.0}])["differences"], {"loss": 1})
        with self.assertRaises(ValueError):
            compare([row], [{"episode": 1}])

    def test_incomplete_prefix_is_not_a_match(self):
        for left, right in (([], []), ([{"episode": 1}], [])):
            with self.assertRaises(ValueError):
                compare(left, right)

    def test_bad_trial_settings_fail_before_execution(self):
        for short, long, threads in [(0, 2, 1), (2, 2, 1), (3, 2, 1), (1, 2, 0), (1, 2, 1)]:
            with self.subTest(short=short, long=long, threads=threads), self.assertRaises(ValueError):
                experiment({}, short, long, threads)

    def test_archived_identical_configs_have_different_losses(self):
        base = ROOT / "artifacts/transformer-epsilon-nice-500-baseline"
        partial = ROOT / "artifacts/transformer-epsilon-nice-five-thread-partial"

        def rows(path):
            return [json.loads(line) for line in (path / "episodes.jsonl").read_text().splitlines()]

        self.assertEqual(json.loads((base / "config.json").read_text()),
                         json.loads((partial / "config.json").read_text()))
        comparison = compare(rows(partial), rows(base))
        self.assertEqual(comparison["epochs"], 24)
        self.assertEqual(comparison["differences"], {"loss": 20})
        self.assertEqual(comparison["first"]["epoch"], 4)
