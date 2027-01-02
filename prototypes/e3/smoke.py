"""Offline image acceptance with the bundled CPU baseline and persistence imports."""

import ctypes
import json
import os
from pathlib import Path

from prototypes.e1.entity import Role, VERSIONS
from prototypes.e1.worker import handle
from prototypes.e2 import pod
from prototypes.e2.entity import validate_report


def main():
    from prototypes.reporting.interface.Mcp import RULES, TOOLS
    from prototypes.reporting.interface.ReportDb import ReportDb

    if not RULES or "query" not in TOOLS or not callable(ReportDb.publish):
        raise RuntimeError("Missing reporting payload")

    if os.geteuid() == 0 or Path.cwd() != Path("/app") or not callable(pod.main):
        raise RuntimeError("Expected an unprivileged working directory at /app")
    ctypes.CDLL("libseccomp.so.2")
    config = json.loads(Path("examples/transformer-epsilon.json").read_text())
    config.update(epochs=4, model_options={}, replay_options={}, training_options={})
    config.update(dict.fromkeys(VERSIONS.values(), 1))
    sources = {r: (Path("prototypes/e1/builtin") / f"{r}.py").read_text() for r in Role}
    result = handle(dict(operation="run", config=config, pins={}, sources=sources))
    if result["status"] != "completed":
        raise RuntimeError("Baseline did not complete")
    validate_report(result, config["epochs"])
    print("Offline baseline completed", result["summary"]["total_steps"], "moves")


if __name__ == "__main__":
    main()
