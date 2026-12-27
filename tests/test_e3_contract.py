"""Offline release checks. No service, ticket, container engine or database."""

import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

from prototypes.e3.interface.Pine import (NAMESPACE, OPERATIONS, SCOPE, TEMPLATE,
                                          Pine, Unconfirmed, Unrecorded, command)
from scripts.container_tool import recipe

ROOT = Path(__file__).resolve().parents[1]


class OwnerTests(unittest.TestCase):
    def setUp(self):
        self.call = Mock()
        self.pine = Pine("v4.0.2", "c" * 40, "sha256:" + "a" * 64, self.call)
        self.image = self.pine.image
        self.binding = dict(history="primary", approval_revision="d" * 32)
        self.offer = dict(**self.binding, template=TEMPLATE, operations=list(OPERATIONS), **self.image)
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
        detail = dict(**self.binding, namespace=NAMESPACE, uid=self.uid, template=TEMPLATE,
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


    def test_same_image_changed_history_or_revision(self):
        self.call.side_effect = [self.cat, self.inventory]
        self.pine.check("start-attempt")
        for changed in (dict(history="control"), dict(approval_revision="e"*32),
                        dict(history="other"), dict(approval_revision="d"*31)):
            with self.subTest(changed=changed):
                self.call.side_effect = [self.cat | dict(services=dict(attempt=self.offer | changed))]
                with self.assertRaises(Unconfirmed):
                    self.pine.check("start-attempt")

    def test_start_command_and_changed_receipts(self):
        detail = dict(**self.binding, simulation=self.run_id, number=1, template=TEMPLATE,
                      namespace=NAMESPACE, uid=self.uid)
        event = dict(**SCOPE, **self.image, service="attempt", state="pending", attempt=detail,
                     resource=self.run_id + "-1")
        self.call.side_effect = [self.cat, self.inventory, event]
        self.pine.request("start-attempt", self.run_id, 1)
        params = self.call.call_args.kwargs
        self.assertEqual(params.pop("approval_revision"), self.binding["approval_revision"])
        self.assertEqual(set(params), {"simulation", "attempt", "tag", "template", "digest"})
        for action in OPERATIONS:
            stale = event | dict(attempt=detail | dict(approval_revision="0"*32))
            self.call.side_effect = [self.cat, self.inventory, stale]
            with self.assertRaises(Unconfirmed):
                self.pine.request(action, self.run_id, 1, self.uid if action != "start-attempt" else None)

    @patch("prototypes.e3.interface.Pine.subprocess.run")
    def test_cli_no_intent_requires_explicit_writer_refusal(self, run):
        for failure in ("attempt.conflict", "enrollment.not_found", "attempt.unrecorded"):
            run.return_value = subprocess.CompletedProcess([], 1, b"", json.dumps(dict(error=failure)))
            with self.assertRaises(Unconfirmed) as refused:
                command("observe-attempt", simulation=self.run_id, attempt=1)
            self.assertEqual(isinstance(refused.exception, Unrecorded), failure == "attempt.unrecorded")
        run.side_effect = subprocess.TimeoutExpired("bmops", 320)
        with self.assertRaises(Unconfirmed) as uncertain:
            command("start-attempt")
        self.assertNotIsInstance(uncertain.exception, Unrecorded)


class ImageTests(unittest.TestCase):
    def test_release_inputs(self):
        canonical = ROOT / ".agents/skills/bmforge-db-server/assets/DbMgr.py"
        self.assertEqual((ROOT / "prototypes/interface/DbMgr.py").read_bytes(), canonical.read_bytes())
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

    @patch("subprocess.check_output", return_value='{"digest":"wrong"}')
    def test_full_image_rejects_changed_epochs(self, command):
        script = str(ROOT / "scripts/check-attempt-image.py")
        with patch("sys.argv", [script, "--pine", ".", "--epochs", "1500"]):
            with self.assertRaisesRegex(ValueError, "differ from the E2 baseline"):
                runpy.run_path(script, run_name="__main__")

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
