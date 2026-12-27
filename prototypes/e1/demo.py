"""E1 vertical slice. The caller supplies the disposable catalogue and worker."""

import json
from pathlib import Path

from prototypes.e1.activity.Catalogue import Catalogue
from prototypes.e1.activity.Experiment import Experiment
from prototypes.e1.entity import Role, VERSIONS

HERE = Path(__file__).resolve().parent


def baseline():
    original = json.loads((HERE.parents[1] / "examples/transformer-epsilon.json").read_text())
    return original | dict(epochs=4, model_options={}, replay_options={}, training_options={})


def run_pair(store, worker, other_reader):
    catalogue = Catalogue(store, worker)
    driver = Experiment(store, worker)
    config = baseline()
    for role in Role:
        source = (HERE / "builtin" / f"{role}.py").read_text()
        registration = catalogue.register(role, source, builtin=True)
        if registration.error:
            raise RuntimeError(registration.error)
        config[VERSIONS[role]] = registration.version

    source = (HERE / "examples/recent_replay.py").read_text()
    replacement = catalogue.register(Role.REPLAY, source)
    if replacement.error:
        raise RuntimeError(replacement.error)
    second = config | {VERSIONS[Role.REPLAY]: replacement.version}
    first_report = driver.run(config)
    second_report = driver.run(second)
    retrieved = other_reader.read(Role.REPLAY, replacement.version)
    return {"baseline": config, "replacement": second,
            "source_recovered": retrieved.source == source,
            "A": first_report, "B": second_report}
