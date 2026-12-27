"""Sally calls only the pinned, forced-command SSH aliases. Never send a command."""

from dataclasses import asdict
import subprocess
from tempfile import TemporaryFile

from prototypes.e3.protocol import (REPLY_LIMIT, REQUEST_LIMIT, Unconfirmed, check_reply,
                                    check_request, pack, role_for, unpack)


def exchange(role, raw):
    options = ("BatchMode=yes", "StrictHostKeyChecking=yes", "ClearAllForwardings=yes",
               "ForwardAgent=no", "ForwardX11=no", "GSSAPIAuthentication=no",
               "GSSAPIDelegateCredentials=no", "ControlMaster=no", "ControlPath=none",
               "PermitLocalCommand=no", "RemoteCommand=none")
    argv = ["/usr/bin/ssh", "-T", *("-o" + opt for opt in options), "snakelab4-" + role]
    with TemporaryFile() as output:
        subprocess.run(argv, input=raw, stdout=output, env={"PATH": "/usr/bin:/bin"}, check=True, timeout=540)
        output.seek(0)
        return output.read(REPLY_LIMIT + 1)


class Runner:
    def __init__(self, release, approval):
        self.release = release
        self.approval = asdict(approval)

    def __call__(self, action, **params):
        role = role_for(action)
        request = dict(action=action, release=self.release, approval=self.approval, params=params)
        try:
            check_request(role, **request)
            raw = pack(request, REQUEST_LIMIT)
            reply = unpack(exchange(role, raw), REPLY_LIMIT)
            return check_reply(raw, reply, action, params)
        except (OSError, subprocess.SubprocessError, KeyError, TypeError, AttributeError,
                ValueError, RecursionError) as error:
            raise Unconfirmed(f"No confirmed {role} reply for {action}") from error
