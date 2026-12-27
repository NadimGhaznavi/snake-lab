"""Owner-only BMOps CLI adapter for the isolated Snake Lab development scope."""

import json
from pathlib import Path
import re
import subprocess
from uuid import UUID

from prototypes.e2.entity import Approval

ROOT = Path(__file__).resolve().parents[3]
SCOPE = dict(application="snakelab4", environment="dev")
TEMPLATE = "snakelab4-v1"
NAMESPACE = "snakelab4-dev"
OPERATIONS = ("start-attempt", "observe-attempt", "retire-attempt")
TERMINAL = {"completed", "failed", "evicted", "limit_exceeded"}


class Unconfirmed(RuntimeError):
    """Preserve the recorded key and ownership until an authoritative reply."""


class Unrecorded(Unconfirmed):
    """The writer proved that the consumed revision has no intent for this key."""


def require(condition, message):
    if not condition:
        raise Unconfirmed(message)


def command(action, **options):
    argv = ["bmops", action, "bmops.json", "--lab", "--json"]
    for name, value in options.items():
        argv.extend(["--" + name.replace("_", "-"), str(value)])
    try:
        output = subprocess.run(argv, cwd=ROOT, capture_output=True, timeout=320)
        if output.returncode:
            if (output.returncode == 1 and action in ("start-attempt", "observe-attempt")
                    and not output.stdout and json.loads(output.stderr).get("error") == "attempt.unrecorded"):
                raise Unrecorded("No recorded intent under closed approval")
            raise Unconfirmed(f"No confirmed BMOps reply for {action}")
        return json.loads(output.stdout)
    except (subprocess.SubprocessError, OSError, ValueError, AttributeError) as error:
        raise Unconfirmed(f"No confirmed BMOps reply for {action}") from error


def scoped(data):
    return isinstance(data, dict) and SCOPE.items() <= data.items()


class Pine:
    def __init__(self, tag, commit, digest, call=command):
        self.approval = None
        if not (re.fullmatch(r"v4\.\d+\.\d+", tag)
                and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit)
                and re.fullmatch(r"sha256:[0-9a-f]{64}", digest)):
            raise ValueError("Expected a reviewed v4 release, full commit and image digest")
        self.image = dict(project="NadimGhaznavi/snake-lab", repository="snake-lab",
                          git_commit=commit, tag=tag, digest=digest)
        self.call = call

    def check(self, operation, key=None):
        require(self.available(operation, key), "Reconcile the outstanding attempt first")

    def available(self, operation, key=None):
        """Require the offer and verified release. Only occupancy yields False."""
        catalog = self.call("catalog")
        require(scoped(catalog) and catalog.get("protocol") == 1, "Wrong BMOps catalog")
        offer = catalog["services"].get("attempt", {})
        require(operation in OPERATIONS and isinstance(offer.get("operations"), list)
                and operation in offer["operations"],
                f"Missing snakelab4/dev offer for {operation}")
        if self.approval is None:
            try:
                self.approval = Approval(offer.get("history"), offer.get("approval_revision"))
            except ValueError as error:
                raise Unconfirmed("Missing or malformed approval") from error
        require(self.approval.matches(offer), "The approved history changed")
        require(offer.get("template") == TEMPLATE and all(
            offer.get(k) == self.image[k] for k in ("repository", "tag", "digest")),
            "The approved template or release differs from BMOps")
        return self.verify_publication(operation, key)

    def verify_publication(self, operation=None, key=None):
        params = {}
        verified = False
        available = True
        while True:
            page = self.call("inventory", **params)
            require(scoped(page) and page.get("protocol") == 1 and page.get("view") == "inventory"
                    and page["enrollment"]["state"] == "ready", "Wrong inventory or enrollment")
            for item in page["records"]:
                if item.get("service") == "image" and item["resource"] == self.image["tag"]:
                    require(scoped(item) and item["state"] == "verified"
                            and self.image.items() <= item.items(), "Image publication mismatch")
                    verified = True
                if operation == "start-attempt" and item.get("service") == "attempt":
                    require(scoped(item) and self.image.items() <= item.items()
                            and self.approval.matches(item.get("attempt")),
                            "Outstanding attempt belongs to a different release or scope")
                    if key != item["resource"]:
                        available = False
            cursor = page["before"]
            if cursor is None:
                break
            require(type(cursor) is int and 0 < cursor < params.get("before", 2**63),
                    "Invalid inventory cursor")
            params = dict(before=cursor)
        require(verified, "Missing verified image publication")
        return available

    def request(self, operation, run_id, number, uid=None):
        key = f"{run_id}-{number}"
        self.check(operation, key)
        params = dict(simulation=run_id, attempt=number)
        if operation == "start-attempt":
            params.update(template=TEMPLATE, tag=self.image["tag"], digest=self.image["digest"])
            params["approval_revision"] = self.approval.approval_revision
        elif operation == "retire-attempt":
            require(uid, "Cannot retire without the recorded UID")
            params["uid"] = uid
        event = self.call(operation, **params)
        require(scoped(event) and event.get("service") == "attempt" and event.get("resource") == key
                and self.image.items() <= event.items(), "Unexpected attempt or image")
        detail = event.get("attempt")
        require(self.approval.matches(detail), "Mismatched attempt approval")
        require(dict(simulation=run_id, number=number, namespace=NAMESPACE, template=TEMPLATE).items()
                <= detail.items(), "Mismatched attempt identity")
        observed = detail.get("uid")
        state = event["state"]
        require(not uid or uid == observed, "Bound UID changed or disappeared")
        if observed is not None:
            require(isinstance(observed, str) and re.fullmatch(r"[0-9a-f-]{36}", observed),
                    "Invalid pod UID")
            try:
                require(str(UUID(observed)) == observed, "Invalid pod UID")
            except ValueError as error:
                raise Unconfirmed("Malformed pod UID") from error
        require(state in TERMINAL | {"healthy", "draining", "retired", "retiring", "pending"},
                "Unknown attempt state")
        require(observed or state == "pending", "Missing pod UID")
        if state not in {"retiring", "retired", "pending"}:
            observation = detail.get("observation", {})
            require(observed and dict(uid=observed, namespace=NAMESPACE, state=state).items()
                    <= observation.items(), "Incomplete workload observation")
        return event
