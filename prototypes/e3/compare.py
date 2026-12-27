"""Compare three independently computed CPU trials exported by the owner CLI."""

import argparse
import json
from pathlib import Path

from prototypes.e2.entity import encode, validate_report

PACKAGE = Path(__file__).resolve().parents[2] / "deploy/e3"


def compare(trials):
    short, long, control = trials
    if len({row["simulation_id"] for row in trials}) != 3:
        raise ValueError("Expected three distinct computations")
    for row, budget in zip(trials, (1000, 1500, 1000)):
        expected = json.loads((PACKAGE / f"baseline-{budget}.json").read_text())
        if row["status"] != "completed" or encode(row["config"]) != encode(expected):
            raise ValueError(f"Expected the completed {budget}-epoch baseline")
        result = row["result"]
        validate_report(result, budget)
        for key in ("packages", "python", "torch_threads", "interop_threads"):
            if result[key] != long["result"][key]:
                raise ValueError(f"Runtime mismatch in {key}")
    for i, rows in enumerate(zip(*(t["result"]["epochs"] for t in trials)), 1):
        if len(rows[0]) != 10 or len(set(map(encode, rows))) != 1:
            raise ValueError(f"Measurement mismatch at epoch {i}")
    return [t["result"]["summary"]["total_steps"] for t in (short, long, control)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exports", type=Path, nargs=3)
    paths = parser.parse_args().exports
    print("All 1,000 shared epochs match. Moves", compare([json.loads(p.read_text()) for p in paths]))
