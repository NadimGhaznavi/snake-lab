"""Wintermute forced command. One operation, one role, no management credentials."""

from contextlib import closing
import json
import os
from pathlib import Path
import pwd
import sys
from uuid import uuid4

from prototypes.e1.activity.Catalogue import Catalogue
from prototypes.e1.demo import HERE
from prototypes.e1.entity import Role
from prototypes.e1.interface.CatalogueDb import CatalogueDb
from prototypes.e1.interface.LocalWorker import LocalWorker
from prototypes.e2.activity.Admission import Admission
from prototypes.e2.activity.PodRecovery import PodRecovery
from prototypes.e2.interface.PodDb import ENDPOINT, check_target, connect_galera, private_file
from prototypes.e3.interface.AttemptDb import AttemptDb
from prototypes.e3.protocol import (NAMESPACE, REPLY_LIMIT, REQUEST_LIMIT, TERMINAL, check_request,
                                    pack, receipt, require, unpack, verify_release)


def register(catalogue):
    service = Catalogue(catalogue, LocalWorker())
    modules = [(role, HERE / "builtin" / f"{role}.py", 1) for role in Role]
    modules.append((Role.REPLAY, HERE / "examples/recent_replay.py", 2))
    for role, path, version in modules:
        source = path.read_text()
        receipt = service.register(role, source, builtin=version == 1)
        if receipt.error or receipt.version != version or catalogue.read(role, version).source != source:
            raise ValueError(f"Review registration for {role} v{version}")
    return {"builtin_versions": 1, "replacement_replay": 2}


def connect(role, approval):
    delivery = Path("/run/snakelab4") / role
    identity = json.loads(private_file(delivery / "binding.json").read_text())
    require(approval.matches(identity) and identity.get("role") == role, "Wrong consumer delivery")
    check_target(approval, identity["database"])
    return connect_galera(host=ENDPOINT, port=3306, delivery=delivery, user=identity["user"],
                          database=identity["database"], role=role, approval=approval)


def operate(db, action, params):
    if action == "register":
        return register(CatalogueDb(db))
    store = AttemptDb(db)
    if action == "submit":
        return Admission(CatalogueDb(db), store).submit(**params)
    run_id = params["simulation"]
    if action == "read":
        return store.read(run_id)
    if action == "claim":
        claimed = store.claim(uuid4().hex, simulation_id=run_id, previous=params["number"])
        require(claimed, "Reservation changed before claim")
        return claimed.number

    status, attempt, binding = store.last_attempt(run_id)
    number = attempt.number if attempt else 0
    require(not binding or binding[0] == NAMESPACE, "Unexpected bound namespace")
    if action == "state":
        return dict(simulation_id=run_id, status=status, attempt=number,
                    uid=binding[1] if binding else None, draining=db.draining())
    require(number == params["number"], "Attempt changed")
    if action == "unrecorded":
        return store.unrecorded(run_id, attempt if status == "running" else None)
    uid = params["uid"]
    if action == "bind":
        store.bind_pod(attempt, NAMESPACE, uid)
        return action
    require(binding == (NAMESPACE, uid), "Wrong bound pod")
    if action == "retired":
        store.retired(attempt, uid)
        return action
    require(action == "reconcile", "Unknown transition")
    if params["state"] in TERMINAL:
        observation = dict(namespace=NAMESPACE, uid=uid, state=params["state"])
        PodRecovery(store, lambda ns, identity: observation).reconcile(run_id)
    result = store.read(run_id)
    require(result["attempt"] == number and result["status"] != "running",
            "Terminal pod without a reconciled database outcome")
    return result["status"]


def respond(role, raw):
    request = unpack(raw, REQUEST_LIMIT)
    approval = check_request(role, **request)
    verify_release(**request["release"], managed=True)
    with closing(connect(role, approval)) as db:
        result = operate(db, request["action"], request["params"])
    return pack(receipt(raw, result), REPLY_LIMIT)


def main():
    try:
        role, = sys.argv[1:]
        require(role in ("registrar", "controller")
                and pwd.getpwuid(os.geteuid()).pw_name == "snakelab4-" + role
                and not any(os.getenv(name) for name in
                            ("KRB5CCNAME", "KRB5_CLIENT_KTNAME", "SSH_AUTH_SOCK", "SSH_ORIGINAL_COMMAND")),
                "Untrusted launcher")
        sys.stdout.buffer.write(respond(role, sys.stdin.buffer.read(REQUEST_LIMIT + 1)))
    except Exception as error:
        # Neither driver messages nor delivery contents may leave the runner.
        sys.exit(f"Unconfirmed database operation ({type(error).__name__})")


if __name__ == "__main__":
    main()
