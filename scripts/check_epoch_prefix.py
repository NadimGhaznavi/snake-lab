"""T07 exploratory check using the local simulator, without a server or database."""

import argparse
import asyncio
from concurrent.futures import ProcessPoolExecutor
import json
import logging
import multiprocessing
from pathlib import Path
import platform
import resource
import sys
import time
from typing import Final

ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from snakelab.server.Configuration import simulation_config_template


def simulate(config, threads):
    """One fresh CPU process per observation, including the repeat control."""
    import torch
    from snakelab.server.Simulator import Simulator

    rows = []
    simulator = Simulator(config, log=logging.getLogger(__name__),
                          on_episode=lambda result, state: rows.append(result.to_dict()))
    torch.set_num_threads(threads)
    started = time.monotonic()
    state = asyncio.run(simulator.run())
    seconds = time.monotonic() - started
    if len(rows) != config["epochs"] or any(
        row["episode"] != ordinal for ordinal, row in enumerate(rows, 1)
    ):
        raise ValueError("Incomplete or out-of-order epoch records")
    info = {
        "epochs": len(rows), "steps": state.total_steps, "seconds": seconds,
        "max_rss_kib_linux": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "torch": torch.__version__, "threads": torch.get_num_threads(),
        "interop_threads": torch.get_num_interop_threads(),
    }
    return info, rows


def compare(short, other):
    """Exact field comparison, including nullable loss and the derived seed."""
    if not short or len(other) < len(short):
        raise ValueError("Missing observations for the requested prefix")
    first = None
    counts = {}
    for left, right in zip(short, other):
        if left.keys() != right.keys():
            raise ValueError("Epoch fields differ")
        for key, value in left.items():
            if value != right[key]:
                if first is None:
                    first = {"epoch": left["episode"], "field": key,
                             "original": value, "observed": right[key]}
                counts[key] = counts.get(key, 0) + 1
    return {"epochs": len(short), "differences": counts, "first": first}


def experiment(config, short, long, threads):
    if not 0 < short < long or threads < 1:
        raise ValueError("Use positive threads and 0 < short < long")
    template = simulation_config_template()
    if template.resolve(config) != config:
        raise ValueError("Supply a complete baseline configuration")
    report = {"python": platform.python_version(), "platform": platform.platform(),
              "baseline": config, "runs": {}}
    for label, epochs in (("short", short), ("long", long), ("repeat", short)):
        settings = template.resolve(config | {"epochs": epochs})
        with ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn")) as pool:
            info, rows = pool.submit(simulate, settings, threads).result()
        report["runs"][label] = info
        print(f"{label} completed {epochs} epochs in {info['seconds']:.2f}s", file=sys.stderr)
        if label == "short":
            original = rows
        else:
            report[label] = compare(original, rows)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "examples/transformer-epsilon.json")
    parser.add_argument("--short", type=int, default=1000)
    parser.add_argument("--long", type=int, default=1500)
    parser.add_argument("--threads", type=int, default=1)
    args = parser.parse_args()
    report = experiment(json.loads(args.config.read_text()), args.short, args.long, args.threads)
    print(json.dumps(report, indent=2, allow_nan=False))
    return int(bool(report["repeat"]["differences"] or report["long"]["differences"]))


if __name__ == "__main__":
    sys.exit(main())
