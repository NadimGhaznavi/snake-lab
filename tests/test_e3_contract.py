"""Offline release checks. No service, ticket, container engine or database."""

from pathlib import Path
import unittest
import hashlib

from scripts.container_tool import recipe
from prototypes.e3.interface.Pine import Pine, SCOPE, TEMPLATE, NAMESPACE, Unconfirmed, OPERATIONS
from unittest.mock import Mock
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


class OwnerTests(unittest.TestCase):
    def setUp(self):
        self.call = Mock()
        self.pine = Pine("v4.0.2", "c" * 40, "sha256:" + "a" * 64, self.call)
        self.image = self.pine.image
        self.offer = dict(template=TEMPLATE, operations=list(OPERATIONS), **self.image)
        self.cat = dict(**SCOPE, protocol=1, services={"attempt": self.offer})
        self.item = dict(**SCOPE, **self.image, resource="v4.0.2", service="image", state="verified")
        self.inventory = dict(**SCOPE, protocol=1, view="inventory", before=None,
                              enrollment={"state": "ready"}, records=[self.item])
        self.run_id = uuid4().hex
        self.uid = str(uuid4())

    def test_missing_or_different_offer(self):
        for change in ({"environment": "prod"}, {"protocol": 2}, {"services": {}},
                       {"services": {"attempt": self.offer | {"tag": "v4.0.3"}}}):
            self.call.reset_mock()
            self.call.side_effect = [self.cat | change]
            with self.assertRaises(Unconfirmed):
                self.pine.request("start-attempt", self.run_id, 1)
            self.call.assert_called_once_with("catalog")

    def test_no_start_for_unverified_or_unretired(self):
        for records in ([], [self.item | {"state": "requested"}], [self.item | {"digest": "other"}],
                        [self.item, dict(**SCOPE, **self.image, service="attempt", resource="other")]):
            self.call.side_effect = [self.cat, self.inventory | {"records": records}]
            with self.assertRaises(Unconfirmed):
                self.pine.request("start-attempt", self.run_id, 1)

    def test_paginated_inventory_and_conditional_retire(self):
        detail = dict(namespace=NAMESPACE, uid=self.uid, template=TEMPLATE,
                      simulation=self.run_id, number=1)
        event = dict(**SCOPE, **self.image, resource=self.run_id + "-1",
                     service="attempt", state="retired", attempt=detail)
        self.call.side_effect = [self.cat, self.inventory | dict(records=[], before=17), self.inventory, event]
        self.assertEqual(self.pine.request("retire-attempt", self.run_id, 1, self.uid), event)
        self.call.assert_any_call("inventory", before=17)
        self.call.assert_called_with("retire-attempt", simulation=self.run_id, attempt=1, uid=self.uid)
        self.call.side_effect = [self.cat, self.inventory, event]
        with self.assertRaises(Unconfirmed):
            self.pine.request("observe-attempt", self.run_id, 1, str(uuid4()))


class ImageTests(unittest.TestCase):
    def test_release_inputs(self):
        spec = recipe(ROOT)
        self.assertEqual(spec["project"], "NadimGhaznavi/snake-lab")
        self.assertEqual(spec["repository"], "snake-lab")
        self.assertEqual(spec["platform"], "linux/amd64")
        self.assertEqual(spec["smoke"], ["-B", "-m", "prototypes.e3.smoke"])
        for name in ("container_tool.py", "publish-container.sh"):
            target = Path("scripts", name)
            original = ROOT / ".agents/skills/bmforge-containerization/assets" / target
            self.assertEqual(original.read_bytes(), (ROOT / target).read_bytes())
        self.assertTrue((ROOT / "scripts/publish-container.sh").stat().st_mode & 0o111)

    def test_pinned_migration(self):
        entries = (ROOT / "deploy/e3/migration.sha256").read_text().splitlines()
        self.assertEqual(len(entries), 8)
        for row in entries:
            digest, name = row.split("  ")
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), digest, name)

    def test_locked_inputs(self):
        build = (ROOT / "Containerfile").read_text()
        self.assertRegex(build, r"^FROM [^\s]+@sha256:[0-9a-f]{64}\n")
        self.assertIn("--require-hashes", build)
        self.assertIn("USER 65532:65532", build)
        self.assertIn("WORKDIR /app", build)
        lines = (ROOT / "deploy/e3/requirements.txt").read_text().splitlines()
        for line in lines:
            if not line.startswith("#"):
                self.assertRegex(line, r"^[\w-]+(?:==\S+| @ https://download\.pytorch\.org/\S+) --hash=sha256:[0-9a-f]{64}$")
        self.assertTrue(any("torch-2.8.0%2Bcpu" in line for line in lines))
        self.assertEqual((ROOT / ".containerignore").read_text().splitlines()[0], "**")
