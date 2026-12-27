"""E1 single-process driver. E2 owns durable admission and completion."""

from copy import deepcopy
import json
from threading import Lock
from typing import Final

from prototypes.e1.entity import Role, VERSIONS, combine
from prototypes.e1.interface.CatalogueDb import CatalogueDb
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
    def __init__(self, store: CatalogueDb, worker):
        self.store = store
        self.worker = worker
        self.slot = Lock()
        self.rejections = {}

    def run(self, config: dict) -> dict:
        config = deepcopy(config)
        check_config(config)
        key = json.dumps(config, sort_keys=True, allow_nan=False)
        if key in self.rejections:
            return deepcopy(self.rejections[key]) | {"duplicate": True}
        modules = [self.store.read(role, config[VERSIONS[role]]) for role in Role]
        pins = combine(modules)
        if not self.slot.acquire(blocking=False):
            return {"status": "busy"}
        try:
            report = self.worker.call("run", config=config, pins=pins,
                                      sources={m.role: m.source for m in modules})
            if report["status"] == "rejected":
                self.rejections[key] = deepcopy(report)
            return report | {"duplicate": False}
        finally:
            self.slot.release()
