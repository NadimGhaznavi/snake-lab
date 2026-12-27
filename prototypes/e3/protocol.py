"""One authenticated call to a fixed snakelab4/dev database role."""

from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from uuid import UUID

from prototypes.e2.entity import Approval, request_for, validate_report

ROOT = Path(__file__).resolve().parents[2]
NAMESPACE = "snakelab4-dev"
TERMINAL = {"completed", "failed", "evicted", "limit_exceeded"}
REQUEST_LIMIT = 1024 * 1024
REPLY_LIMIT = 12 * REQUEST_LIMIT
FIELDS = {
    "register": set(), "submit": {"config", "allow_new"},
    "read": {"simulation"}, "state": {"simulation"},
    "claim": {"simulation", "number"}, "unrecorded": {"simulation", "number"},
    "bind": {"simulation", "number", "uid"},
    "reconcile": {"simulation", "number", "uid", "state"},
    "retired": {"simulation", "number", "uid"},
}


class Unconfirmed(RuntimeError):
    """Preserve the recorded key and ownership until an authoritative reply."""


def require(condition, message):
    if not condition:
        raise Unconfirmed(message)


def check_release(tag, commit, digest):
    require(re.fullmatch(r"v4\.\d+\.\d+", tag)
            and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit)
            and re.fullmatch(r"sha256:[0-9a-f]{64}", digest), "Invalid release identity")


def verify_release(tag, commit, digest, *, managed=False):
    check_release(tag, commit, digest)
    options = []
    if managed:
        require(ROOT.stat().st_uid == 0 and not ROOT.stat().st_mode & 0o022,
                "Expected a protected release directory")
        options = ["-c", f"safe.directory={ROOT}"]

    def git(*args):
        return subprocess.check_output(["/usr/bin/git", "--no-optional-locks", *options, *args],
                                       cwd=ROOT, text=True).strip()

    require(git("rev-parse", f"refs/tags/{tag}^{{commit}}") == commit
            and git("rev-parse", "HEAD") == commit and not git("status", "--porcelain"),
            "Use a clean, reviewed release checkout")


def pack(body, limit):
    raw = json.dumps(body, allow_nan=False, default=str, separators=(",", ":")).encode() + b"\n"
    require(len(raw) <= limit, "Message too large")
    return raw


def unpack(raw, limit):
    def unique(items):
        result = dict(items)
        require(len(result) == len(items), "Repeated field")
        return result

    require(0 < len(raw) <= limit, "Missing or oversized message")
    body = json.loads(raw.decode(), object_pairs_hook=unique)
    require(isinstance(body, dict), "Expected one object")
    return body


def role_for(action):
    require(action in FIELDS, "Unknown operation")
    return "registrar" if action == "register" else "controller"


def simulation_id(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{32}", value)


def check_request(role, action, approval, release, params):
    require(role_for(action) == role and params.keys() == FIELDS[action], "Wrong role or fields")
    require(release.keys() == {"tag", "commit", "digest"}, "Invalid release fields")
    if "simulation" in params:
        require(simulation_id(params["simulation"]), "Invalid simulation")
    if "number" in params:
        number = params["number"]
        require(type(number) is int and number >= (0 if action in {"claim", "unrecorded"} else 1),
                "Invalid attempt")
    if "uid" in params:
        require(str(UUID(params["uid"])) == params["uid"], "Invalid workload identity")
    if action == "reconcile":
        require(params["state"] in TERMINAL | {"retiring", "retired"}, "Invalid observation")
    if action == "submit":
        require(type(params["allow_new"]) is bool and isinstance(params["config"], dict),
                "Invalid submission")
        request_for(params["config"])
    return Approval(**approval)


def receipt(raw, result):
    return dict(request=sha256(raw).hexdigest(), result=result)


def check_reply(raw, reply, action, params):
    result = reply["result"]
    require(reply == receipt(raw, result), "Reply for another request")
    if action == "register":
        require(result == {"builtin_versions": 1, "replacement_replay": 2}, "Invalid registration")
    elif action in ("read", "submit", "state"):
        fields = {"simulation_id", "status", "attempt"}
        if action == "submit":
            require(type(result["duplicate"]) is bool, "Missing duplicate decision")
            if result["status"] in ("busy", "halted"):
                require(result == dict(status=result["status"], duplicate=False), "Invalid refusal")
                return result
            fields.update(("config", "diagnostic", "duplicate"))
            require(simulation_id(result["simulation_id"])
                    and request_for(result["config"]).identity == request_for(params["config"]).identity
                    and (result["duplicate"] or (params["allow_new"] and result["status"] == "reserved"
                                                 and result["config"] == params["config"])),
                    "Invalid reservation")
        else:
            require(result["simulation_id"] == params["simulation"], "Wrong simulation")
        number, status = result["attempt"], result["status"]
        require(type(number) is int and number >= 0 and status in
                {"running", "reserved", "completed", "failed", "rejected", "unrecorded", "halted"},
                "Invalid run state")
        if action == "state":
            fields.update(("uid", "draining"))
            uid = result["uid"]
            require(type(result["draining"]) is bool and (uid is None or (number and str(UUID(uid)) == uid)),
                    "Invalid binding")
        if action == "read":
            fields.update(("config", "diagnostic", "attempts"))
            require(len(result["attempts"]) == number and all(
                row["attempt"] == i for i, row in enumerate(result["attempts"], 1)),
                    "Incomplete attempt history")
        if action == "read" and status == "completed":
            fields.update(("range", "result"))
            require(result["result"]["status"] == status, "Wrong result")
            validate_report(result["result"], result["config"]["epochs"])
        require(result.keys() == fields, "Unexpected result fields")
    elif action == "claim":
        require(type(result) is int and result == params["number"] + 1, "Claim changed")
    elif action == "reconcile":
        require(result in {"reserved", "completed", "failed", "rejected", "halted"},
                "Missing durable outcome")
    else:
        require(result == action, "Missing acknowledgement")
    return result
