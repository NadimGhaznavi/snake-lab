"""Check the published UP guides without running a local Pages server."""
from pathlib import Path
import re
import runpy
import unittest

import bmuml


ROOT = Path(__file__).resolve().parents[1]
SITE = runpy.run_path(str(ROOT / 'scripts/sync-up.py'))


class PublishedGuides(unittest.TestCase):
    def test_sources_and_navigation_match_site(self):
        sources = {p.stem for p in (ROOT / 'docs/up').glob('*.md')}
        self.assertEqual(sources, set(SITE['PAGES']))
        nav = (ROOT / '_includes/ver4-nav.html').read_text()
        targets = re.findall(r"<a href=\"{{ '([^']+)'", nav)
        self.assertCountEqual(targets, [SITE['route'](key) for key in sources])
        outputs = {p.stem: p for p in SITE['DEST'].glob('*.md')}
        for key in sorted(sources):
            with self.subTest(key=key):
                source = (ROOT / 'docs/up' / (key + '.md')).read_text()
                target = outputs.pop('index' if key == 'README' else key.lower())
                self.assertEqual(target.read_text(), SITE['guide'](key, source))
        self.assertFalse(outputs)

    def test_missing_guide_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'missing.md'):
            SITE['guide']('design', '# Design\n[Use cases](README.md) · [Tests](tests.md)\n\nSee [example](missing.md).')

    def test_viewer_uses_bundled_files(self):
        include = (ROOT / '_includes/ver4-viewer.html').read_text()
        for asset in (bmuml.STYLESHEET, *bmuml.SCRIPTS):
            with self.subTest(asset=asset.name):
                local = SITE['DEST'] / 'viewer' / asset.name
                self.assertIn('/' + local.relative_to(ROOT).as_posix(), include)
                self.assertEqual(local.read_bytes(), asset.read_bytes())
