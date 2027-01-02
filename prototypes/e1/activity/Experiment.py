"""E1 single-process driver. E2 owns durable admission and completion."""

from copy import deepcopy
import json
from pathlib import Path
from threading import Lock
from typing import Final

from prototypes.e1.entity import Role, VERSIONS, combine
from prototypes.e1.interface.CatalogueDb import CatalogueDb
from prototypes.reporting.queue import completed
from snakelab.server.Configuration import simulation_config_template

OPTIONS: Final = ("model_options", "replay_options", "training_options")


def check_config(config):
    standard = config.copy()
    for name in OPTIONS:
        if not isinstance(standard.pop(name, None), dict):
            raise ValueError(f"Expected an object for {name}")
    for field in VERSIONS.values():
        version = standard.pop(field, None)
        if type(version) is not int or version <= 0:
            raise ValueError(f"Expected an explicit positive {field}")
    if simulation_config_template().resolve(standard) != standard:
        raise ValueError("Complete game and training settings are required")


class Experiment:
    def __init__(self, store: CatalogueDb, worker, *, report_directory: Path | None = None):
        self.report_directory = report_directory
        self.store = store
        self.worker = worker
        self.slot = Lock()
        self.rejections = {}

    def run(self, config: dict, *, observe_replay: bool = False, trace_episodes: tuple[int, ...] = ()) -> dict:
        if type(observe_replay) is not bool:
            raise ValueError("observe_replay must be a boolean")
        config = deepcopy(config)
        check_config(config)
        if (not isinstance(trace_episodes, (list, tuple))
                or any(type(i) is not int or not 1 <= i <= config["epochs"] for i in trace_episodes)
                or len(set(trace_episodes)) != len(trace_episodes)):
            raise ValueError("trace_episodes requires distinct episode numbers in the simulation")
        key = json.dumps(config, sort_keys=True, allow_nan=False)
        if key in self.rejections:
            return deepcopy(self.rejections[key]) | {"duplicate": True}
        modules = [self.store.read(role, config[VERSIONS[role]]) for role in Role]
        pins = combine(modules)
        if not self.slot.acquire(blocking=False):
            return {"status": "busy"}
        try:
            request = dict(config=config, pins=pins, observe_replay=observe_replay,
                           sources={m.role: m.source for m in modules}, trace_episodes=trace_episodes)
            report = self.worker.call("run", **request)
            if self.report_directory is not None and "simulation_id" not in report:
                report = completed(self.report_directory, dict(operation="run", **request), report)
            if report["status"] == "rejected":
                self.rejections[key] = deepcopy(report)
            return report | {"duplicate": False}
        finally:
            self.slot.release()
