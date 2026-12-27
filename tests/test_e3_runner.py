"""Trust boundaries of the Sally owner and the two forced Wintermute commands."""

import json
import os
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

from prototypes.e2.entity import Approval
from prototypes.e3 import protocol, runner
from prototypes.e3.interface.Runner import Runner
from prototypes.e3.protocol import REQUEST_LIMIT, Unconfirmed, pack, receipt


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.release = dict(tag="v4.0.4", commit="c"*40, digest="sha256:"+"a"*64)
        self.approval = dict(history="primary", approval_revision="d"*32)
        self.request = dict(action="register", release=self.release, approval=self.approval, params={})
        self.run_remote = Runner(self.release, Approval(**self.approval))

    def test_only_fixed_alias_and_public_input(self):
        def ssh(argv, **options):
            self.assertEqual(argv[:2], ["/usr/bin/ssh", "-T"])
            self.assertEqual(argv[-1], "snakelab4-registrar")
            for setting in ("BatchMode=yes", "StrictHostKeyChecking=yes", "ForwardAgent=no",
                            "GSSAPIDelegateCredentials=no", "ClearAllForwardings=yes"):
                self.assertIn("-o" + setting, argv)
            self.assertEqual(options["env"], {"PATH": "/usr/bin:/bin"})
            self.assertTrue(options["check"])
            raw = options["input"]
            self.assertEqual(json.loads(raw), self.request)
            result = dict(builtin_versions=1, replacement_replay=2)
            options["stdout"].write(json.dumps(receipt(raw, result)).encode())

        with patch.object(subprocess, "run", ssh):
            self.assertEqual(self.run_remote("register")["replacement_replay"], 2)

    def test_no_cross_role_target_or_sql(self):
        with patch.object(runner, "connect") as dial:
            for role, changes in [
                ("controller", {}), ("registrar", dict(action="sql")),
                ("registrar", dict(params={"source": "custom"})),
                ("controller", dict(action="read", params={"simulation": "a"*32, "database": "test"})),
                ("controller", dict(action="claim", params={"simulation": "a"*32, "number": False})),
                ("controller", dict(action="reconcile", params=dict(simulation="a"*32, number=1,
                                                                   uid="0"*32, state="evicted"))),
                ("registrar", dict(approval=dict(self.approval, history="another"))),
                ("registrar", dict(release=dict(self.release, commit="HEAD"))),
            ]:
                with self.subTest(role=role, changes=changes), self.assertRaises((Unconfirmed, ValueError)):
                    runner.respond(role, pack(self.request | changes, REQUEST_LIMIT))
            for raw in (b"x"*(REQUEST_LIMIT+1), b'{"action":1,"action":2}', b"{}{}"):
                with self.assertRaises((Unconfirmed, ValueError)):
                    runner.respond("registrar", raw)
            dial.assert_not_called()

    def test_release_and_private_binding_before_connection(self):
        with (patch.object(protocol, "ROOT") as root, patch.object(subprocess, "check_output") as git,
              patch.object(runner, "private_file") as private, patch.object(runner, "connect_galera") as dial):
            root.stat.return_value = Mock(st_uid=0, st_mode=0o755)
            commit = self.release["commit"]
            raw = pack(self.request, REQUEST_LIMIT)
            for output in (["f"*40], [commit, "f"*40], [commit, commit, " M file"]):
                git.side_effect = output
                with self.assertRaises(Unconfirmed):
                    runner.respond("registrar", raw)
            private.assert_not_called()
            for change in (dict(role="controller"), dict(approval_revision="e"*32)):
                git.side_effect = [commit, commit, ""]
                private.return_value.read_text.return_value = json.dumps(
                    self.approval | dict(role="registrar") | change)
                with self.assertRaises(Unconfirmed):
                    runner.respond("registrar", raw)
            dial.assert_not_called()

    def test_launcher_rejects_wrong_uid_command_or_credentials(self):
        with (patch.object(sys, "argv", ["runner", "controller"]),
              patch.object(runner.pwd, "getpwuid") as account, patch.object(runner, "respond") as respond):
            for user, env in (("registrar", {}), ("controller", {"SSH_ORIGINAL_COMMAND": "id"}),
                              ("controller", {"KRB5CCNAME": "unexpected"}),
                              ("controller", {"SSH_AUTH_SOCK": "unexpected"})):
                account.return_value.pw_name = "snakelab4-" + user
                with patch.dict(os.environ, env, clear=True), self.assertRaises(SystemExit):
                    runner.main()
            respond.assert_not_called()

    def test_untrusted_reply_or_transport_failure_holds_work(self):
        for response in (b"", b"{}", b'{"request":"other","result":1}', b"{"*1200,
                         subprocess.TimeoutExpired("ssh", 1), subprocess.CalledProcessError(1, "ssh")):
            with (patch("prototypes.e3.interface.Runner.exchange", side_effect=[response]) as exchange,
                  self.assertRaises(Unconfirmed)):
                self.run_remote("claim", simulation="a"*32, number=0)
            self.assertEqual(exchange.call_count, 1)

    def test_owner_imports_no_database_driver(self):
        subprocess.run([sys.executable, "-IB", "-c",
                        "import sys; sys.path.insert(0,'.'); import prototypes.e3.owner; "
                        "assert 'pymysql' not in sys.modules and 'prototypes.e3.runner' not in sys.modules"],
                       cwd=protocol.ROOT, check=True)
