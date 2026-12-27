"""Offline contract test with the Pine release's CLI, MariaDB and simulated K3s."""

import sys
from pathlib import Path

from tests.test_attempt_service import AttemptServiceTests
from bmops.constants.DBMOps import DBMOps

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prototypes.e3.interface.Pine import Pine


def main():
    if DBMOps.VERSION != "0.6.0":
        raise RuntimeError("Use the verified Pine 0.6.0 release and its test fixtures")
    test = AttemptServiceTests()
    try:
        test.setUp()
        tag, commit = "v4.0.2", "b" * 40
        test.runtime.repository = "snake-lab"
        test.runtime.tag = tag
        image = test.call("publish", tag=tag)
        for state, args in (("publishing", dict(repository="snake-lab", project="NadimGhaznavi/snake-lab")),
                            ("replicating", dict(digest=test.runtime.digest, git_commit=commit)),
                            ("verified", {})):
            image = test.call("delivery", "ops", event_id=image["event_id"], state=state, **args)
        pine = Pine(tag, commit, test.runtime.digest, call=test.cli)
        run_id = "c" * 32
        first = pine.request("start-attempt", run_id, 1)
        uid = first["attempt"]["uid"]
        test.assertEqual(first["state"], "healthy")
        test.assertEqual(first, pine.request("start-attempt", run_id, 1))
        test.assertEqual(test.creates, 1)
        test.pod["status"]["containerStatuses"][0].update(
            ready=False, state=dict(terminated=dict(exitCode=0, reason="Completed")))
        test.assertEqual(pine.request("observe-attempt", run_id, 1, uid)["state"], "draining")
        test.pod["status"].update(phase="Failed", reason="Evicted")
        test.assertEqual(pine.request("observe-attempt", run_id, 1, uid)["state"], "evicted")
        test.assertEqual(pine.request("retire-attempt", run_id, 1, uid)["state"], "retiring")
        test.assertEqual(pine.request("observe-attempt", run_id, 1, uid)["state"], "retired")
        print("Pine verified one creation, replay, drain, eviction and UID retirement")
    finally:
        test.doCleanups()


if __name__ == "__main__":
    main()
