"""Run the trusted companion in a separate process on the disposable fixture only."""

import json
import os
from pathlib import Path
import re
import sys


from prototypes.e1.interface.CatalogueDb import CatalogueDb
from prototypes.e2.activity.PodSidecar import PodSidecar
from prototypes.e2.interface.ExecutionDb import ExecutionDb
from prototypes.e2.interface.PodDb import connect_galera
from tests.e2_support import LOCAL, connect


def runtime_db(database, directory):
    if not os.environ.get("SNAKELAB_E2_LOCAL") or not re.fullmatch("e2_[0-9a-f]{32}", database):
        raise ValueError("Expected a disposable database")
    if os.environ.get("SNAKELAB_POD_TLS_FIXTURE"):
        return connect_galera(delivery=directory / "delivery", user="side_" + database,
                              host="127.0.0.1", port=33306, database=database,
                              approval=LOCAL, role="sidecar")
    return connect(database, user="side_" + database, role="sidecar",
                   password=(directory / "delivery/value").read_text())


class DelayedFinish(ExecutionDb):
    def finish(self, attempt, report):
        # The test controller must observe learner exit before permitting commit.
        print("buffered", flush=True)
        if sys.stdin.readline() != "commit\n":
            raise RuntimeError("Test controller closed")
        super().finish(attempt, report)


def main(directory, run_id, uid, feed):
    db = runtime_db(directory.name, directory)
    try:
        sidecar = PodSidecar(DelayedFinish(db), CatalogueDb(db), Path(feed))
        print(json.dumps(sidecar.run_once(run_id, 1, "demo", uid)), flush=True)
    finally:
        db.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]), *sys.argv[2:])
