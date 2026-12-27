"""Offline release checks. No service, ticket, container engine or database."""

from pathlib import Path
import unittest

from scripts.container_tool import recipe

ROOT = Path(__file__).resolve().parents[1]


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
