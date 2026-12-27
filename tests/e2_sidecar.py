"""Separate trusted process for the disposable E2 test database only."""

import json
import os
import re
from pathlib import Path
import sys

import zmq

from prototypes.e1.interface.CatalogueDb import CatalogueDb
from prototypes.e1.interface.LocalWorker import LocalWorker
from prototypes.e2.activity.Sidecar import Sidecar
from prototypes.e2.interface.ExecutionDb import ExecutionDb
from tests.e2_support import connect


def main(database, endpoint, owner=None):
    if not os.environ.get("SNAKELAB_E2_LOCAL") or not re.fullmatch("e2_[0-9a-f]{32}", database):
        raise ValueError("Expected disposable database")
    db = connect(database)
    try:
        with zmq.Context() as context, context.socket(zmq.PUB) as publisher:
            publisher.setsockopt(zmq.LINGER, 0)
            publisher.bind(endpoint)
            worker = Sidecar(ExecutionDb(db), CatalogueDb(db), LocalWorker(), publisher)
            outcome = worker.run_once(owner)
            if outcome:
                # Linux ru_maxrss can include the launcher before exec. VmHWM is for this image.
                status = Path("/proc/self/status").read_text()
                outcome["sidecar_peak_kib"] = int(re.search(r"^VmHWM:\s+(\d+)", status, re.M)[1])
            print(json.dumps(outcome))
    finally:
        db.close()


if __name__ == "__main__":
    main(*sys.argv[1:])
