"""Refresh the Snake Lab 4.x guides from docs/up with venv/bin/python scripts/sync-up.py.

Commit the generated guides and assets with their sources. GitHub Pages renders
the guides. The source Markdown stays readable without the website.
"""
from importlib.metadata import distribution
import json
from pathlib import Path
import re
import shutil

import bmuml


ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "pages/ver4.x"
PAGES = ["README", "UC-001", "UC-002", "UC-003", "UC-004",
         "UC-005", "UC-006", "decisions", "iterations", "analysis",
         "design", "implementation", "deployment", "tests"]
PREFIX = "/ver4.x/"
SOURCE = "https://github.com/NadimGhaznavi/snake-lab/blob/"


def route(name):
    return PREFIX if name == "README" else PREFIX + name.lower() + "/"


def guide(name, source):
    def link(match):
        path, anchor = match.groups()
        if path.startswith("../../pages/") and path.endswith(".md"):
            return "]({{ '/pages/" + Path(path).stem + "/' | relative_url }}" + anchor + ")"
        if path.startswith("../../pages/images/"):
            return "]({{ '/" + path[6:] + "' | relative_url }})"
        if path.startswith("../../"):
            return "](" + SOURCE + "main/" + path[6:] + anchor + ")"
        key = Path(path).stem
        if key not in PAGES:
            raise ValueError(f"Review unexpected link {path}")
        return "]({{ '" + route(key) + "' | relative_url }}" + anchor + ")"

    def diagram(match):
        view = json.loads(match[1])
        data = json.dumps(view, ensure_ascii=False).replace("<", "\\u003c")
        return ('<div class="up-diagram" id="model"></div>\n'
                '<div class="up-jump" aria-live="polite">Select an element to follow its links. '
                'Use the arrow keys and Enter to navigate by keyboard.</div>\n'
                '<script type="application/json" id="up-data">' + data + '</script>')

    title, body = source.split("\n", 1)
    title = title.removeprefix("# ")
    if name == "README":
        title = "Snake Lab 4.x · Unified Process"
    # Replace repository navigation with the site's common reading order.
    nav, body = body.lstrip().split("\n", 1)
    if not nav.startswith("[") or " · " not in nav:
        raise ValueError(f"Missing navigation in {name}")
    existing = [item for item in nav.split(" · ") if "(../../pages/" in item]
    if existing:
        body = " · ".join(existing) + "\n" + body
    body = re.sub(r"\]\(([^)#]+)(#[^)]+|)\)", link, body)
    body = re.sub(r"```json bmuml\n(.*?)\n```", diagram, body, flags=re.S)
    if 'class="up-diagram"' in body:
        body += "\n\n{% include ver4-viewer.html %}\n"
    if name == "decisions":
        # Give each decision a stable address for diagrams and design reviews.
        body = re.sub(r'^\| (D-\d+) \|', r'| <a id="\1" href="#\1">\1</a> |', body, flags=re.M)
    if name == "README":
        # Put the interactive entry point ahead of the text-only use case index.
        start = body.index('<div class="up-diagram"')
        end = body.index("</script>", start) + len("</script>")
        view = body[start:end]
        body = (body[:start] + body[end:]).replace("## System boundary", view + "\n\n## System boundary")
    return f"""---
title: {json.dumps(title, ensure_ascii=False)}
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-{name.lower()}
permalink: {route(name)}
description: "Snake Lab Server 4.x · Unified Process Inception review"
---
{{% include ver4-nav.html %}}

{body.strip()}

---

[Snake Lab home]({{{{ '/' | relative_url }}}}) · [UP overview]({{{{ '/ver4.x/' | relative_url }}}}) · [Source]({SOURCE}main/docs/up/{name}.md)
"""


def refresh():
    if bmuml.__version__ != "1.4.0":
        raise ValueError("Review the viewer integration before changing BMUml 1.4.0")
    pages = {}
    for name in PAGES:
        source = (ROOT / "docs/up" / (name + ".md")).read_text(encoding="utf-8")
        pages["index" if name == "README" else name.lower()] = guide(name, source)
    assets = DEST / "viewer"
    assets.mkdir(parents=True, exist_ok=True)
    for name, content in pages.items():
        (DEST / (name + ".md")).write_text(content, encoding="utf-8")
    for path in (bmuml.STYLESHEET, *bmuml.SCRIPTS):
        shutil.copyfile(path, assets / path.name)
    shutil.copyfile(bmuml.ASSET_DIR / "vendor/cytoscape-LICENSE", assets / "cytoscape-license.txt")
    package = distribution("bmuml")
    license_file = next(f for f in package.files if str(f).endswith(".dist-info/licenses/LICENSE"))
    shutil.copyfile(package.locate_file(license_file), assets / "bmuml-license.txt")
    print(f"Prepared {len(pages)} pages from docs/up")


if __name__ == "__main__":
    refresh()
