"""Offline contract test with the BMOps release's CLI, MariaDB and simulated K3s."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
from subprocess import CompletedProcess
import sys
from unittest.mock import patch

from bmops.__main__ import workstation
from bmops.interface.Service import response

from tests.test_attempt_service import AttemptServiceTests
from bmops.entity.AttemptApproval import AttemptApproval

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prototypes.e3.interface.Pine import Pine, Unconfirmed, Unrecorded


def local_command(flow):
    """Exercise the owner's exact argv and refusal handling against a disposable service."""
    def exchange(port, service, payload, **kwargs):
        return json.dumps(response(flow, "owner", payload))

    def run(argv, *, cwd, capture_output, timeout):
        args = argv.copy()
        args[2] = str(cwd / args[2])
        with patch("bmops.interface.Kerberos.exchange", exchange), patch("sys.argv", args), \
                redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            code = workstation()
        return CompletedProcess(argv, code, out.getvalue().encode(), err.getvalue().encode())

    return run


def main():
    test = AttemptServiceTests()
    try:
        test.setUp()
        tag, commit = "v4.0.2", "b" * 40
        test.release.update(repository="snake-lab", tag=tag)
        test.runtime.approval = AttemptApproval(**test.release)
        image = test.call("publish", tag=tag)
        for state, args in (("publishing", dict(repository="snake-lab", project="NadimGhaznavi/snake-lab")),
                            ("replicating", dict(digest=test.runtime.approval.digest, git_commit=commit)),
                            ("verified", {})):
            image = test.call("delivery", "ops", event_id=image["event_id"], state=state, **args)
        test.change("prepared", test.release)
        test.change("active", test.release)
        test.enterContext(patch("prototypes.e3.interface.Pine.subprocess.run", local_command(test.flow)))
        pine = Pine(tag, commit, test.runtime.approval.digest)
        pine.check("start-attempt")
        test.assertTrue(pine.approval.matches(test.release))
        run_id = "c" * 32
        first = pine.request("start-attempt", run_id, 1)
        uid = first["attempt"]["uid"]
        test.assertEqual(first["state"], "healthy")
        test.assertEqual(first, pine.request("start-attempt", run_id, 1))
        test.assertEqual(test.creates, 1)
        learner, companion = test.pod["spec"]["containers"]
        test.assertNotIn("env", learner)
        env = {item["name"]: item.get("value") for item in companion["env"]}
        test.assertEqual(env["BMOPS_HISTORY"], pine.approval.history)
        test.assertEqual(env["BMOPS_APPROVAL_REVISION"], pine.approval.approval_revision)
        test.assertEqual(env["BMOPS_DATABASE"], test.release["database"])
        test.drain()
        with test.assertRaises(Unrecorded):
            pine.request("observe-attempt", "d" * 32, 1)
        test.assertEqual(test.creates, 1)
        with test.assertRaises(Unconfirmed):
            pine.check("start-attempt")
        test.assertEqual(pine.request("observe-attempt", run_id, 1)["attempt"]["uid"], uid)
        test.pod["status"]["containerStatuses"][0].update(
            ready=False, state=dict(terminated=dict(exitCode=0, reason="Completed")))
        test.assertEqual(pine.request("observe-attempt", run_id, 1, uid)["state"], "draining")
        test.pod["status"].update(phase="Failed", reason="Evicted")
        test.assertEqual(pine.request("observe-attempt", run_id, 1, uid)["state"], "evicted")
        test.assertEqual(pine.request("retire-attempt", run_id, 1, uid)["state"], "retiring")
        test.assertEqual(pine.request("observe-attempt", run_id, 1, uid)["state"], "retired")
        print("BMOps verified one creation, replay, definitive no-intent during drain, eviction and UID retirement")
    finally:
        test.doCleanups()


if __name__ == "__main__":
    main()
